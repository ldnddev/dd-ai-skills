#!/usr/bin/env python3
"""Check the links in a roundup file (HTML or Markdown). Read-only.

Example:
  linkcheck.py --in roundup.html --out linkcheck.json

Each link gets one verdict:
  ok             HTTP 2xx or 3xx with real content
  bot_challenge  the site answered a script with a challenge page (for example
                 HTTP 202 with an empty body, "Client Challenge", "Just a
                 moment"). The link is KEPT. It is unverified, not dead. Never
                 say you opened the page.
  dead           HTTP 404 or 410, or a title that says the page was not found.
                 Fix or drop these.
  error          other 4xx or 5xx, or a connection failure. Re-check by hand.
  skipped        localhost, a blocked IP literal, a URL with credentials, a
                 name that DNS (under the active policy) resolved to a blocked
                 address, or a WPScan URL (wpscan.com and its subdomains).
                 WPScan links are kept as citations and are not fetched.
                 The title is "skipped (WPScan terms)".

Exit code is 1 only when at least one link is dead. The summary reports how many
links could NOT be verified, so "none dead" is never overstated.

Only href and Markdown links are extracted. Bare URLs in body text (including
quoted advisory text) are ignored.

Safety: only http and https links. Localhost, .local, and private or alternate
IP literals are refused, including on redirects. URLs with userinfo are skipped
and redacted in output. wpscan.com and its subdomains are skipped without a
fetch, including on redirects, because WPScan's API terms forbid scraping and
caching (https://wpscan.com/api/). By default, names are resolved; if every answer is in
198.18.0.0/15 (this box's sinkhole), the check falls back to the literal check.
--strict-dns forces a full DNS check (it rejects every name on this box).
--no-strict-dns skips DNS; do not use that flag on Jared's machines. 200 KB
body cap, timeout, and a per-host pause. No cookies or credentials.
"""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import roundup_common as rc

BODY_CAP = 200_000
CHALLENGE_MARKERS = ("client challenge", "just a moment", "attention required", "checking your browser")
NOT_FOUND_TITLE = re.compile(r"(?i)^\s*(404\b|page not found|not found\b)|\|\s*page not found|404 not found")
HREF_RE = re.compile(r'href="([^"]+)"')
MD_RE = re.compile(r"\]\((https?://[^)\s]+)\)")


def redact_url(url: str) -> str:
    """Return the URL with any userinfo removed."""
    parts = urllib.parse.urlsplit(url)
    if not (parts.username or parts.password):
        return url
    host = parts.hostname or ""
    if parts.port:
        host = f"{host}:{parts.port}"
    return urllib.parse.urlunsplit((parts.scheme, host, parts.path, parts.query, parts.fragment))


def has_userinfo(url: str) -> bool:
    parts = urllib.parse.urlsplit(url)
    return bool(parts.username or parts.password)


def is_wpscan_host(host: str) -> bool:
    """True for wpscan.com and any of its subdomains."""
    name = (host or "").strip().strip("[]").lower().rstrip(".")
    return name == "wpscan.com" or name.endswith(".wpscan.com")


class PublicOnlyRedirect(urllib.request.HTTPRedirectHandler):
    dns = rc.DNS_DEFAULT

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        parts = urllib.parse.urlsplit(newurl)
        if parts.username or parts.password:
            raise urllib.error.URLError("redirect with credentials refused")
        host = parts.hostname or ""
        if is_wpscan_host(host):
            raise urllib.error.URLError("redirect to WPScan refused")
        if parts.scheme not in ("http", "https") or not rc.is_public_host(host, self.dns):
            raise urllib.error.URLError("redirect to a non-public host refused")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def extract_links(text: str) -> list[str]:
    """Return only href and Markdown links. Bare URLs in body text are ignored."""
    found = [html.unescape(u) for u in HREF_RE.findall(text)] + MD_RE.findall(text)
    return sorted({u.rstrip(".,;") for u in found if u.lower().startswith(("http://", "https://"))})


