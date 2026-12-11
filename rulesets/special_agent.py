#!/usr/bin/env python3

from cmk.rulesets.v1 import Help, Label, Title
from cmk.rulesets.v1.form_specs import (
    BooleanChoice,
    DefaultValue,
    DictElement,
    Dictionary,
    Integer,
    MultipleChoice,
    MultipleChoiceElement,
    Password,
    SingleChoice,
    SingleChoiceElement,
    String,
    validators,
)
from cmk.rulesets.v1.rule_specs import SpecialAgent, Topic


def _form_special_agent_proxmoxve_plus() -> Dictionary:
    return Dictionary(
        title=Title("Proxmox VE Plus"),
        help_text=Help(
            "Complement to the built-in 'Proxmox VE' special agent. Adds per-guest state services "
            "on the node host, SMART state of physical disks, a snapshot summary, QEMU guest agent "
            "state and VM/LXC configuration (piggybacked to the guest host) and extended node inventory. "
            "A read-only user with the PVEAuditor role on '/' is enough."
        ),
        elements={
            "username": DictElement(
                required=True,
                parameter_form=String(
                    title=Title("Username"),
                    help_text=Help("Including realm, e.g. monitoring@pve or root@pam"),
                    custom_validate=(validators.LengthInRange(min_value=1),),
                ),
            ),
            "password": DictElement(
                required=True,
                parameter_form=Password(title=Title("Password")),
            ),
            "port": DictElement(
                required=True,
                parameter_form=Integer(
                    title=Title("API port"),
                    prefill=DefaultValue(8006),
                    custom_validate=(validators.NumberInRange(min_value=1, max_value=65535),),
                ),
            ),
            "no_cert_check": DictElement(
                required=True,
                parameter_form=BooleanChoice(
                    title=Title("SSL certificate"),
                    label=Label("Do not verify the SSL certificate of the Proxmox API"),
                    prefill=DefaultValue(False),
                ),
            ),
            "timeout": DictElement(
                required=True,
                parameter_form=Integer(
                    title=Title("Timeout per API request"),
                    unit_symbol="s",
                    prefill=DefaultValue(30),
                    custom_validate=(validators.NumberInRange(min_value=1, max_value=300),),
                ),
            ),
            "sections": DictElement(
                required=True,
                parameter_form=MultipleChoice(
                    title=Title("Data to collect"),
                    elements=[
                        MultipleChoiceElement(name="guests", title=Title("State of VMs and LXC")),
                        MultipleChoiceElement(name="disks", title=Title("SMART state of physical disks")),
                        MultipleChoiceElement(name="snapshots", title=Title("Snapshot summary")),
                        MultipleChoiceElement(name="guest_agent", title=Title("QEMU guest agent")),
                        MultipleChoiceElement(name="inventory", title=Title("Extended node inventory")),
                        MultipleChoiceElement(
                            name="guest_config", title=Title("VM/LXC configuration (service and inventory)")
                        ),
                    ],
                    prefill=DefaultValue(
                        ["guests", "disks", "snapshots", "guest_agent", "inventory", "guest_config"]
                    ),
                ),
            ),
            "include_templates": DictElement(
                required=True,
                parameter_form=BooleanChoice(
                    title=Title("Templates"),
                    label=Label("Create state services for templates too"),
                    prefill=DefaultValue(False),
                ),
            ),
            "display": DictElement(
                required=True,
                parameter_form=SingleChoice(
                    title=Title("Service item for VMs and LXC"),
                    help_text=Help(
                        "By name: the domain part is removed and the name is upper-cased "
                        "(e.g. web.example.loc -> WEB). Two guests with the same short name "
                        "would collide, use the ID in that case."
                    ),
                    elements=[
                        SingleChoiceElement(name="ID", title=Title("By ID")),
                        SingleChoiceElement(name="NAME", title=Title("By name")),
                    ],
                    prefill=DefaultValue("ID"),
                ),
            ),
        },
    )


rule_spec_proxmoxve_plus = SpecialAgent(
    name="proxmoxve_plus",
    title=Title("Proxmox VE Plus"),
    topic=Topic.VIRTUALIZATION,
    parameter_form=_form_special_agent_proxmoxve_plus,
)
