#!/usr/bin/env python3

import json
from typing import Any

from cmk.agent_based.v2 import (
    AgentSection,
    CheckPlugin,
    CheckResult,
    DiscoveryResult,
    Metric,
    render,
    Result,
    Service,
    State,
    StringTable,
)

Section = dict[str, Any]


def parse_proxmoxve_plus_agent(string_table: StringTable) -> Section | None:
    if not string_table:
        return None
    return json.loads(string_table[0][0])


agent_section_proxmoxve_plus_agent = AgentSection(
    name="proxmoxve_plus_agent",
    parse_function=parse_proxmoxve_plus_agent,
)


def discover_proxmoxve_plus_agent(section: Section) -> DiscoveryResult:
    yield Service()


def check_proxmoxve_plus_agent(section: Section) -> CheckResult:
    errors = section.get("errors", [])
    if errors:
        yield Result(state=State.WARN, summary=f"{len(errors)} partial error(s), see details")
        yield Result(state=State.OK, notice="\n".join(errors))
    else:
        yield Result(state=State.OK, summary="No errors")

    calls = section.get("api_calls", 0)
    hits = section.get("cache_hits", 0)
    misses = section.get("cache_misses", 0)
    yield Result(state=State.OK, summary=f"API calls: {calls}")
    yield Result(state=State.OK, summary=f"Cache: {hits} hits, {misses} refreshed")
    yield Result(state=State.OK, summary=f"Duration: {render.timespan(section.get('duration', 0))}")
    yield Metric("proxmoxve_plus_api_calls", calls)


check_plugin_proxmoxve_plus_agent = CheckPlugin(
    name="proxmoxve_plus_agent",
    service_name="PVE Plus Agent",
    discovery_function=discover_proxmoxve_plus_agent,
    check_function=check_proxmoxve_plus_agent,
)
