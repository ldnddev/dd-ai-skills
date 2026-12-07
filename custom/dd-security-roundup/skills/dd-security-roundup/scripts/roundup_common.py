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
        if parts.scheme != "https" or (parts.hostname or "").lower() not in self.allowed:
            raise urllib.error.URLError("redirect off the allowlist refused")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch(
    url: str,
    allowed_hosts: Iterable[str],
    timeout: int = DEFAULT_TIMEOUT,
    max_bytes: int = DEFAULT_MAX_BYTES,
) -> tuple[int, bytes]:
    """GET an https URL on an allowlisted host. Returns (status, body)."""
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
    except urllib.error.HTTPError as exc:
        body = exc.read(max_bytes + 1)
        status = exc.code
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise FetchError(f"request failed: {exc}") from exc
    if len(body) > max_bytes:
        raise FetchError(f"response larger than {max_bytes} bytes")
    return status, body


def _blocked(addr) -> bool:
    return (
        addr.is_private
        or addr.is_loopback
        or addr.is_link_local
        or addr.is_reserved
        or addr.is_multicast
        or addr.is_unspecified
    )


def is_public_host(host: str, resolve: bool = False) -> bool:
    """False for localhost and for private, loopback, link-local or reserved IPs.

    By default only the host text is checked (names like localhost, and IP
    literals). With resolve=True the DNS answers are checked too. Some networks
    send every name through a proxy that answers with a reserved address, and
    then resolve=True would reject every link, so it is opt-in.
    """
    host = (host or "").strip("[]").lower()
    if not host or host in {"localhost", "localhost.localdomain"} or host.endswith(".localhost"):
        return False
    try:
        return not _blocked(ipaddress.ip_address(host))
    except ValueError:
        pass  # a name, not an IP literal
    if not resolve:
        return True
    try:
        infos = socket.getaddrinfo(host, None)
    except socket.gaierror:
        return False
    return not any(_blocked(ipaddress.ip_address(i[4][0])) for i in infos)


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
