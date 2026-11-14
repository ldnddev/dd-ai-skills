#!/usr/bin/env python3
"""Framework dashboard for dd-log-analyzer results."""

from __future__ import annotations

import csv
import html
import json
from datetime import date, datetime
from pathlib import Path

PLUGIN_ROOT = Path(__file__).resolve().parent.parent
TEMPLATES_DIR = PLUGIN_ROOT / "templates"

PANELS = (
    ("visitors-per-day", "Unique visitors per day", "days", "chart-all"),
    ("asn", "ASN", "asn", "chart"),
    ("visitors", "Visitor IPs", "ips", "chart"),
    ("geo", "Geo location", "geo", "chart"),
    ("status", "HTTP status codes", "status", "chart"),
    ("encryption", "Encryption settings", "tls", "chart"),
    ("files", "Requested files", "files", "chart"),
    ("static", "Static requests", "static", "chart"),
    ("os", "Operating systems", "os", "chart"),
    ("browsers", "Browsers", "browsers", "chart"),
    ("clients", "Crawlers and automated clients", "clients", "chart"),
    ("time", "Time distribution", "hours", "hours"),
    ("not-found", "Not found URLs", "not_found", "chart"),
    ("vhosts", "Virtual hosts", "vhosts", "chart"),
    ("referring-sites", "Referring sites", "ref_sites", "chart"),
    ("mime", "MIME types", "mime", "chart"),
    ("referrer-urls", "Referrer URLs", "ref_urls", "chart"),
    ("utm", "UTM campaigns", "utm", "chart"),
)


def load_brand() -> dict:
    path = TEMPLATES_DIR / "brand.json"
    if path.is_file():
        return json.loads(path.read_text(encoding="utf-8"))
    return {
        "agency_name": "ldnddev, LLC",
        "agency_kicker": "Access Log",
        "agency_logo": "/assets/imgs/logo-full-black-text.svg",
        "agency_logo_dark": "/assets/imgs/logo-full-white-text.svg",
        "report_title": "Access Log Report",
        "report_subtitle": "Visitors, crawlers, status codes, and bandwidth from a web server log.",
        "downloads_note": "CSV and JSON downloads sit next to this file. Keep the folder together.",
        "footer_text": "Prepared by © ldnddev, LLC — dd-log-analyzer",
    }


def human_bytes(n: int) -> str:
    value = float(n)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if value < 1024 or unit == "TB":
            if unit == "B":
                return f"{int(value)} B"
            return f"{value:.1f} {unit}"
        value /= 1024
    return f"{n} B"


def fmt_pct(value: float) -> str:
    return f"{value:.1f}%"


def fmt_secs(value: float | None) -> str:
    if value is None:
        return "—"
    return f"{value:.3f}s"


def short_label(text: str, limit: int = 42) -> str:
    text = " ".join(text.split())
    if len(text) <= limit:
        return text
    return text[: limit - 1] + "…"


def status_tone(label: str) -> str:
    if label.startswith("2"):
        return "-good"
    if label.startswith("4"):
        return "-warn"
    if label.startswith("5"):
        return "-bad"
    return ""


def bar_chart(panel_id: str, title: str, rows: list[dict], tone_for, limit: int = 8) -> str:
    if not rows:
        return ""
    top = rows[:limit]
    peak = max(row["hits"] for row in top) or 1
    caption_id = f"{panel_id}-chart-caption"
    items = []
    for row in top:
        pct = row["hits"] / peak * 100 if peak else 0
        tone = tone_for(row["label"]) if tone_for else ""
        tone_attr = f" {tone}" if tone else ""
        items.append(
            '<li class="dd-bar-chart__row{tone}">'
            '<span class="dd-bar-chart__label">{label}</span>'
            '<span class="dd-bar-chart__track" aria-hidden="true">'
            '<span class="dd-bar-chart__fill" style="inline-size: {pct:.1f}%"></span>'
            "</span>"
            '<span class="dd-bar-chart__value">{hits}</span>'
            "</li>".format(
                tone=tone_attr,
                label=html.escape(short_label(row["label"])),
                pct=pct,
                hits=row["hits"],
            )
        )
    return (
        f'<figure class="dd-bar-chart" role="group" aria-labelledby="{caption_id}">'
        f'<figcaption class="dd-bar-chart__caption" id="{caption_id}">'
        f'{html.escape(title)} by hits</figcaption>'
        f'<ul class="dd-bar-chart__list">{"".join(items)}</ul></figure>'
    )


