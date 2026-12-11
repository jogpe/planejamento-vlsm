#!/usr/bin/env python3
"""VLSM planner for the 172.16.0.0/16 scenario.

Sizes each branch to the smallest power-of-two block that fits its
host requirement (minus network + broadcast), allocates largest-first
so blocks stay aligned, and prints the full table. Stdlib only.

Scenario (1576 hosts inside the /16)
    São Paulo   1000 hosts
    Rio          400 hosts
    Curitiba     120 hosts
    Salvador      50 hosts
    3 WAN links    2 hosts each
"""
import ipaddress

BASE = ipaddress.IPv4Network("172.16.0.0/16")
NEEDS = [
    ("São Paulo", 1000), 
    ("Rio", 400),
    ("Curitiba", 120),
    ("Salvador", 50),
    ("Link São Paulo-Rio", 2),
    ("Link São Paulo-Curitiba", 2),
    ("Link São Paulo-Salvador", 2),
]


def prefix_for(hosts: int) -> int:
    """Smallest prefix whose usable hosts (2^n - 2) cover `hosts`."""
    bits = 0
    while (2**bits - 2) < hosts:
        bits += 1
    return 32 - bits


def allocate(base: ipaddress.IPv4Network, needs):
    ordered = sorted(needs, key=lambda item: item[1], reverse=True)
    cursor = int(base.network_address)
    rows = []
    for name, hosts in ordered:
        net = ipaddress.IPv4Network((cursor, prefix_for(hosts)))
        assert net.subnet_of(base), f"{net} escapes {base}"
        rows.append((name, hosts, net))
        cursor += net.num_addresses
    # no overlap check
    nets = [net for _, _, net in rows]
    for i, a in enumerate(nets):
        for b in nets[i + 1:]:
            assert not a.overlaps(b), f"overlap: {a} x {b}"
    return rows, ipaddress.IPv4Address(cursor)


def main() -> None:
    rows, next_free = allocate(BASE, NEEDS)
    print(f"Base: {BASE}  ({BASE.num_addresses - 2} usable hosts)")
    print(f"{'Setor':<22} {'Hosts':>6} {'Rede':<18} {'Usáveis':>8} {'Faixa útil':<31} {'Broadcast'}")
    for name, hosts, net in rows:
        hosts_list = list(net.hosts())
        print(f"{name:<22} {hosts:>6} {str(net):<18} {net.num_addresses - 2:>8} "
              f"{hosts_list[0]} - {str(hosts_list[-1]):<15} {net.broadcast_address}")
    print(f"Próximo endereço livre: {next_free}")


if __name__ == "__main__":
    main()
