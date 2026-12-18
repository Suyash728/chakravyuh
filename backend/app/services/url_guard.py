"""SSRF guard validating target audit URLs before Playwright navigation."""

from __future__ import annotations

import ipaddress
import socket
from urllib.parse import urlparse


class SSRFBlockedError(ValueError):
    """Raised when a target URL violates SSRF safety rules."""


def _is_blocked_ip(ip_str: str) -> bool:
    try:
        addr = ipaddress.ip_address(ip_str)
    except ValueError:
        return True
    return (
        addr.is_private
        or addr.is_loopback
        or addr.is_link_local
        or addr.is_multicast
        or addr.is_reserved
        or addr.is_unspecified
    )


def validate_audit_url(url: str, sandbox_base_url: str) -> str:
    """Validate target URL scheme and resolved IP against SSRF blocklist.

    Permits exact built-in sandbox URLs under ``sandbox_base_url + '/sandbox/'`` and
    public ``http://`` / ``https://`` destinations while blocking ``file://``,
    metadata IPs (``169.254.169.254``), loopback, and RFC1918 private ranges.
    """
    cleaned = (url or "").strip()
    parsed = urlparse(cleaned)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        raise SSRFBlockedError(f"Unsupported or invalid audit URL scheme: {cleaned!r}")

    sandbox_prefix = sandbox_base_url.rstrip("/") + "/sandbox/"
    if cleaned.startswith(sandbox_prefix):
        return cleaned

    hostname = parsed.hostname.lower()
    if hostname in {"localhost", "ip6-localhost"} or hostname.endswith(".local"):
        raise SSRFBlockedError(f"Blocked internal hostname: {hostname}")

    try:
        addr_info = socket.getaddrinfo(hostname, None)
    except socket.gaierror as exc:
        raise SSRFBlockedError(f"Could not resolve audit host: {hostname}") from exc

    ips = {info[4][0] for info in addr_info if info[4]}
    if not ips:
        raise SSRFBlockedError(f"No IP addresses resolved for host: {hostname}")

    for ip in ips:
        if _is_blocked_ip(ip):
            raise SSRFBlockedError(f"Blocked private or reserved IP address: {ip}")

    return cleaned
