# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# SPDX-License-Identifier: MIT

"""A fake ONVIF camera: enough of the device, media, PTZ and event services for a VMS to
discover it, read its profiles, get its stream, move it and watch its events.

It is a development and test tool, not a conformant device. It answers the operations a
client typically needs with plausible values; every other operation gets the fault a real
camera gives for an operation it does not implement (ter:ActionNotSupported), which is a
useful thing for a client to meet early.

Authentication is optional. With a user configured, every operation outside ONVIF's
pre-authentication class requires a valid WS-Security UsernameToken (PasswordDigest), and a
refusal is answered the way cameras do: HTTP 400 with ter:NotAuthorized and a Digest
challenge beside it.
"""

from __future__ import annotations

import datetime as _dt
import os
import re
import threading
import time
import uuid as _uuid
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Callable, Optional
from xml.sax.saxutils import escape

from .. import etree, gosoap

__all__ = ["CameraConfig", "FakeCamera", "camera_uuid"]

NS = ('xmlns:SOAP-ENV="http://www.w3.org/2003/05/soap-envelope" '
      'xmlns:tt="http://www.onvif.org/ver10/schema" '
      'xmlns:tds="http://www.onvif.org/ver10/device/wsdl" '
      'xmlns:trt="http://www.onvif.org/ver10/media/wsdl" '
      'xmlns:tptz="http://www.onvif.org/ver20/ptz/wsdl" '
      'xmlns:tev="http://www.onvif.org/ver10/events/wsdl" '
      'xmlns:wsnt="http://docs.oasis-open.org/wsn/b-2" '
      'xmlns:wsa="http://www.w3.org/2005/08/addressing" '
      'xmlns:tns1="http://www.onvif.org/ver10/topics" '
      'xmlns:ter="http://www.onvif.org/ver10/error"')

# ONVIF Core 5.9.4.3: the operations a device answers without authentication.
PRE_AUTH = {"GetSystemDateAndTime", "GetCapabilities", "GetServices", "GetServiceCapabilities",
            "GetWsdlUrl", "GetEndpointReference", "GetHostname"}


def camera_uuid(index: int) -> str:
    """The stable WS-Discovery identifier of the index-th simulated camera."""
    return "urn:uuid:" + str(_uuid.uuid5(_uuid.NAMESPACE_URL, f"onvif-simulator/camera/{index}"))


def envelope(body: str) -> str:
    return (f'<?xml version="1.0" encoding="UTF-8"?><SOAP-ENV:Envelope {NS}>'
            f"<SOAP-ENV:Header/><SOAP-ENV:Body>{body}</SOAP-ENV:Body></SOAP-ENV:Envelope>")


def fault(subcode: str, reason: str, code: str = "SOAP-ENV:Sender") -> str:
    return envelope(f"<SOAP-ENV:Fault><SOAP-ENV:Code><SOAP-ENV:Value>{code}</SOAP-ENV:Value>"
                    f"<SOAP-ENV:Subcode><SOAP-ENV:Value>{subcode}</SOAP-ENV:Value></SOAP-ENV:Subcode>"
                    f"</SOAP-ENV:Code><SOAP-ENV:Reason><SOAP-ENV:Text xml:lang=\"en\">{escape(reason)}"
                    "</SOAP-ENV:Text></SOAP-ENV:Reason></SOAP-ENV:Fault>")


def _now() -> _dt.datetime:
    return _dt.datetime.now(_dt.timezone.utc)


def _stamp(t: _dt.datetime) -> str:
    return t.strftime("%Y-%m-%dT%H:%M:%S.") + f"{t.microsecond // 1000:03d}Z"


def _seconds(duration: str, default: float) -> float:
    """The seconds of a PTnS / PTnMnS duration, default when it cannot be read."""
    m = re.fullmatch(r"\s*P(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+(?:\.\d+)?)S)?)?\s*", duration or "")
    if not m or not duration.strip():
        return default
    h, mi, s = m.groups()
    return int(h or 0) * 3600 + int(mi or 0) * 60 + float(s or 0)


@dataclass
class CameraConfig:
    index: int
    name: str
    host: str  # the address the camera advertises: IP or host name
    port: int
    stream_uri: str  # where the video is, typically rtsp://MEDIAMTX:8554/camN
    snapshot_path: str = ""
    user: str = ""
    password: str = ""
    ptz: bool = True
    motion_period: float = 20.0  # a motion event this often, 0 for none
    motion_length: float = 5.0
    manufacturer: str = "ONVIF Simulator"
    model: str = "SimCam 1080"
    uuid: str = field(default="")

    def __post_init__(self) -> None:
        if not self.uuid:
            self.uuid = camera_uuid(self.index)


class _Subscription:
    def __init__(self, sid: int, termination: float):
        self.sid = sid
        self.termination = termination
        self.queue: list[str] = []
        self.cond = threading.Condition()


