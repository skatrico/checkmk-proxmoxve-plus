#!/usr/bin/env python3

import json
from typing import Any, TypedDict

from cmk.agent_based.v2 import (
    AgentSection,
    CheckPlugin,
    CheckResult,
    DiscoveryResult,
    Result,
    Service,
    State,
    StringTable,
)

Section = dict[str, Any]


def parse_proxmoxve_plus_guest_agent(string_table: StringTable) -> Section | None:
    if not string_table:
        return None
    return json.loads(string_table[0][0])


agent_section_proxmoxve_plus_guest_agent = AgentSection(
    name="proxmoxve_plus_guest_agent",
    parse_function=parse_proxmoxve_plus_guest_agent,
)


class Params(TypedDict):
    not_running: int
    not_configured: int


def discover_proxmoxve_plus_guest_agent(section: Section) -> DiscoveryResult:
    yield Service()


def check_proxmoxve_plus_guest_agent(params: Params, section: Section) -> CheckResult:
    if section.get("vm_status") != "running":
        yield Result(state=State.OK, summary=f"VM is {section.get('vm_status')}, guest agent not checked")
        return
    if not section.get("configured"):
        yield Result(
            state=State(params["not_configured"]),
            summary="QEMU guest agent not enabled in VM options",
        )
        return
    if section.get("running"):
        yield Result(state=State.OK, summary=f"Guest agent running, version {section.get('version') or 'unknown'}")
        return
    yield Result(state=State(params["not_running"]), summary="Guest agent enabled but not responding")
    if section.get("error"):
        yield Result(state=State.OK, notice=f"API: {section['error']}")


check_plugin_proxmoxve_plus_guest_agent = CheckPlugin(
    name="proxmoxve_plus_guest_agent",
    service_name="PVE Guest Agent",
    discovery_function=discover_proxmoxve_plus_guest_agent,
    check_function=check_proxmoxve_plus_guest_agent,
    check_ruleset_name="proxmoxve_plus_guest_agent",
    check_default_parameters=Params(not_running=State.WARN.value, not_configured=State.OK.value),
)
