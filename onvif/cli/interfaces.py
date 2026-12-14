# Copyright (C) 2026 Daniel Frazão
# Copyright (C) 2022-2026 Jean-Francois SMIGIELSKI
#
# SPDX-License-Identifier: MIT

from __future__ import annotations

import re

from ..wsd import interfaces as _itf

# Shared by discover and streams so the two cannot drift.
ALL_INTERFACES_HELP = "probe the container and VM interfaces too"

# Name prefixes of the devices a container runtime, a hypervisor or a CNI plugin creates. A
# denylist on purpose, and it will age: an unknown virtual device gets probed and the
# result is noise rather than a wrong answer, while an allowlist of en*/eth*/wl* would be
# silently wrong on br0, bond0 and vendor-renamed NICs. "tunl" and not "tun", which would
# take an OpenVPN tun0 with it.
VIRTUAL_INTERFACE_PREFIXES = [
    "docker",  # docker0, docker_gwbridge
    "veth",  # the host end of a container's pair, and weave's vethwe-*
    "virbr", "vnet",  # libvirt bridges (incl. virbr0-nic) and guest taps
    "vmnet", "vboxnet",  # VMware, VirtualBox
    "lxdbr", "lxcbr", "incusbr",  # LXD, LXC, Incus
    "fwbr", "fwln", "fwpr",  # Proxmox firewall bridges
    "podman", "nerdctl", "cni",  # podman1, nerdctl0, cni0, cni-podman0
    "flannel.", "cali", "cilium_",  # Kubernetes CNIs
    "weave", "datapath", "kube-",  # weave, kube-ipvs0, kube-bridge
    "vxlan.", "genev_sys_", "vxlan_sys_", "ovs-",  # overlays and Open vSwitch
    "dummy", "ifb", "nlmon", "teql",  # kernel pseudo devices
    "gre", "tunl", "sit", "erspan", "ip_vti", "ip6tnl", "ip6gre",  # kernel tunnel stubs
    "zt",  # ZeroTier
]

# Docker's user-defined bridge: "br-" and the first 12 hex digits of the network id. The
# shape is the point: br0, bridge0 and OpenWrt's br-lan are real LAN bridges.
DOCKER_BRIDGE = re.compile(r"^br-[0-9a-f]{12}\Z")


def is_virtual_interface_name(name: str) -> bool:
    """Whether name designates a container, VM or overlay device. The name and nothing
    else: inside a container the probeable NIC is a veth end named eth0, which is in
    neither table, and that case has to keep working."""
    if DOCKER_BRIDGE.match(name):
        return True
    return any(name.startswith(p) for p in VIRTUAL_INTERFACE_PREFIXES)


def probeable_interface_names(interfaces: list[_itf.Interface], all: bool) -> tuple[list[str], list[str]]:
    """Split the interfaces into those worth a probe and those dropped, in input order.

    Up and non-loopback either way; by default also multicast-capable -- WS-Discovery is
    multicast-only -- and not a tooling device. ``all`` lifts both.
    """
    probeable: list[str] = []
    skipped: list[str] = []
    for itf in interfaces:
        if not itf.flags & _itf.FLAG_UP or itf.flags & _itf.FLAG_LOOPBACK:
            continue
        if not all and (not itf.flags & _itf.FLAG_MULTICAST or is_virtual_interface_name(itf.name)):
            skipped.append(itf.name)
            continue
        probeable.append(itf.name)
    return probeable, skipped
