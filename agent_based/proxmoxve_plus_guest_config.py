#!/usr/bin/env python3

import json
from typing import Any, TypedDict

from cmk.agent_based.v2 import (
    AgentSection,
    Attributes,
    CheckPlugin,
    CheckResult,
    DiscoveryResult,
    InventoryPlugin,
    InventoryResult,
    render,
    Result,
    Service,
    State,
    StringTable,
    TableRow,
)

Section = dict[str, Any]
BASE_PATH = ["software", "applications", "proxmox_ve"]


def parse_proxmoxve_plus_guest_config(string_table: StringTable) -> Section | None:
    if not string_table:
        return None
    return json.loads(string_table[0][0])


agent_section_proxmoxve_plus_guest_config = AgentSection(
    name="proxmoxve_plus_guest_config",
    parse_function=parse_proxmoxve_plus_guest_config,
)


class Params(TypedDict):
    privileged: int
    onboot_disabled: int
    ha_local_storage: int
    link_down: int
    agent_disabled: int


DEFAULT_PARAMS = Params(
    privileged=State.OK.value,
    onboot_disabled=State.OK.value,
    ha_local_storage=State.OK.value,
    link_down=State.OK.value,
    agent_disabled=State.OK.value,
)


def _summary(section: Section) -> str:
    parts = []
    if section["type"] == "qemu":
        cores = section.get("cores") or 1
        sockets = section.get("sockets") or 1
        parts.append(f"CPU: {sockets}x{cores} ({sockets * cores} vCPU)")
    else:
        parts.append(f"CPU: {section.get('cores') or 'all host'} cores")
    parts.append(f"RAM: {render.bytes(section['memory_mb'] * 1024 * 1024)}")
    disks = section.get("disks", [])
    total = sum(d["size"] for d in disks if isinstance(d.get("size"), int))
    storages = sorted({d["storage"] for d in disks if d.get("storage")})
    parts.append(f"Disks: {len(disks)} ({render.bytes(total)} on {', '.join(storages) or 'n/a'})")
    bridges = sorted({n["bridge"] for n in section.get("networks", []) if n.get("bridge")})
    parts.append(f"NICs: {len(section.get('networks', []))} ({', '.join(bridges) or 'n/a'})")
    return ", ".join(parts)


def _check(guest_type: str, params: Params, section: Section) -> CheckResult:
    if section.get("type") != guest_type:
        return
    yield Result(state=State.OK, summary=_summary(section))

    if guest_type == "lxc" and not section.get("unprivileged"):
        yield Result(state=State(params["privileged"]), summary="Privileged container")

    if not section.get("onboot"):
        yield Result(state=State(params["onboot_disabled"]), summary="Start at boot: disabled")

    if section.get("ha_state"):
        local = [
            f"{d['device']} ({d['storage']})"
            for d in section.get("disks", [])
            if d.get("shared_storage") is False
        ]
        if local:
            yield Result(
                state=State(params["ha_local_storage"]),
                summary=f"HA managed but disks on local storage: {', '.join(local)}",
            )

    down = [n["interface"] for n in section.get("networks", []) if n.get("link_down")]
    if down:
        yield Result(state=State(params["link_down"]), summary=f"Network link down: {', '.join(down)}")

    if guest_type == "qemu" and not section.get("agent_enabled"):
        yield Result(state=State(params["agent_disabled"]), summary="QEMU guest agent: disabled")

    details = [
        f"Node: {section.get('node')}",
        f"OS type: {section.get('ostype') or 'n/a'}",
        f"Protection: {'yes' if section.get('protection') else 'no'}",
    ]
    if section.get("ha_state"):
        details.append(f"HA state: {section['ha_state']}")
    if section.get("tags"):
        details.append(f"Tags: {section['tags']}")
    if guest_type == "lxc" and section.get("features"):
        details.append(f"Features: {section['features']}")
    for d in section.get("disks", []):
        size = render.bytes(d["size"]) if isinstance(d.get("size"), int) else "n/a"
        mp = f" -> {d['mountpoint']}" if d.get("mountpoint") else ""
        details.append(f"Disk {d['device']}: {d.get('volume')} ({size}){mp}")
    for n in section.get("networks", []):
        vlan = f", VLAN {n['vlan']}" if n.get("vlan") else ""
        ip = f", IP {n['ip']}" if n.get("ip") else ""
        details.append(f"NIC {n['interface']}: {n.get('bridge') or 'n/a'}{vlan}{ip}, MAC {n.get('mac') or 'n/a'}")
    yield Result(state=State.OK, notice="\n".join(details))


def _discover(guest_type: str, section: Section) -> DiscoveryResult:
    if section.get("type") == guest_type:
        yield Service()


