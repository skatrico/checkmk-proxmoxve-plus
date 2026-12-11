#!/usr/bin/env python3

from collections.abc import Iterator

from pydantic import BaseModel

from cmk.server_side_calls.v1 import (
    HostConfig,
    Secret,
    SpecialAgentCommand,
    SpecialAgentConfig,
)


class Params(BaseModel):
    username: str
    password: Secret
    port: int = 8006
    no_cert_check: bool = False
    timeout: int = 30
    sections: list[str] = ["guests", "disks", "snapshots", "guest_agent", "inventory", "guest_config"]
    include_templates: bool = False
    display: str = "ID"


def commands_function(params: Params, host_config: HostConfig) -> Iterator[SpecialAgentCommand]:
    args: list[str | Secret] = [
        "--user",
        params.username,
        "--password-id",
        params.password,
        "--port",
        str(params.port),
        "--timeout",
        str(params.timeout),
        "--sections",
        ",".join(params.sections),
        "--display-mode",
        params.display,
        "--hostname",
        host_config.name,
    ]
    if params.no_cert_check:
        args.append("--no-cert-check")
    if params.include_templates:
        args.append("--templates")
    args.append(host_config.primary_ip_config.address)
    yield SpecialAgentCommand(command_arguments=args)


special_agent_proxmoxve_plus = SpecialAgentConfig(
    name="proxmoxve_plus",
    parameter_parser=Params.model_validate,
    commands_function=commands_function,
)