def table_rows(rows: list[dict]) -> str:
    if not rows:
        return (
            '<tr class="dd-data-table__row">'
            '<td class="dd-data-table__td" colspan="8">None.</td></tr>'
        )
    body = []
    for row in rows:
        detail = row.get("detail") or ""
        detail_html = (
            f'<div class="detail">{html.escape(detail)}</div>' if detail else ""
        )
        body.append(
            "<tr class=\"dd-data-table__row\">"
            f'<th scope="row" class="dd-data-table__th url-cell">{html.escape(row["label"])}{detail_html}</th>'
            f'<td class="dd-data-table__td num">{row["hits"]}</td>'
            f'<td class="dd-data-table__td num">{row["visitors"]}</td>'
            f'<td class="dd-data-table__td num">{fmt_pct(row["pct"])}</td>'
            f'<td class="dd-data-table__td num">{human_bytes(row["bandwidth"])}</td>'
            f'<td class="dd-data-table__td num">{fmt_pct(row["cumul_pct"])}</td>'
            f'<td class="dd-data-table__td num">{fmt_secs(row["max_ts"])}</td>'
            f'<td class="dd-data-table__td num">{fmt_secs(row["avg_ts"])}</td>'
            "</tr>"
        )
    return "\n".join(body)


def panel_section(panel_id: str, title: str, rows: list[dict], mode: str, note: str, total_keys: int, top: int) -> str:
    if mode == "hours":
        chart_rows = rows
        table = [row for row in rows if row["hits"]]
    else:
        chart_rows = rows[:top]
        table = rows[:top]
    tone_for = status_tone if panel_id == "status" else None
    chart_limit = len(chart_rows) if mode == "hours" else 8
    chart = bar_chart(panel_id, title, chart_rows, tone_for, chart_limit) if mode != "none" else ""
    if mode == "chart-all":
        chart = bar_chart(panel_id, title, rows[:top], tone_for, 8)
    note_html = f'<p class="muted">{html.escape(note)}</p>' if note else ""
    shown = len(table)
    more = ""
    if total_keys > shown and mode != "hours":
        more = f'<p class="muted">Showing {shown} of {total_keys}.</p>'
    visitor_filter = ""
    if panel_id == "visitors":
        visitor_filter = (
            '<div class="filter-row">'
            '<label for="ip-filter">Filter visitors</label>'
            '<input id="ip-filter" type="search" autocomplete="off">'
            "</div>"
        )
    caption_id = f"{panel_id}-caption"
    return f"""
<section class="dd-section" id="{panel_id}" tabindex="-1" aria-labelledby="{panel_id}-label">
  <div class="dd-section__content">
    <h2 class="dd-section__title l-box" id="{panel_id}-label">{html.escape(title)}</h2>
    <div class="dd-section__items dd-g">
      <div class="dd-section__item dd-u-1-1 l-box">
        {note_html}
        {visitor_filter}
        {chart}
        {more}
        <div class="dd-data-table">
          <div class="dd-data-table__scroll" data-label="{html.escape(title)}, scrollable">
            <table class="dd-data-table__table" id="{panel_id}-table">
              <caption class="visually-hidden" id="{caption_id}">{html.escape(title)}</caption>
              <thead>
                <tr>
                  <th scope="col" class="dd-data-table__th">Data</th>
                  <th scope="col" class="dd-data-table__th">Hits</th>
                  <th scope="col" class="dd-data-table__th">Visitors</th>
                  <th scope="col" class="dd-data-table__th">%</th>
                  <th scope="col" class="dd-data-table__th">Bandwidth</th>
                  <th scope="col" class="dd-data-table__th">Cumulative %</th>
                  <th scope="col" class="dd-data-table__th">Max time</th>
                  <th scope="col" class="dd-data-table__th">Avg time</th>
                </tr>
              </thead>
              <tbody>{table_rows(table)}</tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  </div>
</section>
""".strip()


def render_panels(report: dict, top: int) -> str:
    panels = report.get("panels") or {}
    notes = report.get("notes") or {}
    counts = report.get("panel_counts") or {}
    blocks = []
    for panel_id, title, key, mode in PANELS:
        rows = panels.get(key) or []
        blocks.append(
            '<div class="dd-u-1-1">'
            + panel_section(
                panel_id,
                title,
                rows,
                mode,
                notes.get(key, ""),
                int(counts.get(key) or len(rows)),
                top,
            )
            + "</div>"
        )
    return '<div class="dd-g panel-grid">' + "\n".join(blocks) + "</div>"


def contents_links() -> str:
    items = ['<li><a href="#overview">Overall</a></li>']
    items.extend(
        f'<li><a href="#{panel_id}">{html.escape(title)}</a></li>'
        for panel_id, title, _key, _mode in PANELS
    )
    items.append('<li><a href="#downloads">Downloads</a></li>')
    return "\n".join(items)


