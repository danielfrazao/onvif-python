# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# SPDX-License-Identifier: MIT

"""Ports of xsd/onvif/{itemlist,namespace,redaction,systemdatetime}_test.go."""

import pytest

from onvif import gojson, goxml, xsd
from onvif.xsd import onvif

TT_NS = "http://www.onvif.org/ver10/schema"


def wrap(elem, inner):
    return f'<{elem} xmlns:tt="{TT_NS}">{inner}</{elem}>'


MESSAGE_SOURCE = """<Source xmlns="http://www.onvif.org/ver10/schema">
  <SimpleItem Name="VideoSourceConfigurationToken" Value="1"/>
  <SimpleItem Name="VideoAnalyticsConfigurationToken" Value="2"/>
  <SimpleItem Value="MyImportantFence1" Name="Rule"/>
</Source>"""


def test_item_list_holds_every_item():
    lst = goxml.unmarshal(MESSAGE_SOURCE, onvif.ItemList)
    assert [i.Name for i in lst.SimpleItem] == [
        "VideoSourceConfigurationToken", "VideoAnalyticsConfigurationToken", "Rule"]


def test_element_item_keeps_its_value():
    doc = """<Parameters xmlns="http://www.onvif.org/ver10/schema">
  <ElementItem Name="Field"><PolygonConfiguration>17</PolygonConfiguration></ElementItem>
</Parameters>"""
    lst = goxml.unmarshal(doc, onvif.ItemList)
    assert len(lst.ElementItem) == 1
    assert lst.ElementItem[0].Name == "Field"
    assert lst.ElementItem[0].Value == "<PolygonConfiguration>17</PolygonConfiguration>"


def test_message_attributes_are_unqualified():
    doc = """<Message xmlns="http://www.onvif.org/ver10/schema"
  UtcTime="2026-09-10T14:02:40Z" PropertyOperation="Initialized">
  <Data><SimpleItem Name="State" Value="true"/></Data>
</Message>"""
    m = goxml.unmarshal(doc, onvif.Message)
    assert m.UtcTime == "2026-09-10T14:02:40Z"
    assert m.PropertyOperation == "Initialized"
    assert len(m.Data.SimpleItem) == 1
    b = goxml.marshal(m)
    assert ":UtcTime=" not in b and ":PropertyOperation=" not in b


def test_property_operation_is_omitted_on_an_ordinary_event():
    assert "PropertyOperation" not in goxml.marshal(onvif.Message(UtcTime="2026-09-10T14:02:40Z"))


def test_user_unmarshals_from_device_namespace():
    u = goxml.unmarshal(wrap("User", "<tt:Username>admin</tt:Username><tt:Password>PW</tt:Password>"
                             "<tt:UserLevel>Administrator</tt:UserLevel>"), onvif.User)
    assert u.Username == "admin" and u.UserLevel == "Administrator"


def test_nested_network_interface_unmarshals():
    n = goxml.unmarshal(wrap("NetworkInterface", """
        <tt:Enabled>true</tt:Enabled>
        <tt:Info><tt:Name>eth0</tt:Name><tt:HwAddress>00:11:22:33:44:55</tt:HwAddress><tt:MTU>1500</tt:MTU></tt:Info>"""),
        onvif.NetworkInterface)
    assert n.Info.Name == "eth0" and n.Info.HwAddress == "00:11:22:33:44:55"


def test_namespaced_attribute_unmarshals():
    doc = ('<BinaryData xmlns:xmime="http://www.w3.org/2005/05/xmlmime" '
           'xmime:contentType="image/jpeg"><Data>abc</Data></BinaryData>')
    assert goxml.unmarshal(doc, onvif.BinaryData).X == "image/jpeg"


def test_marshal_keeps_the_schema_namespace():
    assert TT_NS in goxml.marshal(onvif.User(Username="admin", UserLevel="Administrator"))


def test_simple_item_attributes_round_trip():
    doc = """<Config xmlns:tt="http://www.onvif.org/ver10/schema" Name="MotionDetector" Type="tt:Motion">
  <tt:Parameters>
    <tt:SimpleItem Name="Sensitivity" Value="70"/>
  </tt:Parameters>
</Config>"""
    c = goxml.unmarshal(doc, onvif.Config)
    assert c.Name == "MotionDetector"
    assert len(c.Parameters.SimpleItem) == 1
    assert c.Parameters.SimpleItem[0].Name == "Sensitivity"
    assert c.Parameters.SimpleItem[0].Value == "70"


