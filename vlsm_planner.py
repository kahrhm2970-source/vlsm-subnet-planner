#!/usr/bin/env python3
"""Educational VLSM subnet planner for IPv4 networks.

Given a base network and named host requirements, allocate the smallest
sufficient subnet for each requirement, largest first, and report the
network, usable range, broadcast address, gateway suggestion and waste.
No network traffic is generated; this is an offline planning aid.
"""
from __future__ import annotations

import argparse
import csv
import ipaddress
import json
import math
import sys
from dataclasses import asdict, dataclass
from pathlib import Path


@dataclass(frozen=True)
class Allocation:
    name: str
    hosts_needed: int
    network: str
    prefix_length: int
    netmask: str
    first_usable: str
    last_usable: str
    broadcast: str
    gateway_suggestion: str
    usable_hosts: int
    spare_hosts: int


def smallest_prefix(hosts_needed: int) -> int:
    """Return the longest IPv4 prefix that still fits hosts_needed usable hosts.

    Classic subnetting reserves network + broadcast, so a subnet needs
    hosts_needed + 2 addresses. /31 and /32 are not used for LAN segments.
    """
    if hosts_needed < 1:
        raise ValueError("hosts_needed must be at least 1")
    addresses = 1 << math.ceil(math.log2(hosts_needed + 2))
    addresses = max(addresses, 4)  # smallest LAN here is /30 (2 usable)
    return 32 - int(math.log2(addresses))


def plan_vlsm(base: str, requirements: list[tuple[str, int]]) -> list[Allocation]:
    network = ipaddress.IPv4Network(base, strict=True)
    if not requirements:
        raise ValueError("at least one requirement is needed")
    names = [name.strip() for name, _ in requirements]
    if any(not name for name in names):
        raise ValueError("requirement names must not be empty")
    if len(set(names)) != len(names):
        raise ValueError("requirement names must be unique")

    # Largest first keeps blocks aligned and minimises fragmentation.
    ordered = sorted(requirements, key=lambda item: item[1], reverse=True)
    cursor = int(network.network_address)
    end = int(network.broadcast_address)
    allocations: list[Allocation] = []

    for name, hosts in ordered:
        prefix = smallest_prefix(hosts)
        block_size = 1 << (32 - prefix)
        # Align cursor up to the block boundary.
        aligned = ((cursor + block_size - 1) // block_size) * block_size
        if aligned + block_size - 1 > end:
            raise ValueError(
                f"base network {network} is too small for requirement {name!r} "
                f"({hosts} hosts, needs /{prefix})"
            )
        subnet = ipaddress.IPv4Network((aligned, prefix))
        usable = subnet.num_addresses - 2
        allocations.append(
            Allocation(
                name=name.strip(),
                hosts_needed=hosts,
                network=str(subnet),
                prefix_length=prefix,
                netmask=str(subnet.netmask),
                first_usable=str(subnet.network_address + 1),
                last_usable=str(subnet.broadcast_address - 1),
                broadcast=str(subnet.broadcast_address),
                gateway_suggestion=str(subnet.network_address + 1),
                usable_hosts=usable,
                spare_hosts=usable - hosts,
            )
        )
        cursor = aligned + block_size
    return allocations


def load_requirements(path: Path) -> list[tuple[str, int]]:
    with path.open(newline="", encoding="utf-8-sig") as handle:
        rows = list(csv.DictReader(handle))
    if not rows or "name" not in rows[0] or "hosts" not in rows[0]:
        raise ValueError("CSV must have name,hosts columns")
    return [(row["name"], int(row["hosts"])) for row in rows]


def render_table(allocations: list[Allocation]) -> str:
    lines = [
        f"{'Segment':<18} {'Network':<18} {'Usable range':<34} {'Gateway':<16} {'Spare'}",
        "-" * 96,
    ]
    for item in allocations:
        usable_range = f"{item.first_usable} - {item.last_usable}"
        lines.append(
            f"{item.name:<18} {item.network:<18} {usable_range:<34} "
            f"{item.gateway_suggestion:<16} {item.spare_hosts}"
        )
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Plan IPv4 VLSM subnets offline.")
    parser.add_argument("base", help="Base network, e.g. 192.168.10.0/24")
    parser.add_argument("csv", type=Path, help="CSV with name,hosts columns")
    parser.add_argument("--json", action="store_true", help="Output JSON instead of a table")
    args = parser.parse_args(argv)
    try:
        allocations = plan_vlsm(args.base, load_requirements(args.csv))
    except (OSError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps([asdict(item) for item in allocations], ensure_ascii=False, indent=2))
    else:
        print(render_table(allocations))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
