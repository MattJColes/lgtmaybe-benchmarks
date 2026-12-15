"""Webhook addresses: which URLs are accepted, and which hosts may be called.

A URL is checked when it is saved. The addresses behind its host are checked by the sender
before every attempt, because DNS can change after the URL was saved.
"""

from __future__ import annotations

import ipaddress
import re
import socket
from dataclasses import dataclass
from urllib.parse import urlsplit

from eventbox.errors import Invalid

MAX_URL_LENGTH = 2_000
HTTPS_PORT = 443
PRINTABLE = re.compile(r"[\x21-\x7e]+")
LABEL = r"[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?"
HOST = re.compile(rf"(?=.{{1,253}}$){LABEL}(\.{LABEL})*")


class NoPublicAddress(OSError):
    """The host cannot be resolved, or resolves to an address that may not be called."""


@dataclass(frozen=True, slots=True)
class Target:
    host: str
    # The path and query, as they appear on the request line.
    path: str


def parse_target(url: str) -> Target:
    """Split a webhook URL, or raise Invalid with a reason the user can act on."""
    if not isinstance(url, str) or len(url) > MAX_URL_LENGTH or not PRINTABLE.fullmatch(url):
        raise Invalid(f"url must be at most {MAX_URL_LENGTH} printable ASCII characters")
    try:
        parts = urlsplit(url)
        host, port = parts.hostname, parts.port
    except ValueError as error:
        raise Invalid("url is malformed") from error
    if parts.scheme != "https" or port not in (None, HTTPS_PORT):
        raise Invalid("url must use https on port 443")
    if "@" in parts.netloc or parts.fragment:
        raise Invalid("url must not contain credentials or a fragment")
    if host is None or not HOST.fullmatch(host):
        raise Invalid("url must name a host")
    query = f"?{parts.query}" if parts.query else ""
    return Target(host, (parts.path or "/") + query)


def resolve_public(host: str) -> str:
    """Return an address that is safe to connect to.

    A host is refused if any of its addresses is internal. Only IPv4 is looked up, so
    receivers need an IPv4 address; this leaves out IPv6 forms that embed an internal one.
    The system resolver limits how long a lookup takes.
    """
    try:
        found = socket.getaddrinfo(host, HTTPS_PORT, socket.AF_INET, socket.SOCK_STREAM)
    except socket.gaierror as error:
        raise NoPublicAddress(host) from error
    addresses = [str(entry[4][0]) for entry in found]
    if not addresses or not all(is_public(address) for address in addresses):
        raise NoPublicAddress(host)
    return addresses[0]


def is_public(address: str) -> bool:
    parsed = ipaddress.ip_address(address)
    return parsed.is_global and not parsed.is_multicast
