#!/usr/bin/env python3

import json
from typing import Any

from cmk.agent_based.v2 import (
    AgentSection,
    Attributes,
    InventoryPlugin,
    InventoryResult,
    StringTable,
    TableRow,
)

Section = dict[str, Any]


def parse_proxmoxve_plus_node(string_table: StringTable) -> Section | None:
    if not string_table:
        return None
    return json.loads(string_table[0][0])


agent_section_proxmoxve_plus_node = AgentSection(
    name="proxmoxve_plus_node",
    parse_function=parse_proxmoxve_plus_node,
)


def _clean(d: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in d.items() if v not in (None, "")}


def inventory_proxmoxve_plus_node(section: Section) -> InventoryResult:
    sockets = section.get("cpu_sockets") or None
    cores = section.get("cpu_cores") or None
    threads = section.get("cpu_threads") or None
    yield Attributes(
        path=["hardware", "cpu"],
        inventory_attributes=_clean(
            {
                "model": section.get("cpu_model"),
                "arch": section.get("kernel_machine"),
                "cpus": sockets,
                "cores": cores,
                "logical_cpus": threads,
                "cores_per_cpu": cores // sockets if cores and sockets else None,
                "threads_per_cpu": threads // sockets if threads and sockets else None,
            }
        ),
    )

    if section.get("memory_total"):
        yield Attributes(
            path=["hardware", "memory"],
            inventory_attributes={"total_ram_usable": section["memory_total"]},
        )

    yield Attributes(
        path=["software", "os"],
        inventory_attributes=_clean(
            {
                "name": "Proxmox VE",
                "version": section.get("pve_version"),
                "kernel_version": section.get("kernel_release"),
                "arch": section.get("kernel_machine"),
            }
        ),
    )

    for iface in section.get("interfaces", []):
        if not iface.get("name"):
            continue
        yield TableRow(
            path=["hardware", "nwadapter"],
            key_columns={"name": iface["name"]},
            inventory_columns=_clean(
                {
                    "type": iface.get("type"),
                    "ipv4_address": iface.get("address"),
                    "ipv4_subnet": iface.get("netmask"),
                    "gateway": iface.get("gateway"),
                    "ipv6_address": iface.get("address6"),
                    "ipv6_subnet": iface.get("netmask6"),
                    "gateway6": iface.get("gateway6"),
                    "mtu": iface.get("mtu"),
                    "bridge_ports": iface.get("bridge_ports"),
                    "slaves": iface.get("slaves"),
                    "bond_mode": iface.get("bond_mode"),
                    "vlan_id": iface.get("vlan_id"),
                    "active": iface.get("active"),
                    "autostart": iface.get("autostart"),
                    "comments": iface.get("comments"),
                }
            ),
        )


inventory_plugin_proxmoxve_plus_node = InventoryPlugin(
    name="proxmoxve_plus_node",
    inventory_function=inventory_proxmoxve_plus_node,
)