def discover_proxmoxve_plus_vm_config(section: Section) -> DiscoveryResult:
    yield from _discover("qemu", section)


def check_proxmoxve_plus_vm_config(params: Params, section: Section) -> CheckResult:
    yield from _check("qemu", params, section)


def discover_proxmoxve_plus_lxc_config(section: Section) -> DiscoveryResult:
    yield from _discover("lxc", section)


def check_proxmoxve_plus_lxc_config(params: Params, section: Section) -> CheckResult:
    yield from _check("lxc", params, section)


check_plugin_proxmoxve_plus_vm_config = CheckPlugin(
    name="proxmoxve_plus_vm_config",
    sections=["proxmoxve_plus_guest_config"],
    service_name="PVE VM Config",
    discovery_function=discover_proxmoxve_plus_vm_config,
    check_function=check_proxmoxve_plus_vm_config,
    check_ruleset_name="proxmoxve_plus_guest_config",
    check_default_parameters=DEFAULT_PARAMS,
)

check_plugin_proxmoxve_plus_lxc_config = CheckPlugin(
    name="proxmoxve_plus_lxc_config",
    sections=["proxmoxve_plus_guest_config"],
    service_name="PVE LXC Config",
    discovery_function=discover_proxmoxve_plus_lxc_config,
    check_function=check_proxmoxve_plus_lxc_config,
    check_ruleset_name="proxmoxve_plus_guest_config",
    check_default_parameters=DEFAULT_PARAMS,
)


def _clean(d: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in d.items() if v not in (None, "", [])}


def inventory_proxmoxve_plus_guest_config(section: Section) -> InventoryResult:
    attrs = {
        "vmid": section.get("vmid"),
        "type": "VM" if section.get("type") == "qemu" else "LXC",
        "node": section.get("node"),
        "cores": section.get("cores"),
        "sockets": section.get("sockets"),
        "vcpus": section.get("vcpus"),
        "cpu_type": section.get("cpu_type"),
        "cpulimit": section.get("cpulimit"),
        "cpuunits": section.get("cpuunits"),
        "memory": section.get("memory_mb") * 1024 * 1024 if section.get("memory_mb") else None,
        "swap": section.get("swap_mb") * 1024 * 1024 if section.get("swap_mb") is not None else None,
        "balloon": section.get("balloon_mb") * 1024 * 1024 if section.get("balloon_mb") else None,
        "ostype": section.get("ostype"),
        "arch": section.get("arch"),
        "bios": section.get("bios"),
        "machine": section.get("machine"),
        "unprivileged": section.get("unprivileged"),
        "features": section.get("features"),
        "qemu_agent": section.get("agent_enabled"),
        "onboot": section.get("onboot"),
        "startup": section.get("startup"),
        "protection": section.get("protection"),
        "ha_state": section.get("ha_state"),
        "tags": section.get("tags"),
        "hookscript": section.get("hookscript"),
        "hostname": section.get("hostname"),
        "nameserver": section.get("nameserver"),
        "searchdomain": section.get("searchdomain"),
    }
    yield Attributes(path=[*BASE_PATH, "guest_config"], inventory_attributes=_clean(attrs))

    for d in section.get("disks", []):
        yield TableRow(
            path=[*BASE_PATH, "guest_disks"],
            key_columns={"device": d["device"]},
            inventory_columns=_clean(
                {
                    "storage": d.get("storage"),
                    "volume": d.get("volume"),
                    "size": d.get("size"),
                    "mountpoint": d.get("mountpoint"),
                    "readonly": d.get("readonly"),
                    "shared_storage": d.get("shared_storage"),
                    "replicate": d.get("replicate"),
                }
            ),
        )
    for n in section.get("networks", []):
        yield TableRow(
            path=[*BASE_PATH, "guest_networks"],
            key_columns={"interface": n["interface"]},
            inventory_columns=_clean(
                {
                    "name": n.get("name"),
                    "model": n.get("model"),
                    "mac": n.get("mac"),
                    "bridge": n.get("bridge"),
                    "vlan": n.get("vlan"),
                    "ip": n.get("ip"),
                    "gateway": n.get("gateway"),
                    "ip6": n.get("ip6"),
                    "gateway6": n.get("gateway6"),
                    "firewall": n.get("firewall"),
                    "rate_mbps": n.get("rate_mbps"),
                    "link_down": n.get("link_down"),
                }
            ),
        )


inventory_plugin_proxmoxve_plus_guest_config = InventoryPlugin(
    name="proxmoxve_plus_guest_config",
    inventory_function=inventory_proxmoxve_plus_guest_config,
)