class FakeCamera:
    def __init__(self, cfg: CameraConfig, log: Optional[object] = None):
        self.cfg = cfg
        self.log = log
        self.lock = threading.Lock()
        self.subs: dict[int, _Subscription] = {}
        self.next_sid = 1
        self.motion = False
        self.pan = self.tilt = self.zoom = 0.0
        self.velocity = (0.0, 0.0, 0.0)
        self.moving_since = 0.0
        self.presets: dict[str, tuple[str, tuple[float, float, float]]] = {}
        self.stop = threading.Event()
        cam = self

        class Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, *a: object) -> None:
                pass

            def do_GET(self) -> None:
                if self.path.startswith("/snapshot") and cam.cfg.snapshot_path:
                    with open(cam.cfg.snapshot_path, "rb") as f:
                        data = f.read()
                    self._send(200, data, "image/jpeg")
                else:
                    self._send(404, b"not found", "text/plain")

            def do_POST(self) -> None:
                n = int(self.headers.get("Content-Length") or 0)
                body = self.rfile.read(n).decode("utf-8", "replace")
                status, reply, extra = cam.handle(self.path, body)
                self._send(status, reply.encode(), "application/soap+xml; charset=utf-8", extra)

            def _send(self, status: int, data: bytes, ctype: str, extra: Optional[list] = None) -> None:
                try:
                    self.send_response(status)
                    self.send_header("Content-Type", ctype)
                    for k, v in extra or []:
                        self.send_header(k, v)
                    self.send_header("Content-Length", str(len(data)))
                    self.end_headers()
                    self.wfile.write(data)
                except (BrokenPipeError, ConnectionResetError):
                    pass

        self.httpd = ThreadingHTTPServer(("0.0.0.0", cfg.port), Handler)
        self.httpd.daemon_threads = True

    # -- life cycle ---------------------------------------------------------------------------
    @property
    def xaddr(self) -> str:
        return f"http://{self.cfg.host}:{self.cfg.port}/onvif/device_service"

    def start(self) -> None:
        threading.Thread(target=self.httpd.serve_forever, args=(0.2,), daemon=True).start()
        if self.cfg.motion_period > 0:
            threading.Thread(target=self._motion_loop, daemon=True).start()

    def close(self) -> None:
        self.stop.set()
        self.httpd.shutdown()
        self.httpd.server_close()

    # -- events ---------------------------------------------------------------------------------
    def _motion_message(self, state: bool, operation: str) -> str:
        return ("<wsnt:NotificationMessage><wsnt:Topic Dialect=\"http://www.onvif.org/ver10/tev/"
                "topicExpression/ConcreteSet\">tns1:VideoSource/MotionAlarm</wsnt:Topic>"
                f"<wsnt:Message><tt:Message UtcTime=\"{_stamp(_now())}\" PropertyOperation=\"{operation}\">"
                "<tt:Source><tt:SimpleItem Name=\"Source\" Value=\"VideoSource_1\"/></tt:Source>"
                f"<tt:Data><tt:SimpleItem Name=\"State\" Value=\"{'true' if state else 'false'}\"/></tt:Data>"
                "</tt:Message></wsnt:Message></wsnt:NotificationMessage>")

    def _publish(self, message: str) -> None:
        with self.lock:
            subs = list(self.subs.values())
        for s in subs:
            with s.cond:
                s.queue.append(message)
                s.cond.notify_all()

    def trigger_motion(self, state: bool) -> None:
        """Change the motion state now, as a person walking past would."""
        with self.lock:
            if self.motion == state:
                return
            self.motion = state
        self._publish(self._motion_message(state, "Changed"))

    def _motion_loop(self) -> None:
        period, length = self.cfg.motion_period, min(self.cfg.motion_length, self.cfg.motion_period / 2)
        # Spread the cameras so that they do not all fire at once.
        if self.stop.wait(period / 2 + self.cfg.index):
            return
        while not self.stop.is_set():
            self.trigger_motion(True)
            if self.stop.wait(length):
                return
            self.trigger_motion(False)
            if self.stop.wait(period - length):
                return

    # -- PTZ ------------------------------------------------------------------------------------
    def _ptz_position(self) -> tuple[float, float, float]:
        with self.lock:
            dt = time.monotonic() - self.moving_since if any(self.velocity) else 0.0
            vx, vy, vz = self.velocity
            clamp = lambda v, lo=-1.0: max(lo, min(1.0, v))
            return (clamp(self.pan + vx * dt * 0.2), clamp(self.tilt + vy * dt * 0.2),
                    clamp(self.zoom + vz * dt * 0.2, 0.0))

    def _ptz_set(self, pos: tuple[float, float, float], velocity=(0.0, 0.0, 0.0)) -> None:
        with self.lock:
            self.pan, self.tilt, self.zoom = pos
            self.velocity = velocity
            self.moving_since = time.monotonic()

    # -- SOAP -----------------------------------------------------------------------------------
    def _authorized(self, root: etree.Element) -> bool:
        if not self.cfg.user:
            return True
        token = root.find_element("./Header/Security/UsernameToken")
        if token is None:
            return False

        def text(path: str) -> str:
            e = token.find_element(path)
            return e.text().strip() if e is not None else ""
        if text("./Username") != self.cfg.user:
            return False
        want = gosoap.generate_token(self.cfg.user, text("./Nonce"), text("./Created"), self.cfg.password)
        return text("./Password") == want

    def handle(self, path: str, body: str) -> tuple[int, str, list]:
        doc = etree.Document()
        try:
            doc.read_from_string(body)
        except etree.ETreeError:
            return 400, fault("ter:WellFormed", "the request is not well formed"), []
        root = doc.root()
        elements = root.find_elements("./Body/*") if root is not None else []
        if not elements:
            return 400, fault("ter:WellFormed", "empty body"), []
        req = elements[0]
        op = req.Tag
        if op not in PRE_AUTH and not self._authorized(root):
            nonce = os.urandom(8).hex()
            return 400, fault("ter:NotAuthorized", "Sender not Authorized"), [
                ("WWW-Authenticate", f'Digest realm="{self.cfg.name}", qop="auth", nonce="{nonce}"')]
        if self.log is not None:
            self.log.trace().str("camera", self.cfg.name).str("op", op).msg("request")
        handler: Optional[Callable[[etree.Element, str], str]] = getattr(self, "op_" + op, None)
        if handler is None:
            return 400, fault("ter:ActionNotSupported", f"{op} is not implemented by the simulator"), []
        try:
            return 200, envelope(handler(req, path)), []
        except _Fault as f:
            return 400, fault(f.subcode, f.reason), []

    def _base(self) -> str:
        return f"http://{self.cfg.host}:{self.cfg.port}"

    # Device ---------------------------------------------------------------------------------
    def op_GetSystemDateAndTime(self, req: etree.Element, path: str) -> str:
        t = _now()
        return ("<tds:GetSystemDateAndTimeResponse><tds:SystemDateAndTime>"
                "<tt:DateTimeType>NTP</tt:DateTimeType><tt:DaylightSavings>false</tt:DaylightSavings>"
                "<tt:TimeZone><tt:TZ>UTC0</tt:TZ></tt:TimeZone><tt:UTCDateTime>"
                f"<tt:Time><tt:Hour>{t.hour}</tt:Hour><tt:Minute>{t.minute}</tt:Minute><tt:Second>{t.second}</tt:Second></tt:Time>"
                f"<tt:Date><tt:Year>{t.year}</tt:Year><tt:Month>{t.month}</tt:Month><tt:Day>{t.day}</tt:Day></tt:Date>"
                "</tt:UTCDateTime></tds:SystemDateAndTime></tds:GetSystemDateAndTimeResponse>")

    def op_GetCapabilities(self, req: etree.Element, path: str) -> str:
        b = self._base()
        ptz = f"<tt:PTZ><tt:XAddr>{b}/onvif/ptz_service</tt:XAddr></tt:PTZ>" if self.cfg.ptz else ""
        return ("<tds:GetCapabilitiesResponse><tds:Capabilities>"
                f"<tt:Device><tt:XAddr>{b}/onvif/device_service</tt:XAddr>"
                "<tt:System><tt:DiscoveryResolve>true</tt:DiscoveryResolve><tt:DiscoveryBye>true</tt:DiscoveryBye>"
                "<tt:RemoteDiscovery>false</tt:RemoteDiscovery><tt:SystemBackup>false</tt:SystemBackup>"
                "<tt:SystemLogging>false</tt:SystemLogging><tt:FirmwareUpgrade>false</tt:FirmwareUpgrade>"
                "</tt:System></tt:Device>"
                f"<tt:Events><tt:XAddr>{b}/onvif/events_service</tt:XAddr>"
                "<tt:WSSubscriptionPolicySupport>false</tt:WSSubscriptionPolicySupport>"
                "<tt:WSPullPointSupport>true</tt:WSPullPointSupport>"
                "<tt:WSPausableSubscriptionManagerInterfaceSupport>false</tt:WSPausableSubscriptionManagerInterfaceSupport>"
                "</tt:Events>"
                f"<tt:Media><tt:XAddr>{b}/onvif/media_service</tt:XAddr><tt:StreamingCapabilities>"
                "<tt:RTPMulticast>false</tt:RTPMulticast><tt:RTP_TCP>true</tt:RTP_TCP>"
                "<tt:RTP_RTSP_TCP>true</tt:RTP_RTSP_TCP></tt:StreamingCapabilities></tt:Media>"
                f"{ptz}</tds:Capabilities></tds:GetCapabilitiesResponse>")

    def op_GetServices(self, req: etree.Element, path: str) -> str:
        b = self._base()
        services = [("http://www.onvif.org/ver10/device/wsdl", "device_service"),
                    ("http://www.onvif.org/ver10/media/wsdl", "media_service"),
                    ("http://www.onvif.org/ver10/events/wsdl", "events_service")]
        if self.cfg.ptz:
            services.append(("http://www.onvif.org/ver20/ptz/wsdl", "ptz_service"))
        return ("<tds:GetServicesResponse>" + "".join(
            f"<tds:Service><tds:Namespace>{ns}</tds:Namespace><tds:XAddr>{b}/onvif/{p}</tds:XAddr>"
            "<tds:Version><tt:Major>2</tt:Major><tt:Minor>60</tt:Minor></tds:Version></tds:Service>"
            for ns, p in services) + "</tds:GetServicesResponse>")

    def op_GetDeviceInformation(self, req: etree.Element, path: str) -> str:
        c = self.cfg
        return ("<tds:GetDeviceInformationResponse>"
                f"<tds:Manufacturer>{escape(c.manufacturer)}</tds:Manufacturer><tds:Model>{escape(c.model)}</tds:Model>"
                "<tds:FirmwareVersion>1.0.0</tds:FirmwareVersion>"
                f"<tds:SerialNumber>SIM{c.index:06d}</tds:SerialNumber><tds:HardwareId>{c.index}</tds:HardwareId>"
                "</tds:GetDeviceInformationResponse>")

    def op_GetScopes(self, req: etree.Element, path: str) -> str:
        scopes = ["onvif://www.onvif.org/type/video_encoder", "onvif://www.onvif.org/Profile/Streaming",
                  f"onvif://www.onvif.org/name/{self.cfg.name}", "onvif://www.onvif.org/location/simulator"]
        return ("<tds:GetScopesResponse>" + "".join(
            f"<tds:Scopes><tt:ScopeDef>Fixed</tt:ScopeDef><tt:ScopeItem>{s}</tt:ScopeItem></tds:Scopes>"
            for s in scopes) + "</tds:GetScopesResponse>")

    def op_GetHostname(self, req: etree.Element, path: str) -> str:
        return ("<tds:GetHostnameResponse><tds:HostnameInformation><tt:FromDHCP>false</tt:FromDHCP>"
                f"<tt:Name>{self.cfg.name}</tt:Name></tds:HostnameInformation></tds:GetHostnameResponse>")

    def op_GetEndpointReference(self, req: etree.Element, path: str) -> str:
        return f"<tds:GetEndpointReferenceResponse><tds:GUID>{self.cfg.uuid}</tds:GUID></tds:GetEndpointReferenceResponse>"

    def op_GetUsers(self, req: etree.Element, path: str) -> str:
        user = self.cfg.user or "admin"
        return (f"<tds:GetUsersResponse><tds:User><tt:Username>{escape(user)}</tt:Username>"
                "<tt:UserLevel>Administrator</tt:UserLevel></tds:User></tds:GetUsersResponse>")

    def op_GetNetworkInterfaces(self, req: etree.Element, path: str) -> str:
        mac = "02:00:00:00:%02x:%02x" % (self.cfg.index // 256 % 256, self.cfg.index % 256)
        return ('<tds:GetNetworkInterfacesResponse><tds:NetworkInterfaces token="eth0">'
                f"<tt:Enabled>true</tt:Enabled><tt:Info><tt:Name>eth0</tt:Name><tt:HwAddress>{mac}</tt:HwAddress>"
                "<tt:MTU>1500</tt:MTU></tt:Info><tt:IPv4><tt:Enabled>true</tt:Enabled><tt:Config>"
                f"<tt:Manual><tt:Address>{self.cfg.host}</tt:Address><tt:PrefixLength>24</tt:PrefixLength></tt:Manual>"
                "<tt:DHCP>false</tt:DHCP></tt:Config></tt:IPv4></tds:NetworkInterfaces>"
                "</tds:GetNetworkInterfacesResponse>")

    def op_GetNetworkProtocols(self, req: etree.Element, path: str) -> str:
        return ("<tds:GetNetworkProtocolsResponse>"
                f"<tds:NetworkProtocols><tt:Name>HTTP</tt:Name><tt:Enabled>true</tt:Enabled><tt:Port>{self.cfg.port}</tt:Port></tds:NetworkProtocols>"
                "<tds:NetworkProtocols><tt:Name>RTSP</tt:Name><tt:Enabled>true</tt:Enabled><tt:Port>8554</tt:Port></tds:NetworkProtocols>"
                "</tds:GetNetworkProtocolsResponse>")

    def op_GetDNS(self, req: etree.Element, path: str) -> str:
        return ("<tds:GetDNSResponse><tds:DNSInformation><tt:FromDHCP>false</tt:FromDHCP>"
                "</tds:DNSInformation></tds:GetDNSResponse>")

    def op_GetNTP(self, req: etree.Element, path: str) -> str:
        return ("<tds:GetNTPResponse><tds:NTPInformation><tt:FromDHCP>false</tt:FromDHCP>"
                "</tds:NTPInformation></tds:GetNTPResponse>")

    def op_GetNetworkDefaultGateway(self, req: etree.Element, path: str) -> str:
        return "<tds:GetNetworkDefaultGatewayResponse><tds:NetworkGateway/></tds:GetNetworkDefaultGatewayResponse>"

    def op_GetDiscoveryMode(self, req: etree.Element, path: str) -> str:
        return "<tds:GetDiscoveryModeResponse><tds:DiscoveryMode>Discoverable</tds:DiscoveryMode></tds:GetDiscoveryModeResponse>"

    def op_GetWsdlUrl(self, req: etree.Element, path: str) -> str:
        return "<tds:GetWsdlUrlResponse><tds:WsdlUrl>http://www.onvif.org/</tds:WsdlUrl></tds:GetWsdlUrlResponse>"

    def op_SystemReboot(self, req: etree.Element, path: str) -> str:
        return "<tds:SystemRebootResponse><tds:Message>Rebooting (simulated)</tds:Message></tds:SystemRebootResponse>"

    def op_GetServiceCapabilities(self, req: etree.Element, path: str) -> str:
        if "media" in path:
            return ("<trt:GetServiceCapabilitiesResponse><trt:Capabilities SnapshotUri=\"true\" Rotation=\"false\">"
                    "<trt:ProfileCapabilities MaximumNumberOfProfiles=\"2\"/><trt:StreamingCapabilities "
                    "RTPMulticast=\"false\" RTP_TCP=\"true\" RTP_RTSP_TCP=\"true\"/></trt:Capabilities>"
                    "</trt:GetServiceCapabilitiesResponse>")
        if "ptz" in path:
            return "<tptz:GetServiceCapabilitiesResponse><tptz:Capabilities MoveStatus=\"true\" StatusPosition=\"true\"/></tptz:GetServiceCapabilitiesResponse>"
        if "event" in path:
            return ("<tev:GetServiceCapabilitiesResponse><tev:Capabilities WSPullPointSupport=\"true\" "
                    "WSSubscriptionPolicySupport=\"false\" MaxPullPoints=\"8\"/></tev:GetServiceCapabilitiesResponse>")
        return ("<tds:GetServiceCapabilitiesResponse><tds:Capabilities><tds:Network/><tds:Security "
                "UsernameToken=\"true\"/><tds:System DiscoveryResolve=\"true\"/></tds:Capabilities>"
                "</tds:GetServiceCapabilitiesResponse>")

    # Media ----------------------------------------------------------------------------------
    def _profile_xml(self, tag: str) -> str:
        ptz = ('<tt:PTZConfiguration token="PTZ_1"><tt:Name>PTZ</tt:Name><tt:UseCount>1</tt:UseCount>'
               "<tt:NodeToken>Node_1</tt:NodeToken></tt:PTZConfiguration>") if self.cfg.ptz else ""
        return (f'<{tag} token="Profile_1" fixed="true"><tt:Name>MainStream</tt:Name>'
                + self._video_source_configuration("tt:VideoSourceConfiguration")
                + self._video_encoder_configuration("tt:VideoEncoderConfiguration")
                + ptz + f"</{tag}>")

    def _video_source_configuration(self, tag: str) -> str:
        return (f'<{tag} token="VSC_1"><tt:Name>VideoSource</tt:Name><tt:UseCount>1</tt:UseCount>'
                '<tt:SourceToken>VideoSource_1</tt:SourceToken><tt:Bounds x="0" y="0" width="1280" height="720"/>'
                f"</{tag}>")

    def _video_encoder_configuration(self, tag: str) -> str:
        return (f'<{tag} token="VEC_1"><tt:Name>H264</tt:Name><tt:UseCount>1</tt:UseCount>'
                "<tt:Encoding>H264</tt:Encoding><tt:Resolution><tt:Width>1280</tt:Width><tt:Height>720</tt:Height>"
                "</tt:Resolution><tt:Quality>5</tt:Quality><tt:RateControl><tt:FrameRateLimit>25</tt:FrameRateLimit>"
                "<tt:EncodingInterval>1</tt:EncodingInterval><tt:BitrateLimit>2048</tt:BitrateLimit></tt:RateControl>"
                "<tt:H264><tt:GovLength>25</tt:GovLength><tt:H264Profile>Baseline</tt:H264Profile></tt:H264>"
                "<tt:SessionTimeout>PT60S</tt:SessionTimeout>"
                f"</{tag}>")

    def _profile_token(self, req: etree.Element) -> str:
        e = req.find_element("./ProfileToken")
        token = e.text().strip() if e is not None else ""
        if token != "Profile_1":
            raise _Fault("ter:NoProfile", f"no profile {token!r}")
        return token

    def op_GetProfiles(self, req: etree.Element, path: str) -> str:
        return "<trt:GetProfilesResponse>" + self._profile_xml("trt:Profiles") + "</trt:GetProfilesResponse>"

    def op_GetProfile(self, req: etree.Element, path: str) -> str:
        self._profile_token(req)
        return "<trt:GetProfileResponse>" + self._profile_xml("trt:Profile") + "</trt:GetProfileResponse>"

    def op_GetStreamUri(self, req: etree.Element, path: str) -> str:
        self._profile_token(req)
        return ("<trt:GetStreamUriResponse><trt:MediaUri>"
                f"<tt:Uri>{escape(self.cfg.stream_uri)}</tt:Uri><tt:InvalidAfterConnect>false</tt:InvalidAfterConnect>"
                "<tt:InvalidAfterReboot>false</tt:InvalidAfterReboot><tt:Timeout>PT0S</tt:Timeout>"
                "</trt:MediaUri></trt:GetStreamUriResponse>")

    def op_GetSnapshotUri(self, req: etree.Element, path: str) -> str:
        self._profile_token(req)
        return ("<trt:GetSnapshotUriResponse><trt:MediaUri>"
                f"<tt:Uri>{self._base()}/snapshot.jpg</tt:Uri><tt:InvalidAfterConnect>false</tt:InvalidAfterConnect>"
                "<tt:InvalidAfterReboot>false</tt:InvalidAfterReboot><tt:Timeout>PT0S</tt:Timeout>"
                "</trt:MediaUri></trt:GetSnapshotUriResponse>")

    def op_GetVideoSources(self, req: etree.Element, path: str) -> str:
        return ('<trt:GetVideoSourcesResponse><trt:VideoSources token="VideoSource_1"><tt:Framerate>25</tt:Framerate>'
                "<tt:Resolution><tt:Width>1280</tt:Width><tt:Height>720</tt:Height></tt:Resolution>"
                "</trt:VideoSources></trt:GetVideoSourcesResponse>")

    def op_GetVideoSourceConfigurations(self, req: etree.Element, path: str) -> str:
        return ("<trt:GetVideoSourceConfigurationsResponse>"
                + self._video_source_configuration("trt:Configurations")
                + "</trt:GetVideoSourceConfigurationsResponse>")

    def op_GetVideoEncoderConfigurations(self, req: etree.Element, path: str) -> str:
        return ("<trt:GetVideoEncoderConfigurationsResponse>"
                + self._video_encoder_configuration("trt:Configurations")
                + "</trt:GetVideoEncoderConfigurationsResponse>")

    def op_GetVideoEncoderConfiguration(self, req: etree.Element, path: str) -> str:
        return ("<trt:GetVideoEncoderConfigurationResponse>"
                + self._video_encoder_configuration("trt:Configuration")
                + "</trt:GetVideoEncoderConfigurationResponse>")

    # PTZ ------------------------------------------------------------------------------------
    def _require_ptz(self) -> None:
        if not self.cfg.ptz:
            raise _Fault("ter:ActionNotSupported", "this camera has no PTZ")

    def _node_xml(self, tag: str) -> str:
        return (f'<{tag} token="Node_1"><tt:Name>PTZNode</tt:Name><tt:SupportedPTZSpaces>'
                "<tt:ContinuousPanTiltVelocitySpace><tt:URI>http://www.onvif.org/ver10/tptz/PanTiltSpaces/"
                "VelocityGenericSpace</tt:URI><tt:XRange><tt:Min>-1</tt:Min><tt:Max>1</tt:Max></tt:XRange>"
                "<tt:YRange><tt:Min>-1</tt:Min><tt:Max>1</tt:Max></tt:YRange></tt:ContinuousPanTiltVelocitySpace>"
                "</tt:SupportedPTZSpaces><tt:MaximumNumberOfPresets>32</tt:MaximumNumberOfPresets>"
                f"<tt:HomeSupported>true</tt:HomeSupported></{tag}>")

    def op_GetNodes(self, req: etree.Element, path: str) -> str:
        self._require_ptz()
        return "<tptz:GetNodesResponse>" + self._node_xml("tptz:PTZNode") + "</tptz:GetNodesResponse>"

    def op_GetNode(self, req: etree.Element, path: str) -> str:
        self._require_ptz()
        return "<tptz:GetNodeResponse>" + self._node_xml("tptz:PTZNode") + "</tptz:GetNodeResponse>"

    def _ptz_configuration(self, tag: str) -> str:
        return (f'<{tag} token="PTZ_1"><tt:Name>PTZ</tt:Name><tt:UseCount>1</tt:UseCount>'
                f"<tt:NodeToken>Node_1</tt:NodeToken><tt:DefaultPTZTimeout>PT5S</tt:DefaultPTZTimeout></{tag}>")

    def op_GetConfigurations(self, req: etree.Element, path: str) -> str:
        self._require_ptz()
        return ("<tptz:GetConfigurationsResponse>" + self._ptz_configuration("tptz:PTZConfiguration")
                + "</tptz:GetConfigurationsResponse>")

    def op_GetConfiguration(self, req: etree.Element, path: str) -> str:
        self._require_ptz()
        return ("<tptz:GetConfigurationResponse>" + self._ptz_configuration("tptz:PTZConfiguration")
                + "</tptz:GetConfigurationResponse>")

    def op_GetStatus(self, req: etree.Element, path: str) -> str:
        self._require_ptz()
        p, t, z = self._ptz_position()
        moving = "MOVING" if any(self.velocity) else "IDLE"
        return ("<tptz:GetStatusResponse><tptz:PTZStatus><tt:Position>"
                f'<tt:PanTilt x="{p:.4f}" y="{t:.4f}"/><tt:Zoom x="{z:.4f}"/></tt:Position>'
                f"<tt:MoveStatus><tt:PanTilt>{moving}</tt:PanTilt><tt:Zoom>{moving}</tt:Zoom></tt:MoveStatus>"
                f"<tt:UtcTime>{_stamp(_now())}</tt:UtcTime></tptz:PTZStatus></tptz:GetStatusResponse>")

    @staticmethod
    def _vector(req: etree.Element, path: str) -> tuple[float, float, float]:
        pt = req.find_element(path + "/PanTilt")
        zm = req.find_element(path + "/Zoom")

        def f(e: Optional[etree.Element], k: str) -> float:
            try:
                return float(e.select_attr_value(k, "0")) if e is not None else 0.0
            except ValueError:
                return 0.0
        return f(pt, "x"), f(pt, "y"), f(zm, "x")

    def op_ContinuousMove(self, req: etree.Element, path: str) -> str:
        self._require_ptz()
        self._profile_token(req)
        self._ptz_set(self._ptz_position(), self._vector(req, "./Velocity"))
        return "<tptz:ContinuousMoveResponse/>"

    def op_Stop(self, req: etree.Element, path: str) -> str:
        self._require_ptz()
        self._ptz_set(self._ptz_position())
        return "<tptz:StopResponse/>"

    def op_AbsoluteMove(self, req: etree.Element, path: str) -> str:
        self._require_ptz()
        self._profile_token(req)
        self._ptz_set(self._vector(req, "./Position"))
        return "<tptz:AbsoluteMoveResponse/>"

    def op_RelativeMove(self, req: etree.Element, path: str) -> str:
        self._require_ptz()
        self._profile_token(req)
        p, t, z = self._ptz_position()
        dp, dt, dz = self._vector(req, "./Translation")
        self._ptz_set((max(-1, min(1, p + dp)), max(-1, min(1, t + dt)), max(0, min(1, z + dz))))
        return "<tptz:RelativeMoveResponse/>"

    def op_GotoHomePosition(self, req: etree.Element, path: str) -> str:
        self._require_ptz()
        self._ptz_set((0.0, 0.0, 0.0))
        return "<tptz:GotoHomePositionResponse/>"

    def op_GetPresets(self, req: etree.Element, path: str) -> str:
        self._require_ptz()
        with self.lock:
            presets = dict(self.presets)
        return "<tptz:GetPresetsResponse>" + "".join(
            f'<tptz:Preset token="{tok}"><tt:Name>{escape(name)}</tt:Name><tt:PTZPosition>'
            f'<tt:PanTilt x="{p}" y="{t}"/><tt:Zoom x="{z}"/></tt:PTZPosition></tptz:Preset>'
            for tok, (name, (p, t, z)) in presets.items()) + "</tptz:GetPresetsResponse>"

    def op_SetPreset(self, req: etree.Element, path: str) -> str:
        self._require_ptz()
        e = req.find_element("./PresetName")
        name = e.text().strip() if e is not None else ""
        with self.lock:
            token = f"Preset_{len(self.presets) + 1}"
            self.presets[token] = (name or token, (self.pan, self.tilt, self.zoom))
        return f"<tptz:SetPresetResponse><tptz:PresetToken>{token}</tptz:PresetToken></tptz:SetPresetResponse>"

    def op_GotoPreset(self, req: etree.Element, path: str) -> str:
        self._require_ptz()
        e = req.find_element("./PresetToken")
        token = e.text().strip() if e is not None else ""
        with self.lock:
            preset = self.presets.get(token)
        if preset is None:
            raise _Fault("ter:NoToken", f"no preset {token!r}")
        self._ptz_set(preset[1])
        return "<tptz:GotoPresetResponse/>"

    def op_GetPresetTours(self, req: etree.Element, path: str) -> str:
        self._require_ptz()
        return "<tptz:GetPresetToursResponse/>"

    # Events ---------------------------------------------------------------------------------
    def op_GetEventProperties(self, req: etree.Element, path: str) -> str:
        return ("<tev:GetEventPropertiesResponse>"
                "<tev:TopicNamespaceLocation>http://www.onvif.org/onvif/ver10/topics/topicns.xml</tev:TopicNamespaceLocation>"
                "<wsnt:FixedTopicSet>true</wsnt:FixedTopicSet>"
                "<wstop:TopicSet xmlns:wstop=\"http://docs.oasis-open.org/wsn/t-1\"><tns1:VideoSource><MotionAlarm "
                "wstop:topic=\"true\"><tt:MessageDescription IsProperty=\"true\"><tt:Source><tt:SimpleItemDescription "
                "Name=\"Source\" Type=\"tt:ReferenceToken\"/></tt:Source><tt:Data><tt:SimpleItemDescription "
                "Name=\"State\" Type=\"xs:boolean\"/></tt:Data></tt:MessageDescription></MotionAlarm>"
                "</tns1:VideoSource></wstop:TopicSet>"
                "<wsnt:TopicExpressionDialect>http://www.onvif.org/ver10/tev/topicExpression/ConcreteSet</wsnt:TopicExpressionDialect>"
                "<tev:MessageContentFilterDialect>http://www.onvif.org/ver10/tev/messageContentFilter/ItemFilter</tev:MessageContentFilterDialect>"
                "<tev:MessageContentSchemaLocation>http://www.onvif.org/onvif/ver10/schema/onvif.xsd</tev:MessageContentSchemaLocation>"
                "</tev:GetEventPropertiesResponse>")

    def _expire(self) -> None:
        now = time.monotonic()
        with self.lock:
            for sid in [s for s, sub in self.subs.items() if sub.termination < now]:
                del self.subs[sid]

    def op_CreatePullPointSubscription(self, req: etree.Element, path: str) -> str:
        self._expire()
        e = req.find_element("./InitialTerminationTime")
        ttl = _seconds(e.text() if e is not None else "", 60.0)
        with self.lock:
            if len(self.subs) >= 8:
                raise _Fault("ter:MaxPullPoints", "too many pull points")
            sid = self.next_sid
            self.next_sid += 1
            sub = self.subs[sid] = _Subscription(sid, time.monotonic() + ttl)
            state = self.motion
        # The Initialized message tells a new subscriber the current state of the property.
        sub.queue.append(self._motion_message(state, "Initialized"))
        now = _now()
        return ("<tev:CreatePullPointSubscriptionResponse><tev:SubscriptionReference>"
                f"<wsa:Address>{self._base()}/onvif/subscription/{sid}</wsa:Address></tev:SubscriptionReference>"
                f"<wsnt:CurrentTime>{_stamp(now)}</wsnt:CurrentTime>"
                f"<wsnt:TerminationTime>{_stamp(now + _dt.timedelta(seconds=ttl))}</wsnt:TerminationTime>"
                "</tev:CreatePullPointSubscriptionResponse>")

    def _subscription(self, path: str) -> _Subscription:
        m = re.search(r"/subscription/(\d+)", path)
        with self.lock:
            sub = self.subs.get(int(m.group(1))) if m else None
        if sub is None or sub.termination < time.monotonic():
            raise _Fault("ter:InvalidArgVal", "no such subscription")
        return sub

    def op_PullMessages(self, req: etree.Element, path: str) -> str:
        sub = self._subscription(path)
        e = req.find_element("./Timeout")
        timeout = min(_seconds(e.text() if e is not None else "", 10.0), 60.0)
        e = req.find_element("./MessageLimit")
        try:
            limit = max(1, int(e.text().strip())) if e is not None else 100
        except ValueError:
            limit = 100
        with sub.cond:
            deadline = time.monotonic() + timeout
            while not sub.queue and not self.stop.is_set():
                left = deadline - time.monotonic()
                if left <= 0:
                    break
                sub.cond.wait(min(left, 0.5))
            messages, sub.queue = sub.queue[:limit], sub.queue[limit:]
        # PullMessages is the keep-alive (ONVIF Core 9.1.1).
        sub.termination = max(sub.termination, time.monotonic() + timeout + 60)
        now = _now()
        return ("<tev:PullMessagesResponse>"
                f"<tev:CurrentTime>{_stamp(now)}</tev:CurrentTime>"
                f"<tev:TerminationTime>{_stamp(now + _dt.timedelta(seconds=60))}</tev:TerminationTime>"
                + "".join(messages) + "</tev:PullMessagesResponse>")

    def op_Renew(self, req: etree.Element, path: str) -> str:
        sub = self._subscription(path)
        sub.termination = time.monotonic() + 60
        now = _now()
        return (f"<wsnt:RenewResponse><wsnt:TerminationTime>{_stamp(now + _dt.timedelta(seconds=60))}"
                f"</wsnt:TerminationTime><wsnt:CurrentTime>{_stamp(now)}</wsnt:CurrentTime></wsnt:RenewResponse>")

    def op_Unsubscribe(self, req: etree.Element, path: str) -> str:
        sub = self._subscription(path)
        with self.lock:
            self.subs.pop(sub.sid, None)
        return "<wsnt:UnsubscribeResponse/>"

    def op_SetSynchronizationPoint(self, req: etree.Element, path: str) -> str:
        sub = self._subscription(path)
        with sub.cond:
            sub.queue.append(self._motion_message(self.motion, "Initialized"))
            sub.cond.notify_all()
        return "<tev:SetSynchronizationPointResponse/>"


class _Fault(Exception):
    def __init__(self, subcode: str, reason: str):
        super().__init__(reason)
        self.subcode, self.reason = subcode, reason
