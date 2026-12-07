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
  skipped        localhost or a private, loopback or link-local IP literal

Exit code is 1 only when at least one link is dead. The summary reports how many
links could NOT be verified, so "none dead" is never overstated.

Safety: only http and https links, no localhost or private IP literals (redirects are re-checked; --strict-dns also checks DNS answers),
a 200 KB body cap, a timeout, and a per-host pause. No cookies or credentials.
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
BARE_RE = re.compile(r"(?<![\"(])\bhttps?://[^\s<>\")\]]+")


class PublicOnlyRedirect(urllib.request.HTTPRedirectHandler):
    resolve = False

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        host = urllib.parse.urlsplit(newurl).hostname or ""
        if urllib.parse.urlsplit(newurl).scheme not in ("http", "https") or not rc.is_public_host(host, self.resolve):
            raise urllib.error.URLError("redirect to a non-public host refused")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def extract_links(text: str) -> list[str]:
    found = [html.unescape(u) for u in HREF_RE.findall(text)] + MD_RE.findall(text) + BARE_RE.findall(text)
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


def check(url: str, opener, timeout: int, resolve: bool = False) -> dict:
    parts = urllib.parse.urlsplit(url)
    if not rc.is_public_host(parts.hostname or "", resolve):
        return {"url": url, "verdict": "skipped", "code": None, "title": ""}
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) dd-security-roundup-linkcheck"})
    try:
        with opener.open(req, timeout=timeout) as resp:
            code, body = resp.status, resp.read(BODY_CAP)
    except urllib.error.HTTPError as exc:
        code, body = exc.code, exc.read(BODY_CAP)
    except (urllib.error.URLError, TimeoutError, OSError):
        return {"url": url, "verdict": "error", "code": None, "title": ""}
    verdict, title = classify(code, len(body), body.decode("utf-8", "ignore"))
    return {"url": url, "verdict": verdict, "code": code, "title": title}


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--in", dest="infile", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--pause", type=float, default=1.5, help="seconds between requests to the same host")
    p.add_argument("--timeout", type=int, default=30)
    p.add_argument("--strict-dns", action="store_true", help="also reject names that resolve to private or reserved addresses (breaks behind a proxy that resolves every name to one reserved address)")
    args = p.parse_args(argv)
    urls = extract_links(Path(args.infile).read_text(encoding="utf-8", errors="ignore"))
    PublicOnlyRedirect.resolve = args.strict_dns
    opener = urllib.request.build_opener(PublicOnlyRedirect())
    last_hit: dict[str, float] = {}
    results = []
    for u in urls:
        host = urllib.parse.urlsplit(u).hostname or ""
        wait = args.pause - (time.monotonic() - last_hit.get(host, -1e9))
        if wait > 0:
            rc.polite_sleep(wait)
        results.append(check(u, opener, args.timeout, args.strict_dns))
        last_hit[host] = time.monotonic()
    Path(args.out).write_text(json.dumps(results, indent=1))
    counts: dict[str, int] = {}
    for r in results:
        counts[r["verdict"]] = counts.get(r["verdict"], 0) + 1
    unverified = counts.get("bot_challenge", 0) + counts.get("error", 0) + counts.get("skipped", 0)
    print(f"{len(results)} links: {counts}. Unverified (kept): {unverified}.")
    for r in results:
        if r["verdict"] in ("dead", "error"):
            print(f"  {r['verdict']} {r['code']} {r['url']}")
    return 1 if counts.get("dead") else 0


if __name__ == "__main__":
    sys.exit(main())
