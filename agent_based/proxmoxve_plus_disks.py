#!/usr/bin/env python3

import json
from collections.abc import Mapping
from typing import Any, TypedDict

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

Section = Mapping[str, Mapping[str, Any]]

HEALTHY = {"PASSED", "OK"}
NOT_AVAILABLE = {"UNKNOWN", "SMART DISABLED", ""}


def parse_proxmoxve_plus_disks(string_table: StringTable) -> Section:
    if not string_table:
        return {}
    return {str(d["serial"]): d for d in json.loads(string_table[0][0])}


agent_section_proxmoxve_plus_disks = AgentSection(
    name="proxmoxve_plus_disks",
    parse_function=parse_proxmoxve_plus_disks,
)


class Params(TypedDict):
    failed: int
    not_available: int


def discover_proxmoxve_plus_disk(section: Section) -> DiscoveryResult:
    for item in section:
        yield Service(item=item)


def check_proxmoxve_plus_disk(item: str, params: Params, section: Section) -> CheckResult:
    if (disk := section.get(item)) is None:
        return
    health = str(disk.get("health") or "UNKNOWN").strip()
    if health.upper() in HEALTHY:
        state = State.OK
    elif health.upper() in NOT_AVAILABLE:
        state = State(params["not_available"])
    else:
        state = State(params["failed"])
    yield Result(state=state, summary=f"SMART health: {health}")

    details = [f"Type: {disk.get('type', 'unknown')}"]
    if isinstance(disk.get("size"), int):
        details.append(f"Size: {render.disksize(disk['size'])}")
    yield Result(state=State.OK, summary=", ".join(details))

    if disk.get("model"):
        yield Result(state=State.OK, notice=f"Model: {disk['model']}")
    if disk.get("devpath"):
        yield Result(state=State.OK, notice=f"Device: {disk['devpath']}")
    wearout = disk.get("wearout")
    if isinstance(wearout, (int, float)):
        yield Result(state=State.OK, summary=f"Wearout (life left): {render.percent(wearout)}")


check_plugin_proxmoxve_plus_disk = CheckPlugin(
    name="proxmoxve_plus_disk",
    sections=["proxmoxve_plus_disks"],
    service_name="PVE Disk %s",
    discovery_function=discover_proxmoxve_plus_disk,
    check_function=check_proxmoxve_plus_disk,
    check_ruleset_name="proxmoxve_plus_disk_smart",
    check_default_parameters=Params(failed=State.CRIT.value, not_available=State.UNKNOWN.value),
)