def download_links() -> str:
    files = (
        ("Download visitors.csv", "visitors.csv"),
        ("Download requested-files.csv", "requested-files.csv"),
        ("Download not-found.csv", "not-found.csv"),
        ("Download data.json", "data.json"),
    )
    parts = []
    for label, name in files:
        parts.append(
            '<div class="dd-section__item dd-u-1-1 dd-u-md-12-24 l-box">'
            f'<a class="dd-button -secondary" href="{html.escape(name)}" download>'
            f"{html.escape(label)}</a></div>"
        )
    return "\n".join(parts)


def write_csv(path: Path, rows: list[dict], extra: list[str] | None = None) -> None:
    fields = [
        "label", "hits", "visitors", "pct", "bandwidth", "cumul_pct",
        "max_ts", "avg_ts", "detail",
    ]
    if extra:
        fields.extend(extra)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def default_web_dir(host: str, on: date, project_root: Path | None = None) -> Path:
    root = project_root or Path.cwd()
    slug = re_slug(host)
    folder = f"{slug}-log-{on.isoformat()}"
    web = root / "web" / folder
    if not web.exists():
        return web
    index = 2
    while True:
        candidate = root / "web" / f"{folder}-{index}"
        if not candidate.exists():
            return candidate
        index += 1


def re_slug(host: str) -> str:
    import re
    slug = re.sub(r"[^a-z0-9.-]+", "-", host.strip().lower()).strip("-.")
    return slug or "access-log"


def log_date(report: dict) -> date:
    raw = (report.get("meta") or {}).get("time_end") or ""
    if raw:
        try:
            return datetime.fromisoformat(raw).date()
        except ValueError:
            pass
    return date.today()


def write_bundle(output_dir: Path, report: dict, top: int = 15) -> Path:
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    brand = load_brand()
    summary = report.get("summary") or {}
    meta = report.get("meta") or {}
    (output_dir / "data.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    panels = report.get("panels") or {}
    write_csv(
        output_dir / "visitors.csv",
        panels.get("ips") or [],
        ["country", "region", "city", "isp", "asn", "hosting", "client", "client_group", "ua"],
    )
    write_csv(output_dir / "requested-files.csv", panels.get("files") or [])
    write_csv(output_dir / "not-found.csv", panels.get("not_found") or [])

    span = "—"
    if meta.get("time_start") and meta.get("time_end"):
        span = f'{meta["time_start"]} → {meta["time_end"]}'
    files = meta.get("files") or []
    file_label = files[0] if len(files) == 1 else f"{len(files)} files"

    shell = {
        "REPORT_TITLE": html.escape(brand.get("report_title", "Access Log Report")),
        "REPORT_SUBTITLE": html.escape(brand.get("report_subtitle", "")),
        "AGENCY_NAME": html.escape(brand.get("agency_name", "ldnddev, LLC")),
        "AGENCY_KICKER": html.escape(brand.get("agency_kicker", "Access Log")),
        "AGENCY_LOGO": html.escape(brand.get("agency_logo", "/assets/imgs/logo-full-black-text.svg")),
        "AGENCY_LOGO_DARK": html.escape(brand.get("agency_logo_dark", "/assets/imgs/logo-full-white-text.svg")),
        "FOOTER_TEXT": html.escape(brand.get("footer_text", "")),
        "DOWNLOADS_NOTE": html.escape(brand.get("downloads_note", "")),
        "HOST": html.escape(str(meta.get("host") or "")),
        "SPAN": html.escape(span),
        "LOG_FILE": html.escape(str(file_label)),
        "LOG_SIZE": html.escape(human_bytes(int(meta.get("log_bytes") or 0))),
        "GEO_STATUS": html.escape(str(meta.get("geo_status") or "skipped")),
        "REQUESTS": html.escape(str(summary.get("requests", 0))),
        "VALID": html.escape(str(summary.get("valid", 0))),
        "FAILED": html.escape(str(summary.get("failed", 0))),
        "VISITORS": html.escape(str(summary.get("visitors", 0))),
        "FILES_N": html.escape(str(summary.get("unique_files", 0))),
        "REFERRERS": html.escape(str(summary.get("referrers", 0))),
        "NOT_FOUND": html.escape(str(summary.get("not_found", 0))),
        "STATIC": html.escape(str(summary.get("static", 0))),
        "BANDWIDTH": html.escape(human_bytes(int(summary.get("bandwidth") or 0))),
        "EXCLUDED": html.escape(str(summary.get("excluded", 0))),
        "ELAPSED": html.escape(str(meta.get("elapsed_s", ""))),
        "CONTENTS": contents_links(),
        "DOWNLOAD_LINKS": download_links(),
    }
    template = (TEMPLATES_DIR / "dashboard.html").read_text(encoding="utf-8")
    doc = template
    for key, value in shell.items():
        doc = doc.replace("{{" + key + "}}", str(value))
    doc = doc.replace("{{PANELS}}", render_panels(report, top))
    index = output_dir / "index.html"
    index.write_text(doc, encoding="utf-8")
    return index
