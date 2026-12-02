"""Trusted pre-payload nftables policy. No shell, DNS or caller rule text."""

import ipaddress
import subprocess


def rules(policy):
    if (
        not isinstance(policy, dict)
        or set(policy) != {"version", "gateway_ipv4", "gateway_port"}
        or type(policy["version"]) != int
        or policy["version"] != 1
    ):
        raise ValueError("exact trusted model network policy required")
    ip = ipaddress.IPv4Address(policy["gateway_ipv4"])
    port = policy["gateway_port"]
    if (
        str(ip) != policy["gateway_ipv4"]
        or not ip.is_private
        or ip.is_loopback
        or ip.is_unspecified
        or type(port) != int
        or not 1024 <= port <= 65535
    ):
        raise ValueError("fixed private gateway IPv4/port required")
    # Output before destination NAT also blocks Docker's embedded DNS redirects.
    # inet policy drops all IPv6, UDP, loopback and other destinations/ports.
    return f"""table inet factory_job {{
 chain output {{ type filter hook output priority -300; policy drop;
  ip daddr {ip} tcp dport {port} accept
 }}
 chain input {{ type filter hook input priority 0; policy drop;
  ip saddr {ip} tcp sport {port} ct state established accept
 }}
 chain forward {{ type filter hook forward priority 0; policy drop; }}
}}
"""


def install(policy, *, runner=subprocess.run):
    script = rules(policy)
    result = runner(
        ["/usr/sbin/nft", "-f", "-"],
        input=script.encode(),
        env={"LANG": "C.UTF-8"},
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        timeout=3,
        check=False,
    )
    if result.returncode != 0:
        raise ValueError("required namespace filter installation failed")
