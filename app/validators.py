"""URL safety checks for the shortener.

Prevents shortening links that point at the server's own network (localhost,
private/loopback/link-local IPs, cloud metadata endpoints). This blocks a class
of SSRF abuse where a short link is used to reach internal services.
"""

import ipaddress
from urllib.parse import urlparse

_BLOCKED_HOSTNAMES = {"localhost"}
_BLOCKED_SUFFIXES = (".local", ".internal", ".localhost")


def is_safe_public_url(url: str) -> bool:
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https"):
        return False

    host = parsed.hostname
    if not host:
        return False

    host = host.lower()
    if host in _BLOCKED_HOSTNAMES or host.endswith(_BLOCKED_SUFFIXES):
        return False

    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        # A regular domain name (not an IP literal) — allow it.
        return True

    # IP literal: reject anything that isn't a normal public address.
    return not (
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_reserved
        or ip.is_multicast
        or ip.is_unspecified
    )
