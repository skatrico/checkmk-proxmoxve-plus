#!/usr/bin/env python3

import json
from collections.abc import Mapping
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

Section = Mapping[str, Mapping[str, Any]]


def parse_proxmoxve_plus_guests(string_table: StringTable) -> Section:
    if not string_table:
        return {}
    data = json.loads(string_table[0][0])
    return {str(g["item"]): g for g in data.get("guests", [])} | {"__node__": {"node": data.get("node")}}


agent_section_proxmoxve_plus_guests = AgentSection(
    name="proxmoxve_plus_guests",
    parse_function=parse_proxmoxve_plus_guests,
)


class Params(TypedDict):
    running: int
    stopped: int
    other: int


DEFAULT_PARAMS = Params(running=State.OK.value, stopped=State.WARN.value, other=State.CRIT.value)


def _discover(guest_type: str, section: Section) -> DiscoveryResult:
    for item, guest in section.items():
        if item != "__node__" and guest.get("type") == guest_type:
            yield Service(item=item)


def _check(guest_type: str, item: str, params: Params, section: Section) -> CheckResult:
    guest = section.get(item)
    if guest is None or guest.get("type") != guest_type:
        return
    status = str(guest.get("status", "unknown"))
    if status == "running":
        state = State(params["running"])
    elif status == "stopped":
        state = State(params["stopped"])
    else:
        state = State(params["other"])

    node = section.get("__node__", {}).get("node")
    yield Result(state=state, summary=f"{guest.get('name') or item} (ID {guest['vmid']}) is {status}")
    yield Result(state=State.OK, notice=f"Node: {node}")
    if guest.get("lock"):
        yield Result(state=State.OK, summary=f"Config lock: {guest['lock']}")


def discover_proxmoxve_plus_vm(section: Section) -> DiscoveryResult:
    yield from _discover("qemu", section)


def check_proxmoxve_plus_vm(item: str, params: Params, section: Section) -> CheckResult:
    yield from _check("qemu", item, params, section)


def discover_proxmoxve_plus_lxc(section: Section) -> DiscoveryResult:
    yield from _discover("lxc", section)


def check_proxmoxve_plus_lxc(item: str, params: Params, section: Section) -> CheckResult:
    yield from _check("lxc", item, params, section)


check_plugin_proxmoxve_plus_vm = CheckPlugin(
    name="proxmoxve_plus_vm",
    sections=["proxmoxve_plus_guests"],
    service_name="PVE VM %s",
    discovery_function=discover_proxmoxve_plus_vm,
    check_function=check_proxmoxve_plus_vm,
    check_ruleset_name="proxmoxve_plus_guest_state",
    check_default_parameters=DEFAULT_PARAMS,
)

check_plugin_proxmoxve_plus_lxc = CheckPlugin(
    name="proxmoxve_plus_lxc",
    sections=["proxmoxve_plus_guests"],
    service_name="PVE LXC %s",
    discovery_function=discover_proxmoxve_plus_lxc,
    check_function=check_proxmoxve_plus_lxc,
    check_ruleset_name="proxmoxve_plus_guest_state",
    check_default_parameters=DEFAULT_PARAMS,
)
