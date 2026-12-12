#!/usr/bin/env python3

from cmk.rulesets.v1 import Help, Title
from cmk.rulesets.v1.form_specs import DefaultValue, DictElement, Dictionary, ServiceState
from cmk.rulesets.v1.rule_specs import CheckParameters, HostAndItemCondition, HostCondition, Topic


def _state(title: str, help_text: str, default: int) -> DictElement:
    return DictElement(
        required=True,
        parameter_form=ServiceState(
            title=Title(title),
            help_text=Help(help_text),
            prefill=DefaultValue(default),
        ),
    )


def _form_guest_state() -> Dictionary:
    return Dictionary(
        title=Title("Proxmox VE Plus: VM/LXC state"),
        help_text=Help("Service state depending on the state reported by Proxmox for the VM or LXC."),
        elements={
            "running": _state("Running", "State when the guest is running", ServiceState.OK),
            "stopped": _state("Stopped", "State when the guest is stopped", ServiceState.WARN),
            "other": _state("Other", "State for any other value (e.g. paused, unknown)", ServiceState.CRIT),
        },
    )


rule_spec_proxmoxve_plus_guest_state = CheckParameters(
    name="proxmoxve_plus_guest_state",
    title=Title("Proxmox VE Plus: VM/LXC state"),
    topic=Topic.VIRTUALIZATION,
    parameter_form=_form_guest_state,
    condition=HostAndItemCondition(item_title=Title("VM/LXC (ID or name)")),
)


def _form_disk_smart() -> Dictionary:
    return Dictionary(
        title=Title("Proxmox VE Plus: disk SMART state"),
        help_text=Help("PASSED and OK are always considered healthy."),
        elements={
            "failed": _state("Failed", "State when SMART reports anything other than PASSED/OK", ServiceState.CRIT),
            "not_available": _state(
                "Not available",
                "State when Proxmox cannot read SMART (UNKNOWN) or SMART is disabled",
                ServiceState.UNKNOWN,
            ),
            "counter_increase": _state(
                "Error counter increased",
                "State when an error counter (reallocated/pending sectors, CRC, uncorrectable, "
                "media errors, critical warning, grown defects...) is higher than at service discovery. "
                "Run a service discovery to accept the current values.",
                ServiceState.CRIT,
            ),
        },
    )


rule_spec_proxmoxve_plus_disk_smart = CheckParameters(
    name="proxmoxve_plus_disk_smart",
    title=Title("Proxmox VE Plus: disk SMART state"),
    topic=Topic.SERVER_HARDWARE,
    parameter_form=_form_disk_smart,
    condition=HostAndItemCondition(item_title=Title("Disk serial number")),
)


def _form_guest_agent() -> Dictionary:
    return Dictionary(
        title=Title("Proxmox VE Plus: QEMU guest agent"),
        elements={
            "not_running": _state(
                "Enabled but not responding",
                "State when the guest agent is enabled in the VM options but does not answer",
                ServiceState.WARN,
            ),
            "not_configured": _state(
                "Not enabled",
                "State when the guest agent option is not enabled for the VM",
                ServiceState.OK,
            ),
        },
    )


rule_spec_proxmoxve_plus_guest_agent = CheckParameters(
    name="proxmoxve_plus_guest_agent",
    title=Title("Proxmox VE Plus: QEMU guest agent"),
    topic=Topic.VIRTUALIZATION,
    parameter_form=_form_guest_agent,
    condition=HostCondition(),
)


def _form_guest_config() -> Dictionary:
    return Dictionary(
        title=Title("Proxmox VE Plus: VM/LXC configuration"),
        help_text=Help(
            "By default every finding is only shown (OK). Set a state for the findings you want "
            "to be alerted about."
        ),
        elements={
            "privileged": _state(
                "Privileged container (LXC)",
                "State if the container runs privileged (no 'unprivileged' option)",
                ServiceState.OK,
            ),
            "onboot_disabled": _state(
                "Start at boot disabled",
                "State if the guest is not started automatically when the node boots",
                ServiceState.OK,
            ),
            "ha_local_storage": _state(
                "HA managed guest with disks on local storage",
                "State if the guest is managed by HA but has disks on a non-shared storage",
                ServiceState.OK,
            ),
            "link_down": _state(
                "Network link down",
                "State if a network interface of the guest is configured as disconnected",
                ServiceState.OK,
            ),
            "agent_disabled": _state(
                "QEMU guest agent disabled (VM)",
                "State if the QEMU guest agent option is not enabled for the VM",
                ServiceState.OK,
            ),
        },
    )


rule_spec_proxmoxve_plus_guest_config = CheckParameters(
    name="proxmoxve_plus_guest_config",
    title=Title("Proxmox VE Plus: VM/LXC configuration"),
    topic=Topic.VIRTUALIZATION,
    parameter_form=_form_guest_config,
    condition=HostCondition(),
)
