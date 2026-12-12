#!/usr/bin/env python3

import json
import re
from collections.abc import Mapping
from typing import Any, TypedDict

from cmk.agent_based.v2 import (
    AgentSection,
    check_levels,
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

Section = Mapping[str, Mapping[str, Any]]

HEALTHY = {"PASSED", "OK"}
NOT_AVAILABLE = {"UNKNOWN", "SMART DISABLED", ""}

ATA_COUNTERS = {
    5: ("Reallocated sectors", "harddrive_reallocated_sectors"),
    10: ("Spin retries", "harddrive_spin_retries"),
    184: ("End-to-End Errors", "harddrive_end_to_end_errors"),
    187: ("Uncorrectable errors", "harddrive_uncorrectable_errors"),
    196: ("Reallocated events", "harddrive_reallocated_events"),
    197: ("Pending sectors", "harddrive_pending_sectors"),
    199: ("CRC errors", "harddrive_crc_errors"),
}
NVME_COUNTERS = {
    "Critical Warning": ("Critical warning", "nvme_critical_warning"),
    "Media and Data Integrity Errors": ("Media and data integrity errors", "nvme_media_and_data_integrity_errors"),
}
SAS_COUNTERS = {
    "Elements in grown defect list": ("Grown defects", None),
}


def _int(value: Any) -> int | None:
    if value is None:
        return None
    text = str(value).strip()
    if text.lower().startswith("0x"):
        try:
            return int(text.split()[0], 16)
        except ValueError:
            return None
    if match := re.match(r"\d[\d,.']*", text):
        digits = re.sub(r"[,.']", "", match.group())
        return int(digits) if digits else None
    return None


def _ata(smart: Mapping[str, Any]) -> dict[int, Mapping[str, Any]]:
    result = {}
    for attr in smart.get("attributes") or []:
        if (attr_id := _int(attr.get("id"))) is not None:
            result[attr_id] = attr
    return result


def _counters(smart: Mapping[str, Any] | None) -> dict[str, tuple[str, str | None, int]]:
    if not smart:
        return {}
    counters: dict[str, tuple[str, str | None, int]] = {}
    if smart.get("type") == "ata":
        attrs = _ata(smart)
        for attr_id, (label, metric) in ATA_COUNTERS.items():
            if attr_id in attrs and (value := _int(attrs[attr_id].get("raw"))) is not None:
                if attr_id == 199 and attrs[attr_id].get("name") == "UDMA_CRC_Error_Count":
                    label, metric = "UDMA CRC errors", "harddrive_udma_crc_errors"
                counters[f"ata_{attr_id}"] = (label, metric, value)
    elif smart.get("type") == "text":
        values = smart.get("values") or {}
        for key, (label, metric) in {**NVME_COUNTERS, **SAS_COUNTERS}.items():
            if key in values and (value := _int(values[key])) is not None:
                counters[key] = (label, metric, value)
    return counters


def parse_proxmoxve_plus_disks(string_table: StringTable) -> Section:
    if not string_table:
        return {}
    return {str(d["serial"]): d for d in json.loads(string_table[0][0])}


agent_section_proxmoxve_plus_disks = AgentSection(
    name="proxmoxve_plus_disks",
    parse_function=parse_proxmoxve_plus_disks,
)


class Params(TypedDict, total=False):
    failed: int
    not_available: int
    counter_increase: int
    discovered: dict[str, int]


DEFAULT_PARAMS = Params(
    failed=State.CRIT.value,
    not_available=State.UNKNOWN.value,
    counter_increase=State.CRIT.value,
)


def discover_proxmoxve_plus_disk(section: Section) -> DiscoveryResult:
    for item, disk in section.items():
        counters = _counters(disk.get("smart"))
        yield Service(item=item, parameters={"discovered": {k: v[2] for k, v in counters.items()}})


def _temperature(value: int | None) -> CheckResult:
    if value is not None and 0 < value < 150:
        yield from check_levels(
            value=value,
            label="Temperature",
            metric_name="temp",
            render_func=lambda v: f"{v:.0f} °C",
        )


def _check_ata(smart: Mapping[str, Any]) -> CheckResult:
    attrs = _ata(smart)
    if 9 in attrs and (hours := _int(attrs[9].get("raw"))) is not None:
        yield Result(state=State.OK, notice=f"Powered on: {render.timespan(hours * 3600)}")
        yield Metric("uptime", hours * 3600)
    if 12 in attrs and (cycles := _int(attrs[12].get("raw"))) is not None:
        yield Result(state=State.OK, notice=f"Power cycles: {cycles}")
        yield Metric("harddrive_power_cycles", cycles)
    if 188 in attrs and (timeouts := _int(attrs[188].get("raw"))) is not None:
        yield Result(state=State.OK, notice=f"Command Timeout Counter: {timeouts}")
        yield Metric("harddrive_cmd_timeouts", timeouts)
    temp_attr = attrs.get(194) or attrs.get(190)
    yield from _temperature(_int(temp_attr.get("raw")) if temp_attr else None)
    for attr in attrs.values():
        if (fail := attr.get("fail")) not in (None, "", "-"):
            yield Result(
                state=State.CRIT if fail == "FAILING_NOW" else State.WARN,
                summary=f"{attr.get('name')}: {fail}",
            )


def _check_text(smart: Mapping[str, Any]) -> CheckResult:
    values = smart.get("values") or {}
    if (hours := _int(values.get("Power On Hours"))) is not None:
        yield Result(state=State.OK, notice=f"Powered on: {render.timespan(hours * 3600)}")
        yield Metric("uptime", hours * 3600)
    for key, value in values.items():
        if key.startswith("Accumulated power on time") and (hours := _int(value.split()[-1])) is not None:
            yield Result(state=State.OK, notice=f"Powered on: {render.timespan(hours * 3600)}")
            yield Metric("uptime", hours * 3600)
    if (cycles := _int(values.get("Power Cycles"))) is not None:
        yield Result(state=State.OK, notice=f"Power cycles: {cycles}")
        yield Metric("harddrive_power_cycles", cycles)
    if (unsafe := _int(values.get("Unsafe Shutdowns"))) is not None:
        yield Result(state=State.OK, notice=f"Unsafe shutdowns: {unsafe}")

    spare = _int(values.get("Available Spare"))
    spare_threshold = _int(values.get("Available Spare Threshold"))
    if spare is not None:
        yield from check_levels(
            value=spare,
            levels_lower=("fixed", (spare_threshold, spare_threshold)) if spare_threshold else None,
            label="Available spare",
            metric_name="nvme_available_spare",
            render_func=render.percent,
            notice_only=True,
        )
    if (used := _int(values.get("Percentage Used"))) is not None:
        yield Result(state=State.OK, notice=f"Percentage used: {render.percent(used)}")
        yield Metric("nvme_spare_percentage_used", used)
    if (log_entries := _int(values.get("Error Information Log Entries"))) is not None:
        yield Result(state=State.OK, notice=f"Error information log entries: {log_entries}")
        yield Metric("nvme_error_information_log_entries", log_entries)
    for key, label, metric in (
        ("Data Units Read", "Data units read", "nvme_data_units_read"),
        ("Data Units Written", "Data units written", "nvme_data_units_written"),
    ):
        if (units := _int(values.get(key))) is not None:
            yield Result(state=State.OK, notice=f"{label}: {render.bytes(units * 512000)}")
            yield Metric(metric, units * 512000)

    yield from _temperature(_int(values.get("Temperature") or values.get("Current Drive Temperature")))


def check_proxmoxve_plus_disk(item: str, params: Params, section: Section) -> CheckResult:
    if (disk := section.get(item)) is None:
        return
    health = str(disk.get("health") or "UNKNOWN").strip()
    if health.upper() in HEALTHY:
        state = State.OK
    elif health.upper() in NOT_AVAILABLE:
        state = State(params.get("not_available", State.UNKNOWN.value))
    else:
        state = State(params.get("failed", State.CRIT.value))
    yield Result(state=state, summary=f"SMART health: {health}")

    details = [f"Type: {disk.get('type', 'unknown')}"]
    if isinstance(disk.get("size"), int):
        details.append(f"Size: {render.disksize(disk['size'])}")
    yield Result(state=State.OK, summary=", ".join(details))

    wearout = disk.get("wearout")
    if isinstance(wearout, (int, float)):
        yield Result(state=State.OK, summary=f"Wearout (life left): {render.percent(wearout)}")
    if disk.get("model"):
        yield Result(state=State.OK, notice=f"Model: {disk['model']}")
    if disk.get("devpath"):
        yield Result(state=State.OK, notice=f"Device: {disk['devpath']}")

    smart = disk.get("smart")
    if not smart:
        return

    discovered = params.get("discovered") or {}
    increase_state = State(params.get("counter_increase", State.CRIT.value))
    for key, (label, metric, value) in _counters(smart).items():
        before = discovered.get(key)
        if before is not None and value > before:
            yield Result(state=increase_state, summary=f"{label}: {value} (at discovery: {before})")
        else:
            yield Result(state=State.OK, notice=f"{label}: {value}")
        if metric:
            yield Metric(metric, value)

    if smart.get("type") == "ata":
        yield from _check_ata(smart)
    else:
        yield from _check_text(smart)


check_plugin_proxmoxve_plus_disk = CheckPlugin(
    name="proxmoxve_plus_disk",
    sections=["proxmoxve_plus_disks"],
    service_name="PVE Disk %s",
    discovery_function=discover_proxmoxve_plus_disk,
    check_function=check_proxmoxve_plus_disk,
    check_ruleset_name="proxmoxve_plus_disk_smart",
    check_default_parameters=DEFAULT_PARAMS,
)
