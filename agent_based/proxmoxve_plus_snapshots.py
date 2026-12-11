#!/usr/bin/env python3

import json
from typing import Any

from cmk.agent_based.v2 import (
    AgentSection,
    CheckPlugin,
    CheckResult,
    DiscoveryResult,
    render,
    Result,
    Service,
    State,
    StringTable,
)

Section = dict[str, Any]


def parse_proxmoxve_plus_snapshots(string_table: StringTable) -> Section | None:
    if not string_table:
        return None
    return json.loads(string_table[0][0])


agent_section_proxmoxve_plus_snapshots = AgentSection(
    name="proxmoxve_plus_snapshots",
    parse_function=parse_proxmoxve_plus_snapshots,
)


def discover_proxmoxve_plus_snapshots(section: Section) -> DiscoveryResult:
    yield Service()


def check_proxmoxve_plus_snapshots(section: Section) -> CheckResult:
    with_snaps = [g for g in section.get("guests", []) if g.get("count", 0) > 0]
    for kind, label in (("qemu", "VMs"), ("lxc", "LXC")):
        guests = [g for g in with_snaps if g.get("type") == kind]
        yield Result(
            state=State.OK,
            summary=f"{label} with snapshots: {len(guests)} (total {sum(g['count'] for g in guests)})",
        )
    for g in sorted(with_snaps, key=lambda g: int(g["vmid"])):
        latest = render.datetime(g["latest"]) if g.get("latest") else "n/a"
        yield Result(
            state=State.OK,
            notice=f"{g['type'].upper()} {g['vmid']} ({g.get('name')}): {g['count']} snapshot(s), latest {latest}",
        )


check_plugin_proxmoxve_plus_snapshots = CheckPlugin(
    name="proxmoxve_plus_snapshots",
    service_name="PVE Snapshots",
    discovery_function=discover_proxmoxve_plus_snapshots,
    check_function=check_proxmoxve_plus_snapshots,
)
