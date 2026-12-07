"""Shared helpers for the dd-security-roundup scripts.

Read-only. HTTPS GET only. No credentials, no cookies, no environment
variables are read. Every request has a timeout and a size cap.
"""

from __future__ import annotations

import ipaddress
import socket
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime, time as dtime, timezone
from typing import Iterable
from zoneinfo import ZoneInfo

USER_AGENT = "dd-security-roundup/1.0 (read-only research script)"
DEFAULT_TIMEOUT = 30
DEFAULT_MAX_BYTES = 10 * 1024 * 1024


class FetchError(Exception):
    """A request failed or was refused. The message never contains secrets."""


class _AllowlistRedirect(urllib.request.HTTPRedirectHandler):
    """Follow a redirect only when it stays on https and on an allowed host."""

    def __init__(self, allowed: set):
        self.allowed = allowed

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        parts = urllib.parse.urlsplit(newurl)
        if parts.username or parts.password:
            raise urllib.error.URLError("redirect with credentials refused")
        if parts.scheme != "https" or (parts.hostname or "").lower() not in self.allowed:
            raise urllib.error.URLError("redirect off the allowlist refused")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch(
    url: str,
    allowed_hosts: Iterable[str],
    timeout: int = DEFAULT_TIMEOUT,
    max_bytes: int = DEFAULT_MAX_BYTES,
) -> tuple[int, bytes, object]:
    """GET an https URL on an allowlisted host.

    Returns (status, body, headers). headers supports .get("Retry-After").
    """
    parts = urllib.parse.urlsplit(url)
    if parts.scheme != "https":
        raise FetchError("only https URLs are allowed")
    if parts.username or parts.password:
        raise FetchError("URLs with credentials are not allowed")
    allowed = {h.lower() for h in allowed_hosts}
    if (parts.hostname or "").lower() not in allowed:
        raise FetchError(f"host not on the allowlist: {parts.hostname}")
    opener = urllib.request.build_opener(_AllowlistRedirect(allowed))
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with opener.open(req, timeout=timeout) as resp:
            body = resp.read(max_bytes + 1)
            status = resp.status
            headers = resp.headers
    except urllib.error.HTTPError as exc:
        body = exc.read(max_bytes + 1)
        status = exc.code
        headers = exc.headers
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise FetchError(f"request failed: {exc}") from exc
    if len(body) > max_bytes:
        raise FetchError(f"response larger than {max_bytes} bytes")
    return status, body, headers or {}


CGNAT = ipaddress.ip_network("100.64.0.0/10")
SINKHOLE = ipaddress.ip_network("198.18.0.0/15")
DNS_DEFAULT = "default"
DNS_STRICT = "strict"
DNS_OFF = "off"


def _blocked(addr) -> bool:
    """True for loopback, private, link-local, reserved, multicast, unspecified, CGNAT.

    IPv4-mapped IPv6 is judged by the mapped IPv4 address, so Python 3.9-3.12
    stay safe (3.13 already follows .ipv4_mapped for is_loopback and friends).
    """
    if addr.version == 6 and addr.ipv4_mapped is not None:
        return _blocked(addr.ipv4_mapped)
    if addr.version == 4 and addr in CGNAT:
        return True
    return (
        addr.is_private
        or addr.is_loopback
        or addr.is_link_local
        or addr.is_reserved
        or addr.is_multicast
        or addr.is_unspecified
    )


def _in_sinkhole(addr) -> bool:
    if addr.version == 6 and addr.ipv4_mapped is not None:
        addr = addr.ipv4_mapped
    return addr.version == 4 and addr in SINKHOLE


def parse_ip_literal(host: str):
    """Parse a host as an IP the way the OS might, without DNS.

    Handles dotted IPv4 and IPv6, trailing dots, and the alternate IPv4
    forms that inet_aton accepts (decimal, hex, octal, short). Returns
    an ipaddress object, or None if this is a name rather than an IP.
    """
    text = (host or "").strip().strip("[]").lower().rstrip(".")
    if not text:
        return None
    try:
        return ipaddress.ip_address(text)
    except ValueError:
        pass
    try:
        return ipaddress.IPv4Address(socket.inet_aton(text))
    except (OSError, ValueError):
        return None


def is_public_host(host: str, dns: str = DNS_DEFAULT) -> bool:
    """False for localhost and for private, loopback, link-local or reserved IPs.

    dns:
      default  resolve the name; if every answer is in 198.18.0.0/15 (this
               box's sinkhole), ignore DNS and use the hardened literal check.
               Otherwise reject the name when any answer is blocked.
      strict   resolve and reject any blocked answer, including the sinkhole.
      off      do not resolve; only the hardened literal check. This is the
               --no-strict-dns escape. Do not use it on Jared's machines.
    """
    raw = (host or "").strip().strip("[]").lower()
    name = raw.rstrip(".")
    if not name:
        return False
    if name in {"localhost", "localhost.localdomain"} or name.endswith(".localhost") or name.endswith(".local"):
        return False
    addr = parse_ip_literal(raw)
    if addr is not None:
        return not _blocked(addr)
    if dns == DNS_OFF:
        return True
    try:
        infos = socket.getaddrinfo(name, None)
    except socket.gaierror:
        return False
    answers = [ipaddress.ip_address(i[4][0]) for i in infos]
    if not answers:
        return False
    if dns != DNS_STRICT and all(_in_sinkhole(a) for a in answers):
        return True
    return not any(_blocked(a) for a in answers)


def window_bounds(start: str, end: str, tz_name: str, hour: int) -> tuple[datetime, datetime]:
    """Turn two YYYY-MM-DD dates into aware datetimes at `hour` local time.

    The window runs from `start` at `hour` to `end` at `hour`, in `tz_name`.
    Daylight saving is handled by zoneinfo.
    """
    tz = ZoneInfo(tz_name)
    s = datetime.combine(date.fromisoformat(start), dtime(hour), tzinfo=tz)
    e = datetime.combine(date.fromisoformat(end), dtime(hour), tzinfo=tz)
    if e <= s:
        raise ValueError("end must be after start")
    return s, e


def to_nvd_utc(dt: datetime) -> str:
    """Format an aware datetime the way the NVD 2.0 API expects (UTC, millis, Z)."""
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")


def polite_sleep(seconds: float) -> None:
    time.sleep(max(0.0, seconds))
