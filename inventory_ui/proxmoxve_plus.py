#!/usr/bin/env python3

from cmk.inventory_ui.v1_unstable import (
    BoolField,
    DecimalNotation,
    IECNotation,
    Node,
    NumberField,
    StrictPrecision,
    Table,
    TextField,
    Title,
    Unit,
)

UNIT_BYTES = Unit(IECNotation("B"))
UNIT_COUNT = Unit(DecimalNotation(""), StrictPrecision(0))

node_proxmoxve_plus_guest_config = Node(
    name="proxmoxve_plus_guest_config",
    path=["software", "applications", "proxmox_ve", "guest_config"],
    title=Title("Guest configuration"),
    attributes={
        "vmid": NumberField(Title("VM ID"), render=UNIT_COUNT),
        "type": TextField(Title("Type")),
        "node": TextField(Title("Node")),
        "hostname": TextField(Title("Hostname")),
        "ostype": TextField(Title("OS type")),
        "arch": TextField(Title("Architecture")),
        "sockets": NumberField(Title("Sockets"), render=UNIT_COUNT),
        "cores": NumberField(Title("Cores"), render=UNIT_COUNT),
        "vcpus": NumberField(Title("vCPUs (hotplug)"), render=UNIT_COUNT),
        "cpu_type": TextField(Title("CPU type")),
        "cpulimit": NumberField(Title("CPU limit")),
        "cpuunits": NumberField(Title("CPU units"), render=UNIT_COUNT),
        "memory": NumberField(Title("Memory"), render=UNIT_BYTES),
        "balloon": NumberField(Title("Minimum memory (balloon)"), render=UNIT_BYTES),
        "swap": NumberField(Title("Swap"), render=UNIT_BYTES),
        "bios": TextField(Title("BIOS")),
        "machine": TextField(Title("Machine type")),
        "qemu_agent": BoolField(Title("QEMU guest agent enabled")),
        "unprivileged": BoolField(Title("Unprivileged container")),
        "features": TextField(Title("Features")),
        "onboot": BoolField(Title("Start at boot")),
        "startup": TextField(Title("Startup order")),
        "protection": BoolField(Title("Protection")),
        "ha_state": TextField(Title("HA state")),
        "tags": TextField(Title("Tags")),
        "hookscript": TextField(Title("Hookscript")),
        "nameserver": TextField(Title("DNS servers")),
        "searchdomain": TextField(Title("DNS search domain")),
    },
)

node_proxmoxve_plus_guest_disks = Node(
    name="proxmoxve_plus_guest_disks",
    path=["software", "applications", "proxmox_ve", "guest_disks"],
    title=Title("Guest disks"),
    table=Table(
        columns={
            "device": TextField(Title("Device")),
            "storage": TextField(Title("Storage")),
            "volume": TextField(Title("Volume")),
            "size": NumberField(Title("Size"), render=UNIT_BYTES),
            "mountpoint": TextField(Title("Mount point")),
            "readonly": BoolField(Title("Read only")),
            "shared_storage": BoolField(Title("Shared storage")),
            "replicate": BoolField(Title("Replicated")),
        },
    ),
)

node_proxmoxve_plus_guest_networks = Node(
    name="proxmoxve_plus_guest_networks",
    path=["software", "applications", "proxmox_ve", "guest_networks"],
    title=Title("Guest network interfaces"),
    table=Table(
        columns={
            "interface": TextField(Title("Interface")),
            "name": TextField(Title("Name in guest")),
            "model": TextField(Title("Model")),
            "mac": TextField(Title("MAC address")),
            "bridge": TextField(Title("Bridge")),
            "vlan": TextField(Title("VLAN")),
            "ip": TextField(Title("IPv4")),
            "gateway": TextField(Title("IPv4 gateway")),
            "ip6": TextField(Title("IPv6")),
            "gateway6": TextField(Title("IPv6 gateway")),
            "firewall": BoolField(Title("Firewall")),
            "rate_mbps": TextField(Title("Rate limit (MB/s)")),
            "link_down": BoolField(Title("Link down")),
        },
    ),
)