def test_simple_item_marshals_unqualified_attributes():
    got = goxml.marshal(onvif.SimpleItem(Name="Sensitivity", Value="70"))
    assert ":Name=" not in got and ":Value=" not in got
    assert 'Name="Sensitivity"' in got and 'Value="70"' in got


def test_attachment_data_content_type_is_qualified():
    b = goxml.marshal(onvif.AttachmentData(ContentType="image/jpeg"))
    assert "http://www.w3.org/2005/05/xmlmime" in b
    doc = ('<AttachmentData xmlns:xmime="http://www.w3.org/2005/05/xmlmime" '
           'xmime:contentType="image/jpeg"/>')
    assert goxml.unmarshal(doc, onvif.AttachmentData).ContentType == "image/jpeg"


def test_binary_data_content_type_stays_qualified():
    doc = ('<BinaryData xmlns:xmime="http://www.w3.org/2005/05/xmlmime" '
           'xmime:contentType="image/png"/>')
    assert goxml.unmarshal(doc, onvif.BinaryData).X == "image/png"


SECRET = "hunter2-SUPER-SECRET"


@pytest.mark.parametrize("value", [
    onvif.User(Username="admin", Password=SECRET),
    onvif.RemoteUser(Username="admin", Password=SECRET),
    onvif.Dot11PSKSet(Key=SECRET),
    onvif.Dot11PSKSet(Passphrase=SECRET),
    onvif.CertificateWithPrivateKey(PrivateKey=onvif.BinaryData()),
    onvif.EAPMethodConfiguration(Password=SECRET),
])
def test_secrets_are_not_serialised_to_json(value):
    assert SECRET not in gojson.marshal(value)
    assert SECRET not in repr(value)


@pytest.mark.parametrize("value", [
    onvif.User(Username="admin", Password=SECRET),
    onvif.RemoteUser(Username="admin", Password=SECRET),
    onvif.EAPMethodConfiguration(Password=SECRET),
])
def test_secrets_still_marshal_to_xml(value):
    assert SECRET in goxml.marshal(value)


def test_non_secret_fields_survive():
    b = gojson.marshal(onvif.User(Username="admin", Password=SECRET, UserLevel="Administrator"))
    assert "admin" in b and "Administrator" in b


def test_an_item_list_is_not_redacted_because_it_cannot_be():
    lst = onvif.ItemList(SimpleItem=[onvif.SimpleItem(Name="Password", Value=SECRET)],
                         ElementItem=[onvif.ElementItem(Name="VendorBlob", Value="<Password>" + SECRET + "</Password>")])
    assert SECRET in gojson.marshal(lst)


def test_system_date_time_unmarshals_the_structured_utc_date_time():
    body = wrap("tds:SystemDateAndTime", """
        <tt:DateTimeType>NTP</tt:DateTimeType>
        <tt:DaylightSavings>true</tt:DaylightSavings>
        <tt:TimeZone><tt:TZ>CET-1CEST,M3.5.0,M10.5.0/3</tt:TZ></tt:TimeZone>
        <tt:UTCDateTime>
            <tt:Time><tt:Hour>14</tt:Hour><tt:Minute>5</tt:Minute><tt:Second>6</tt:Second></tt:Time>
            <tt:Date><tt:Year>2026</tt:Year><tt:Month>8</tt:Month><tt:Day>31</tt:Day></tt:Date>
        </tt:UTCDateTime>
        <tt:LocalDateTime>
            <tt:Time><tt:Hour>16</tt:Hour><tt:Minute>5</tt:Minute><tt:Second>6</tt:Second></tt:Time>
            <tt:Date><tt:Year>2026</tt:Year><tt:Month>8</tt:Month><tt:Day>31</tt:Day></tt:Date>
        </tt:LocalDateTime>""")
    got = goxml.unmarshal(body, onvif.SystemDateTime)
    u = got.UTCDateTime
    assert (u.Date.Year, u.Date.Month, u.Date.Day, u.Time.Hour, u.Time.Minute, u.Time.Second) == \
        (2026, 8, 31, 14, 5, 6)
    assert got.LocalDateTime.Time.Hour == 16 and got.LocalDateTime.Date.Year == 2026
    assert got.TimeZone.TZ == "CET-1CEST,M3.5.0,M10.5.0/3"
    assert got.DaylightSavings is True
    assert got.DateTimeType == "NTP"


def test_system_date_time_tolerates_an_absent_utc_date_time():
    got = goxml.unmarshal(wrap("tds:SystemDateAndTime", "<tt:DateTimeType>Manual</tt:DateTimeType>"),
                          onvif.SystemDateTime)
    assert got.UTCDateTime.Date.Year == 0