def classify(code: int, size: int, body: str) -> tuple[str, str]:
    title_match = re.search(r"<title>(.*?)</title>", body, re.S | re.I)
    title = html.unescape(title_match.group(1)).strip()[:80] if title_match else ""
    low = body.lower()
    if (code == 202 and size == 0) or (any(m in low for m in CHALLENGE_MARKERS) and len(body) < 20_000):
        return "bot_challenge", title
    if code in (404, 410) or NOT_FOUND_TITLE.search(title):
        return "dead", title
    if 200 <= code < 400:
        return "ok", title
    if code in (403, 429, 503) and any(m in low for m in CHALLENGE_MARKERS):
        return "bot_challenge", title
    return "error", title


def result(url: str, verdict: str, code=None, title: str = "") -> dict:
    return {"url": redact_url(url), "verdict": verdict, "code": code, "title": title}


def check(url: str, opener, timeout: int, dns: str = rc.DNS_DEFAULT) -> dict:
    if has_userinfo(url):
        return result(url, "skipped", title="credentials in URL redacted")
    parts = urllib.parse.urlsplit(url)
    if is_wpscan_host(parts.hostname or ""):
        return result(url, "skipped", title="skipped (WPScan terms)")
    if not rc.is_public_host(parts.hostname or "", dns):
        return result(url, "skipped")
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) dd-security-roundup-linkcheck"})
    try:
        with opener.open(req, timeout=timeout) as resp:
            code, body = resp.status, resp.read(BODY_CAP)
    except urllib.error.HTTPError as exc:
        code, body = exc.code, exc.read(BODY_CAP)
    except urllib.error.URLError as exc:
        if "wpscan" in str(exc).lower():
            return result(url, "skipped", title="skipped (WPScan terms)")
        return result(url, "error")
    except (TimeoutError, OSError):
        return result(url, "error")
    verdict, title = classify(code, len(body), body.decode("utf-8", "ignore"))
    return result(url, verdict, code, title)


def dns_mode(strict: bool, off: bool) -> str:
    if strict:
        return rc.DNS_STRICT
    if off:
        return rc.DNS_OFF
    return rc.DNS_DEFAULT


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--in", dest="infile", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--pause", type=float, default=1.5, help="seconds between requests to the same host")
    p.add_argument("--timeout", type=int, default=30)
    dns = p.add_mutually_exclusive_group()
    dns.add_argument(
        "--strict-dns",
        action="store_true",
        help="resolve every name and reject blocked answers, including this box's 198.18.0.0/15 sinkhole",
    )
    dns.add_argument(
        "--no-strict-dns",
        action="store_true",
        help="do not resolve names; only the hardened IP-literal check. Do not use this on Jared's machines",
    )
    args = p.parse_args(argv)
    mode = dns_mode(args.strict_dns, args.no_strict_dns)
    urls = extract_links(Path(args.infile).read_text(encoding="utf-8", errors="ignore"))
    PublicOnlyRedirect.dns = mode
    opener = urllib.request.build_opener(PublicOnlyRedirect())
    last_hit: dict[str, float] = {}
    results = []
    for u in urls:
        host = urllib.parse.urlsplit(u).hostname or ""
        wait = args.pause - (time.monotonic() - last_hit.get(host, -1e9))
        if wait > 0:
            rc.polite_sleep(wait)
        results.append(check(u, opener, args.timeout, mode))
        last_hit[host] = time.monotonic()
    Path(args.out).write_text(json.dumps(results, indent=1))
    counts: dict[str, int] = {}
    for r in results:
        counts[r["verdict"]] = counts.get(r["verdict"], 0) + 1
    unverified = counts.get("bot_challenge", 0) + counts.get("error", 0) + counts.get("skipped", 0)
    wpscan_skipped = sum(1 for r in results if r["verdict"] == "skipped" and "wpscan" in (r.get("title") or "").lower())
    print(f"{len(results)} links: {counts}. Unverified (kept): {unverified}.")
    if wpscan_skipped:
        print(f"{wpscan_skipped} WPScan links not fetched (WPScan terms).")
    for r in results:
        if r["verdict"] in ("dead", "error"):
            print(f"  {r['verdict']} {r['code']} {r['url']}")
    return 1 if counts.get("dead") else 0


if __name__ == "__main__":
    sys.exit(main())
