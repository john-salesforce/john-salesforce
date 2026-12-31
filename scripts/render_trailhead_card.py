#!/usr/bin/env python3
"""Render custom dual-theme (dark + light) Trailhead hero SVG cards from
nabondance/Trailhead-Stats@v3 JSON output.

Design system:
  1. Visual hierarchy   - Hero rank -> 4 primary KPIs -> Spotlight & Certs -> Footer
  2. 8-point grid       - 880px width (110x8); all paddings, gaps, radii, heights in 8px steps
  3. 4-size type scale  - 32px (Display/KPI), 18px (Heading), 13px (Body), 11px (Caption)
  4. Full-bleed hero    - Edge-to-edge atmospheric header with orbital/topo contours
  5. Layered glass      - Multi-tier translucent surfaces with specular rim lighting & shadows
  6. Ambient light      - Multi-stop luminous orbs refracting beneath and through glass surfaces
"""

from __future__ import annotations

import argparse
import html
import json
import math
import os
from datetime import datetime
from pathlib import Path
from typing import Any

# Strict 8-point grid constants
WIDTH = 880          # 110 * 8 (edge-to-edge on GitHub's 896px README column)
PAD = 32             # 4 * 8
INNER_W = 816        # 102 * 8 (WIDTH - 2 * PAD)
GAP = 16             # 2 * 8
SECTION_GAP = 24     # 3 * 8

# Strict 4-size type scale (no other font sizes anywhere in the SVG)
T_DISPLAY = 32       # Rank title & primary KPI figures
T_HEADING = 18       # Section headers & spotlight title
T_BODY = 13          # Certification names, achievement titles, subtitle
T_CAPTION = 11       # Eyebrows, KPI labels, status pills, dates, footer

FONT_STACK = (
    "-apple-system, BlinkMacSystemFont, 'SF Pro Display', 'Segoe UI', "
    "Inter, Helvetica, Arial, sans-serif"
)

THEMES: dict[str, dict[str, str]] = {
    "dark": {
        "bg_top": "#060A15",
        "bg_mid": "#0B1122",
        "bg_bot": "#080D1B",
        "hero_top": "#102042",
        "hero_mid": "#0D1630",
        "hero_bot": "#0A1020",
        "orb_cyan": "#00A1E0",
        "orb_cyan_op": "0.38",
        "orb_violet": "#7C3AED",
        "orb_violet_op": "0.34",
        "orb_teal": "#14B8A6",
        "orb_teal_op": "0.20",
        "orb_gold": "#F59E0B",
        "orb_gold_op": "0.14",
        "contour_stroke": "#93C5FD",
        "contour_op": "0.09",
        "outer_border_top": "rgba(255,255,255,0.20)",
        "outer_border_bot": "rgba(255,255,255,0.06)",
        # Layer 1 glass (KPI tiles, Spotlight, Cert section frame)
        "glass1_top": "rgba(255,255,255,0.105)",
        "glass1_mid": "rgba(255,255,255,0.055)",
        "glass1_bot": "rgba(255,255,255,0.032)",
        "glass1_stroke_top": "rgba(255,255,255,0.26)",
        "glass1_stroke_bot": "rgba(255,255,255,0.06)",
        # Layer 2 glass (nested cert tiles, hero pill)
        "glass2_top": "rgba(255,255,255,0.085)",
        "glass2_mid": "rgba(255,255,255,0.048)",
        "glass2_bot": "rgba(255,255,255,0.026)",
        "glass2_stroke_top": "rgba(255,255,255,0.18)",
        "glass2_stroke_bot": "rgba(255,255,255,0.045)",
        "divider": "rgba(255,255,255,0.09)",
        "text_primary": "#F8FAFC",
        "text_secondary": "#CBD5E1",
        "text_muted": "#94A3B8",
        "text_dim": "#64748B",
        "accent_cyan": "#38BDF8",
        "accent_violet": "#A78BFA",
        "accent_emerald": "#34D399",
        "accent_amber": "#FBBF24",
        "accent_slate": "#94A3B8",
        "pill_bg_active": "rgba(52,211,153,0.14)",
        "pill_stroke_active": "rgba(52,211,153,0.36)",
        "pill_bg_due": "rgba(251,191,36,0.13)",
        "pill_stroke_due": "rgba(251,191,36,0.34)",
        "pill_bg_retired": "rgba(148,163,184,0.12)",
        "pill_stroke_retired": "rgba(148,163,184,0.25)",
        "shadow_color": "#020617",
        "shadow_op": "0.42",
        "specular_op": "0.55",
        "rank_grad_a": "#38BDF8",
        "rank_grad_b": "#818CF8",
        "rank_grad_c": "#C084FC",
    },
    "light": {
        "bg_top": "#F4F8FE",
        "bg_mid": "#EDF3FB",
        "bg_bot": "#E8F0FA",
        "hero_top": "#DFECFD",
        "hero_mid": "#E9F2FC",
        "hero_bot": "#EEF5FD",
        "orb_cyan": "#0EA5E9",
        "orb_cyan_op": "0.26",
        "orb_violet": "#8B5CF6",
        "orb_violet_op": "0.22",
        "orb_teal": "#14B8A6",
        "orb_teal_op": "0.16",
        "orb_gold": "#F59E0B",
        "orb_gold_op": "0.13",
        "contour_stroke": "#1D4ED8",
        "contour_op": "0.075",
        "outer_border_top": "rgba(255,255,255,0.96)",
        "outer_border_bot": "rgba(15,23,42,0.11)",
        # Layer 1 glass
        "glass1_top": "rgba(255,255,255,0.82)",
        "glass1_mid": "rgba(255,255,255,0.68)",
        "glass1_bot": "rgba(255,255,255,0.56)",
        "glass1_stroke_top": "rgba(255,255,255,0.98)",
        "glass1_stroke_bot": "rgba(15,23,42,0.09)",
        # Layer 2 glass
        "glass2_top": "rgba(255,255,255,0.86)",
        "glass2_mid": "rgba(255,255,255,0.72)",
        "glass2_bot": "rgba(255,255,255,0.60)",
        "glass2_stroke_top": "rgba(255,255,255,0.98)",
        "glass2_stroke_bot": "rgba(15,23,42,0.08)",
        "divider": "rgba(15,23,42,0.09)",
        "text_primary": "#0F172A",
        "text_secondary": "#334155",
        "text_muted": "#475569",
        "text_dim": "#64748B",
        "accent_cyan": "#0284C7",
        "accent_violet": "#6D28D9",
        "accent_emerald": "#059669",
        "accent_amber": "#D97706",
        "accent_slate": "#64748B",
        "pill_bg_active": "rgba(5,150,105,0.11)",
        "pill_stroke_active": "rgba(5,150,105,0.28)",
        "pill_bg_due": "rgba(217,119,6,0.11)",
        "pill_stroke_due": "rgba(217,119,6,0.28)",
        "pill_bg_retired": "rgba(100,116,139,0.10)",
        "pill_stroke_retired": "rgba(100,116,139,0.22)",
        "shadow_color": "#0F172A",
        "shadow_op": "0.09",
        "specular_op": "0.90",
        "rank_grad_a": "#0284C7",
        "rank_grad_b": "#4F46E5",
        "rank_grad_c": "#7C3AED",
    },
}


def esc(value: Any) -> str:
    return html.escape(str(value or ""), quote=True)


def fmt_int(value: Any) -> str:
    try:
        return f"{int(value):,}"
    except (TypeError, ValueError):
        return "0"


def fmt_date(raw: str | None) -> str:
    if not raw:
        return ""
    raw = raw.strip()
    date_part = raw.split("T", 1)[0]
    parts = date_part.split("-")
    if len(parts) == 3 and all(p.isdigit() for p in parts):
        try:
            dt = datetime(int(parts[0]), int(parts[1]), int(parts[2]))
            return dt.strftime("%b %-d, %Y")
        except ValueError:
            pass
    return raw


def clean_cert_title(title: str | None) -> str:
    t = (title or "").strip()
    for prefix in ("Salesforce Certified ", "Salesforce "):
        if t.startswith(prefix) and len(t) > len(prefix):
            return t[len(prefix) :].strip()
    return t


def clean_superbadge_title(title: str | None) -> str:
    t = (title or "").strip()
    for prefix in ("Superbadge: ", "Superbadge - "):
        if t.startswith(prefix) and len(t) > len(prefix):
            return t[len(prefix) :].strip()
    return t


def truncate(text: str, max_chars: int) -> str:
    text = (text or "").strip()
    if len(text) <= max_chars:
        return text
    return text[: max_chars - 1].rstrip() + "…"


def wrap_two_lines(text: str, max_chars: int) -> list[str]:
    """Wrap a certification or badge title into at most 2 clean lines."""
    text = (text or "").strip()
    if len(text) <= max_chars:
        return [text]
    words = text.split()
    line1: list[str] = []
    idx = 0
    while idx < len(words):
        cand = " ".join(line1 + [words[idx]])
        if len(cand) <= max_chars or not line1:
            line1.append(words[idx])
            idx += 1
        else:
            break
    rest = " ".join(words[idx:])
    if not rest:
        return [truncate(" ".join(line1), max_chars)]
    return [" ".join(line1), truncate(rest, max_chars)]


def parse_json_env(name: str, default: Any) -> Any:
    raw = os.environ.get(name, "").strip()
    if not raw or raw == "null":
        return default
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return default


def parse_int_env(name: str, default: int = 0) -> int:
    raw = os.environ.get(name, "").strip()
    try:
        return int(raw)
    except ValueError:
        return default


def load_stats(input_path: str | None) -> dict[str, Any]:
    if input_path:
        with open(input_path, encoding="utf-8") as fh:
            return json.load(fh)

    stamps_latest_date = os.environ.get("TH_STAMPS_LATEST_DATE", "").strip() or None
    stamps_latest = os.environ.get("TH_STAMPS_LATEST", "").strip() or None
    stamp_items = (
        [{"title": stamps_latest, "eventDate": stamps_latest_date}]
        if stamps_latest
        else []
    )
    return {
        "username": os.environ.get("TH_USERNAME", "john-salesforce").strip() or "john-salesforce",
        "rank": os.environ.get("TH_RANK", "Trailblazer").strip() or "Trailblazer",
        "points": parse_int_env("TH_POINTS"),
        "trails": parse_int_env("TH_TRAILS"),
        "agentblazer": parse_json_env("TH_AGENTBLAZER", None),
        "badges": {
            "count": parse_int_env("TH_BADGES_COUNT"),
            "latest": os.environ.get("TH_BADGES_LATEST", "").strip() or None,
        },
        "superbadges": {
            "count": parse_int_env("TH_SUPERBADGES_COUNT"),
            "latest": os.environ.get("TH_SUPERBADGES_LATEST", "").strip() or None,
        },
        "eventBadges": {
            "count": parse_int_env("TH_EVENT_BADGES_COUNT"),
            "latest": os.environ.get("TH_EVENT_BADGES_LATEST", "").strip() or None,
        },
        "stamps": {
            "count": parse_int_env("TH_STAMPS_COUNT"),
            "latest": stamps_latest,
            "items": stamp_items,
        },
        "certifications": {
            "count": parse_int_env("TH_CERTS_COUNT"),
            "latest": os.environ.get("TH_CERTS_LATEST", "").strip() or None,
            "items": parse_json_env("TH_CERTS_ITEMS", []),
        },
        "skills": parse_json_env("TH_SKILLS", []),
    }


def cert_status_rank(status: str) -> int:
    s = (status or "").strip().lower()
    if s == "active":
        return 0
    if "maintenance" in s:
        return 1
    if "retired" in s:
        return 2
    return 3


def sort_certs(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    def key(item: dict[str, Any]) -> tuple[int, str, str]:
        date_raw = item.get("dateCompleted") or ""
        parts = date_raw.split("-")
        iso = (
            f"{int(parts[0]):04d}-{int(parts[1]):02d}-{int(parts[2]):02d}"
            if len(parts) == 3 and all(p.isdigit() for p in parts)
            else "0000-00-00"
        )
        inv_iso = "".join(chr(255 - ord(c)) for c in iso)
        return (
            cert_status_rank(item.get("status", "")),
            inv_iso,
            (item.get("title") or "").lower(),
        )

    return sorted(items, key=key)


def status_style(status: str, t: dict[str, str]) -> tuple[str, str, str, str]:
    """Return (label, dot_color, pill_bg, pill_stroke)."""
    s = (status or "").strip().lower()
    if s == "active":
        return ("ACTIVE", t["accent_emerald"], t["pill_bg_active"], t["pill_stroke_active"])
    if "maintenance" in s:
        return ("MAINT. DUE", t["accent_amber"], t["pill_bg_due"], t["pill_stroke_due"])
    if "retired" in s:
        return ("RETIRED", t["accent_slate"], t["pill_bg_retired"], t["pill_stroke_retired"])
    if "expired" in s:
        return ("EXPIRED", t["accent_slate"], t["pill_bg_retired"], t["pill_stroke_retired"])
    return ((status or "ACTIVE").upper(), t["accent_cyan"], t["pill_bg_active"], t["pill_stroke_active"])


def render_glass_panel(
    clip_id: str,
    x: int,
    y: int,
    w: int,
    h: int,
    r: int,
    layer: int = 1,
    shadow: bool = True,
    accent_grad_id: str | None = None,
) -> tuple[str, str]:
    """Return (clip_def_xml, panel_group_xml) for a layered glass panel.

    Uses smooth radial/linear fills, soft ambient underglow gradients, directional
    specular rim borders, and elevation shadows without stacked full-canvas blur
    filters (preventing Chromium/WebKit filter-tiling seam artifacts).
    """
    clip_def = f'<clipPath id="{clip_id}"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}"/></clipPath>'
    fill_grad = "url(#glass1-fill)" if layer == 1 else "url(#glass2-fill)"
    stroke_grad = "url(#glass1-stroke)" if layer == 1 else "url(#glass2-stroke)"
    shadow_rect = (
        f'<rect x="{x + 1}" y="{y + 6}" width="{w - 2}" height="{h - 2}" rx="{r}" '
        f'fill="url(#panel-shadow)" filter="url(#soft-shadow)"/>'
        if shadow
        else ""
    )
    glow_el = ""
    if accent_grad_id:
        glow_el = (
            f'<ellipse cx="{x + w // 2}" cy="{y + h + 6}" rx="{int(w * 0.58)}" ry="48" '
            f'fill="url(#{accent_grad_id})" opacity="0.24"/>'
        )
    # Subtle top-left glass reflection sheen + crisp 1px specular catchlight
    sheen_rect = (
        f'<rect x="{x}" y="{y}" width="{w}" height="{min(h // 2, 48)}" '
        f'fill="url(#glass-sheen)" opacity="0.5"/>'
    )
    sheen_line = (
        f'<line x1="{x + r}" y1="{y + 0.75}" x2="{x + w - r}" y2="{y + 0.75}" '
        f'stroke="url(#top-specular)" stroke-width="1"/>'
    )
    group = (
        f"<g>"
        f"{shadow_rect}"
        f'<g clip-path="url(#{clip_id})">'
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill_grad}"/>'
        f"{sheen_rect}"
        f"{glow_el}"
        f"</g>"
        f'<rect x="{x + 0.5}" y="{y + 0.5}" width="{w - 1}" height="{h - 1}" rx="{r}" '
        f'fill="none" stroke="{stroke_grad}" stroke-width="1"/>'
        f"{sheen_line}"
        f"</g>"
    )
    return clip_def, group


def render_ranger_emblem(cx: int, cy: int) -> str:
    """Crisp geometric hexagon Ranger emblem (64x64) inside a glowing ambient halo."""
    r = 28
    pts = []
    for i in range(6):
        ang = math.radians(60 * i - 90)
        pts.append(f"{cx + r * math.cos(ang):.1f},{cy + r * math.sin(ang):.1f}")
    hex_pts = " ".join(pts)
    r_in = 23
    pts_in = []
    for i in range(6):
        ang = math.radians(60 * i - 90)
        pts_in.append(f"{cx + r_in * math.cos(ang):.1f},{cy + r_in * math.sin(ang):.1f}")
    hex_in_pts = " ".join(pts_in)

    star_pts = []
    for i in range(10):
        ang = math.radians(36 * i - 90)
        sr = 7.5 if i % 2 == 0 else 3.2
        star_pts.append(f"{cx + sr * math.cos(ang):.1f},{cy - 5 + sr * math.sin(ang):.1f}")
    star_str = " ".join(star_pts)

    return f"""
    <g>
      <circle cx="{cx}" cy="{cy}" r="40" fill="url(#rank-halo)" opacity="0.55"/>
      <polygon points="{hex_pts}" fill="url(#rank-badge-grad)" stroke="url(#top-specular)" stroke-width="1.25"/>
      <polygon points="{hex_in_pts}" fill="none" stroke="rgba(255,255,255,0.32)" stroke-width="0.9"/>
      <polygon points="{star_str}" fill="#FFFFFF" opacity="0.97"/>
      <path d="M {cx - 14} {cy + 13} L {cx - 4} {cy + 3} L {cx + 1} {cy + 8} L {cx + 7} {cy + 1} L {cx + 14} {cy + 13} Z"
            fill="#FFFFFF" opacity="0.90"/>
      <circle cx="{cx - 10}" cy="{cy - 9}" r="1.4" fill="#FFFFFF" opacity="0.72"/>
      <circle cx="{cx + 11}" cy="{cy - 8}" r="1.4" fill="#FFFFFF" opacity="0.72"/>
    </g>"""


def render_svg(stats: dict[str, Any], theme_name: str) -> str:
    t = THEMES[theme_name]
    username = stats.get("username") or "john-salesforce"
    rank = stats.get("rank") or "Trailblazer"
    points = stats.get("points", 0)
    trails = stats.get("trails", 0)
    badges = stats.get("badges") or {}
    superbadges = stats.get("superbadges") or {}
    event_badges = stats.get("eventBadges") or {}
    stamps = stats.get("stamps") or {}
    certs = stats.get("certifications") or {}
    agentblazer = stats.get("agentblazer")

    cert_items = sort_certs(list(certs.get("items") or []))
    cert_count = certs.get("count") or len(cert_items)
    active_count = sum(1 for c in cert_items if cert_status_rank(c.get("status", "")) == 0)

    # Latest certification details
    latest_cert_title = certs.get("latest")
    latest_cert_date = ""
    if latest_cert_title:
        for c in cert_items:
            if c.get("title") == latest_cert_title:
                latest_cert_date = fmt_date(c.get("dateCompleted"))
                break
    elif cert_items:
        latest_cert_title = cert_items[0].get("title")
        latest_cert_date = fmt_date(cert_items[0].get("dateCompleted"))

    # Latest stamp date
    latest_stamp_title = stamps.get("latest")
    latest_stamp_date = ""
    stamp_items = stamps.get("items") or []
    if stamp_items and isinstance(stamp_items[0], dict):
        latest_stamp_date = fmt_date(stamp_items[0].get("eventDate"))

    # --- Strict 8-point vertical layout ---
    # 1. Full-bleed hero band: y=0..256 (32 * 8)
    #    - Header row: y=32..104 (emblem 64px centered at y=68)
    #    - Primary KPI 4-up glass strip: y=136..232 (h=96 = 12 * 8)
    #    - 24px (3 * 8) gap below KPI strip -> y=256
    hero_h = 256
    kpi_y = 136
    kpi_h = 96

    # 2. Spotlight / Latest Achievements glass band: y=256..384 (h=128 = 16 * 8)
    spot_y = hero_h          # 256
    spot_h = 128             # 16 * 8

    # 3. Certifications Showcase section: y=408 (51 * 8)
    certs_y = spot_y + spot_h + SECTION_GAP  # 408
    cert_rows = math.ceil(len(cert_items) / 2) if cert_items else 0
    cert_tile_h = 64         # 8 * 8
    cert_row_step = 72       # 64 + 8px row gap (9 * 8)
    certs_header_h = 48      # 6 * 8
    certs_pad_bot = 24       # 3 * 8
    if cert_rows > 0:
        certs_section_h = certs_header_h + cert_rows * cert_row_step - 8 + certs_pad_bot
        assert certs_section_h % 8 == 0, f"certs_section_h {certs_section_h} not on 8pt grid"
    else:
        certs_section_h = 0

    # 4. Footer telemetry bar: h=48 (6 * 8)
    footer_y = certs_y + certs_section_h + (SECTION_GAP if certs_section_h else 0)
    footer_h = 48            # 6 * 8
    total_h = footer_y + footer_h + PAD
    assert total_h % 8 == 0, f"total_h {total_h} not on 8pt grid"

    clip_defs: list[str] = []
    body_els: list[str] = []

    # --- Level 1: Full-Bleed Hero Header ---
    header_x = PAD + 88  # 120 (15 * 8)
    body_els.append(render_ranger_emblem(PAD + 32, 68))

    body_els.append(
        f'<text x="{header_x}" y="48" font-family="{FONT_STACK}" font-size="{T_CAPTION}" '
        f'font-weight="600" letter-spacing="1.4" fill="{t["accent_cyan"]}">'
        f'TRAILHEAD PROFILE  ·  @{esc(username.upper())}</text>'
    )
    body_els.append(
        f'<text x="{header_x}" y="84" font-family="{FONT_STACK}" font-size="{T_DISPLAY}" '
        f'font-weight="700" letter-spacing="-0.8" fill="{t["text_primary"]}">'
        f'{esc(rank)}</text>'
    )
    subtitle = (
        f"Salesforce Trailblazer  ·  {fmt_int(cert_count)} Certifications  ·  {active_count} Active"
        if cert_count
        else "Salesforce Trailblazer"
    )
    body_els.append(
        f'<text x="{header_x}" y="106" font-family="{FONT_STACK}" font-size="{T_BODY}" '
        f'font-weight="500" fill="{t["text_secondary"]}">{esc(subtitle)}</text>'
    )

    # Top-right floating Layer 2 glass pill (sized dynamically to 8px multiple)
    if isinstance(agentblazer, dict) and agentblazer.get("title"):
        pill_label = f"AGENTBLAZER {str(agentblazer['title']).upper()}"
        pill_color = t["accent_violet"]
    else:
        pill_label = f"{fmt_int(superbadges.get('count', 0))} SUPERBADGES"
        pill_color = t["accent_cyan"]
    est_text_w = int(len(pill_label) * 7.4)
    pill_w = max(136, int(math.ceil((est_text_w + 48) / 8) * 8))
    pill_h = 32   # 4 * 8
    pill_x = WIDTH - PAD - pill_w
    pill_y = 40   # 5 * 8
    cdef, cpanel = render_glass_panel("clip-hero-pill", pill_x, pill_y, pill_w, pill_h, 16, layer=2, shadow=False)
    clip_defs.append(cdef)
    body_els.append(cpanel)
    body_els.append(
        f'<circle cx="{pill_x + 16}" cy="{pill_y + 16}" r="4" fill="{pill_color}"/>'
        f'<text x="{pill_x + 28}" y="{pill_y + 20}" font-family="{FONT_STACK}" '
        f'font-size="{T_CAPTION}" font-weight="600" letter-spacing="0.8" fill="{t["text_primary"]}">'
        f'{esc(pill_label)}</text>'
    )

    # --- Level 2: Primary 4-up KPI Glass Strip (4 × 192px + 3 × 16px = 816px) ---
    kpis = [
        ("BADGES", fmt_int(badges.get("count", 0)), t["accent_cyan"], "kpi-glow-cyan"),
        ("POINTS", fmt_int(points), t["accent_violet"], "kpi-glow-violet"),
        ("TRAILS", fmt_int(trails), t["accent_emerald"], "kpi-glow-emerald"),
        ("CERTIFICATIONS", fmt_int(cert_count), t["accent_amber"], "kpi-glow-amber"),
    ]
    kpi_w = 192  # 24 * 8
    for idx, (label, val, accent, glow_id) in enumerate(kpis):
        kx = PAD + idx * (kpi_w + GAP)
        cid = f"clip-kpi-{idx}"
        cdef, cpanel = render_glass_panel(cid, kx, kpi_y, kpi_w, kpi_h, 16, layer=1, shadow=True, accent_grad_id=glow_id)
        clip_defs.append(cdef)
        body_els.append(cpanel)
        body_els.append(
            f'<circle cx="{kx + 20}" cy="{kpi_y + 24}" r="3.5" fill="{accent}"/>'
            f'<text x="{kx + 32}" y="{kpi_y + 28}" font-family="{FONT_STACK}" '
            f'font-size="{T_CAPTION}" font-weight="600" letter-spacing="1.0" fill="{t["text_muted"]}">'
            f'{esc(label)}</text>'
            f'<text x="{kx + 20}" y="{kpi_y + 72}" font-family="{FONT_STACK}" '
            f'font-size="{T_DISPLAY}" font-weight="700" letter-spacing="-0.8" fill="{t["text_primary"]}">'
            f'{esc(val)}</text>'
        )

    # --- Level 3A: Latest Activity Glass Panel (816 × 128) ---
    cdef, cpanel = render_glass_panel("clip-spotlight", PAD, spot_y, INNER_W, spot_h, 16, layer=1, shadow=True)
    clip_defs.append(cdef)
    body_els.append(cpanel)

    mid_x = WIDTH // 2  # 440 (55 * 8)
    body_els.append(
        f'<line x1="{mid_x}" y1="{spot_y + 24}" x2="{mid_x}" y2="{spot_y + spot_h - 24}" '
        f'stroke="{t["divider"]}" stroke-width="1"/>'
    )

    left_x = PAD + 24
    cert_meta = f"LATEST CERTIFICATION  ·  {latest_cert_date.upper()}" if latest_cert_date else "LATEST CERTIFICATION"
    body_els.append(
        f'<text x="{left_x}" y="{spot_y + 32}" font-family="{FONT_STACK}" '
        f'font-size="{T_CAPTION}" font-weight="600" letter-spacing="1.0" fill="{t["accent_cyan"]}">'
        f'{esc(cert_meta)}</text>'
    )
    spot_title = truncate(clean_cert_title(latest_cert_title) or "Salesforce Certified", 36)
    body_els.append(
        f'<text x="{left_x}" y="{spot_y + 64}" font-family="{FONT_STACK}" '
        f'font-size="{T_HEADING}" font-weight="600" letter-spacing="-0.2" fill="{t["text_primary"]}">'
        f'{esc(spot_title)}</text>'
    )
    latest_sb = clean_superbadge_title(superbadges.get("latest"))
    sb_line = (
        f"Latest superbadge: {truncate(latest_sb, 38)}"
        if latest_sb
        else f"{fmt_int(superbadges.get('count', 0))} superbadges earned"
    )
    body_els.append(
        f'<text x="{left_x}" y="{spot_y + 96}" font-family="{FONT_STACK}" '
        f'font-size="{T_BODY}" font-weight="500" fill="{t["text_secondary"]}">'
        f'{esc(sb_line)}</text>'
    )

    right_x = mid_x + 24
    body_els.append(
        f'<text x="{right_x}" y="{spot_y + 32}" font-family="{FONT_STACK}" '
        f'font-size="{T_CAPTION}" font-weight="600" letter-spacing="1.0" fill="{t["accent_violet"]}">'
        f'LATEST BADGE</text>'
        f'<text x="{right_x}" y="{spot_y + 52}" font-family="{FONT_STACK}" '
        f'font-size="{T_BODY}" font-weight="600" fill="{t["text_primary"]}">'
        f'{esc(truncate(badges.get("latest") or "—", 42))}</text>'
    )
    stamp_eyebrow = (
        f"LATEST STAMP  ·  {latest_stamp_date.upper()}"
        if latest_stamp_date
        else "LATEST STAMP"
    )
    body_els.append(
        f'<text x="{right_x}" y="{spot_y + 84}" font-family="{FONT_STACK}" '
        f'font-size="{T_CAPTION}" font-weight="600" letter-spacing="1.0" fill="{t["accent_emerald"]}">'
        f'{esc(stamp_eyebrow)}</text>'
        f'<text x="{right_x}" y="{spot_y + 104}" font-family="{FONT_STACK}" '
        f'font-size="{T_BODY}" font-weight="600" fill="{t["text_primary"]}">'
        f'{esc(truncate(latest_stamp_title or "—", 42))}</text>'
    )

    # --- Level 3B: Certifications Showcase (Layer 1 glass frame + Layer 2 nested tiles) ---
    if cert_items:
        cdef, cpanel = render_glass_panel(
            "clip-certs-frame", PAD, certs_y, INNER_W, certs_section_h, 16, layer=1, shadow=True
        )
        clip_defs.append(cdef)
        body_els.append(cpanel)

        body_els.append(
            f'<text x="{PAD + 24}" y="{certs_y + 34}" font-family="{FONT_STACK}" '
            f'font-size="{T_HEADING}" font-weight="600" letter-spacing="-0.2" fill="{t["text_primary"]}">'
            f'Certifications</text>'
        )
        legend_x = WIDTH - PAD - 24
        body_els.append(
            f'<text x="{legend_x}" y="{certs_y + 32}" text-anchor="end" font-family="{FONT_STACK}" '
            f'font-size="{T_CAPTION}" font-weight="600" letter-spacing="0.8" fill="{t["text_muted"]}">'
            f'{fmt_int(cert_count)} TOTAL  ·  {active_count} ACTIVE</text>'
        )

        # 2-column nested Layer 2 glass tiles: 2 × 376px + 16px = 768px (exact 8pt grid!)
        tile_w = 376  # 47 * 8
        grid_x0 = PAD + 24
        grid_y0 = certs_y + certs_header_h

        for i, cert in enumerate(cert_items):
            col = i % 2
            row = i // 2
            tx = grid_x0 + col * (tile_w + GAP)
            ty = grid_y0 + row * cert_row_step
            status_str = cert.get("status") or "Active"
            s_label, dot_col, pill_bg, pill_stroke = status_style(status_str, t)
            is_retired = cert_status_rank(status_str) >= 2
            tile_op = "0.72" if is_retired else "1"

            cid = f"clip-cert-{i}"
            cdef, cpanel = render_glass_panel(cid, tx, ty, tile_w, cert_tile_h, 8, layer=2, shadow=False)
            clip_defs.append(cdef)

            p_w = 80 if s_label == "MAINT. DUE" else 64
            p_h = 22
            p_x = tx + tile_w - 16 - p_w
            p_y = ty + (cert_tile_h - p_h) // 2

            lines = wrap_two_lines(clean_cert_title(cert.get("title")), 33)
            if len(lines) == 1:
                title_svg = (
                    f'<text x="{tx + 24}" y="{ty + 36}" font-family="{FONT_STACK}" '
                    f'font-size="{T_BODY}" font-weight="600" fill="{t["text_primary"]}">'
                    f'{esc(lines[0])}</text>'
                )
            else:
                title_svg = (
                    f'<text x="{tx + 24}" y="{ty + 27}" font-family="{FONT_STACK}" '
                    f'font-size="{T_BODY}" font-weight="600" fill="{t["text_primary"]}">'
                    f'{esc(lines[0])}</text>'
                    f'<text x="{tx + 24}" y="{ty + 45}" font-family="{FONT_STACK}" '
                    f'font-size="{T_BODY}" font-weight="600" fill="{t["text_primary"]}">'
                    f'{esc(lines[1])}</text>'
                )

            body_els.append(
                f'<g opacity="{tile_op}">'
                f"{cpanel}"
                f'<rect x="{tx + 10}" y="{ty + 16}" width="3" height="32" rx="1.5" fill="{dot_col}"/>'
                f"{title_svg}"
                f'<rect x="{p_x}" y="{p_y}" width="{p_w}" height="{p_h}" rx="11" '
                f'fill="{pill_bg}" stroke="{pill_stroke}" stroke-width="1"/>'
                f'<text x="{p_x + p_w / 2:.1f}" y="{p_y + 14.5:.1f}" text-anchor="middle" '
                f'font-family="{FONT_STACK}" font-size="{T_CAPTION}" font-weight="600" '
                f'letter-spacing="0.4" fill="{dot_col}">{esc(s_label)}</text>'
                f"</g>"
            )

        # Balance odd certification counts with a subtle full-profile callout glass tile
        if len(cert_items) % 2 == 1:
            tx = grid_x0 + tile_w + GAP
            ty = grid_y0 + (cert_rows - 1) * cert_row_step
            cid = "clip-cert-callout"
            cdef, cpanel = render_glass_panel(cid, tx, ty, tile_w, cert_tile_h, 8, layer=2, shadow=False)
            clip_defs.append(cdef)
            body_els.append(
                f'<g opacity="0.86">'
                f"{cpanel}"
                f'<text x="{tx + 24}" y="{ty + 28}" font-family="{FONT_STACK}" '
                f'font-size="{T_CAPTION}" font-weight="600" letter-spacing="1.0" fill="{t["accent_cyan"]}">'
                f'VERIFIED CREDENTIALS</text>'
                f'<text x="{tx + 24}" y="{ty + 46}" font-family="{FONT_STACK}" '
                f'font-size="{T_BODY}" font-weight="500" fill="{t["text_secondary"]}">'
                f'View full profile on Trailhead  ↗</text>'
                f"</g>"
            )

    # --- Level 4: Footer Telemetry Glass Strip (816 × 48) ---
    cdef, cpanel = render_glass_panel("clip-footer", PAD, footer_y, INNER_W, footer_h, 12, layer=1, shadow=False)
    clip_defs.append(cdef)
    body_els.append(cpanel)

    footer_left = (
        f"{fmt_int(superbadges.get('count', 0))} SUPERBADGES  ·  "
        f"{fmt_int(event_badges.get('count', 0))} EVENT BADGES  ·  "
        f"{fmt_int(stamps.get('count', 0))} STAMPS"
    )
    body_els.append(
        f'<text x="{PAD + 24}" y="{footer_y + 28}" font-family="{FONT_STACK}" '
        f'font-size="{T_CAPTION}" font-weight="600" letter-spacing="0.9" fill="{t["text_secondary"]}">'
        f'{esc(footer_left)}</text>'
        f'<text x="{WIDTH - PAD - 24}" y="{footer_y + 28}" text-anchor="end" font-family="{FONT_STACK}" '
        f'font-size="{T_CAPTION}" font-weight="600" letter-spacing="0.8" fill="{t["text_muted"]}">'
        f'SALESFORCE.COM/TRAILBLAZER/{esc(username.upper())}</text>'
    )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{total_h}" viewBox="0 0 {WIDTH} {total_h}" role="img" aria-label="Trailhead stats for {esc(username)} — {esc(rank)}">
  <title>Trailhead Stats — {esc(rank)} (@{esc(username)})</title>
  <defs>
    <clipPath id="outer-clip">
      <rect x="0" y="0" width="{WIDTH}" height="{total_h}" rx="24"/>
    </clipPath>

    <linearGradient id="canvas-bg" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{t['bg_top']}"/>
      <stop offset="48%" stop-color="{t['bg_mid']}"/>
      <stop offset="100%" stop-color="{t['bg_bot']}"/>
    </linearGradient>

    <linearGradient id="hero-wash" x1="0" y1="0" x2="0.8" y2="1">
      <stop offset="0%" stop-color="{t['hero_top']}" stop-opacity="0.96"/>
      <stop offset="55%" stop-color="{t['hero_mid']}" stop-opacity="0.55"/>
      <stop offset="100%" stop-color="{t['hero_bot']}" stop-opacity="0"/>
    </linearGradient>

    <radialGradient id="orb-cyan" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="{t['orb_cyan']}" stop-opacity="1"/>
      <stop offset="45%" stop-color="{t['orb_cyan']}" stop-opacity="0.38"/>
      <stop offset="100%" stop-color="{t['orb_cyan']}" stop-opacity="0"/>
    </radialGradient>

    <radialGradient id="orb-violet" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="{t['orb_violet']}" stop-opacity="1"/>
      <stop offset="45%" stop-color="{t['orb_violet']}" stop-opacity="0.36"/>
      <stop offset="100%" stop-color="{t['orb_violet']}" stop-opacity="0"/>
    </radialGradient>

    <radialGradient id="orb-teal" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="{t['orb_teal']}" stop-opacity="1"/>
      <stop offset="50%" stop-color="{t['orb_teal']}" stop-opacity="0.26"/>
      <stop offset="100%" stop-color="{t['orb_teal']}" stop-opacity="0"/>
    </radialGradient>

    <radialGradient id="kpi-glow-cyan" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="{t['accent_cyan']}" stop-opacity="1"/>
      <stop offset="100%" stop-color="{t['accent_cyan']}" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="kpi-glow-violet" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="{t['accent_violet']}" stop-opacity="1"/>
      <stop offset="100%" stop-color="{t['accent_violet']}" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="kpi-glow-emerald" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="{t['accent_emerald']}" stop-opacity="1"/>
      <stop offset="100%" stop-color="{t['accent_emerald']}" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="kpi-glow-amber" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="{t['accent_amber']}" stop-opacity="1"/>
      <stop offset="100%" stop-color="{t['accent_amber']}" stop-opacity="0"/>
    </radialGradient>

    <radialGradient id="rank-halo" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="{t['accent_cyan']}" stop-opacity="0.9"/>
      <stop offset="58%" stop-color="{t['accent_violet']}" stop-opacity="0.35"/>
      <stop offset="100%" stop-color="{t['accent_violet']}" stop-opacity="0"/>
    </radialGradient>

    <linearGradient id="rank-badge-grad" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="{t['rank_grad_a']}"/>
      <stop offset="52%" stop-color="{t['rank_grad_b']}"/>
      <stop offset="100%" stop-color="{t['rank_grad_c']}"/>
    </linearGradient>

    <linearGradient id="outer-border" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{t['outer_border_top']}"/>
      <stop offset="100%" stop-color="{t['outer_border_bot']}"/>
    </linearGradient>

    <linearGradient id="glass1-fill" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{t['glass1_top']}"/>
      <stop offset="40%" stop-color="{t['glass1_mid']}"/>
      <stop offset="100%" stop-color="{t['glass1_bot']}"/>
    </linearGradient>

    <linearGradient id="glass1-stroke" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{t['glass1_stroke_top']}"/>
      <stop offset="100%" stop-color="{t['glass1_stroke_bot']}"/>
    </linearGradient>

    <linearGradient id="glass2-fill" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{t['glass2_top']}"/>
      <stop offset="45%" stop-color="{t['glass2_mid']}"/>
      <stop offset="100%" stop-color="{t['glass2_bot']}"/>
    </linearGradient>

    <linearGradient id="glass2-stroke" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{t['glass2_stroke_top']}"/>
      <stop offset="100%" stop-color="{t['glass2_stroke_bot']}"/>
    </linearGradient>

    <linearGradient id="glass-sheen" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#FFFFFF" stop-opacity="0.09"/>
      <stop offset="100%" stop-color="#FFFFFF" stop-opacity="0"/>
    </linearGradient>

    <linearGradient id="top-specular" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#FFFFFF" stop-opacity="0"/>
      <stop offset="22%" stop-color="#FFFFFF" stop-opacity="{t['specular_op']}"/>
      <stop offset="78%" stop-color="#FFFFFF" stop-opacity="{t['specular_op']}"/>
      <stop offset="100%" stop-color="#FFFFFF" stop-opacity="0"/>
    </linearGradient>

    <linearGradient id="panel-shadow" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{t['shadow_color']}" stop-opacity="{t['shadow_op']}"/>
      <stop offset="100%" stop-color="{t['shadow_color']}" stop-opacity="0"/>
    </linearGradient>

    <filter id="soft-shadow" x="-8%" y="-8%" width="116%" height="132%">
      <feGaussianBlur stdDeviation="6"/>
    </filter>

    {"".join(clip_defs)}
  </defs>

  <g clip-path="url(#outer-clip)">
    <!-- Base canvas + Full-bleed atmospheric hero wash -->
    <rect width="{WIDTH}" height="{total_h}" fill="url(#canvas-bg)"/>
    <rect width="{WIDTH}" height="{hero_h + 48}" fill="url(#hero-wash)"/>

    <!-- Ambient light orbs -->
    <circle cx="144" cy="64" r="264" fill="url(#orb-cyan)" opacity="{t['orb_cyan_op']}"/>
    <circle cx="736" cy="96" r="280" fill="url(#orb-violet)" opacity="{t['orb_violet_op']}"/>
    <circle cx="440" cy="304" r="240" fill="url(#orb-teal)" opacity="{t['orb_teal_op']}"/>
    <circle cx="160" cy="{total_h - 160}" r="260" fill="url(#orb-violet)" opacity="{t['orb_gold_op']}"/>
    <circle cx="728" cy="{total_h - 120}" r="240" fill="url(#orb-cyan)" opacity="{t['orb_teal_op']}"/>

    <!-- Full-bleed orbital & topographic hero contours -->
    <g fill="none" stroke="{t['contour_stroke']}" stroke-opacity="{t['contour_op']}" stroke-width="1">
      <circle cx="768" cy="32" r="152"/>
      <circle cx="768" cy="32" r="224"/>
      <circle cx="768" cy="32" r="296"/>
      <path d="M 0 184 Q 220 116 440 168 T 880 132"/>
      <path d="M 0 216 Q 240 152 460 200 T 880 172"/>
    </g>

    <!-- Layered glass cards & typography -->
    {"".join(body_els)}

    <!-- Outer specular frame -->
    <rect x="0.5" y="0.5" width="{WIDTH - 1}" height="{total_h - 1}" rx="24" fill="none" stroke="url(#outer-border)" stroke-width="1"/>
  </g>
</svg>
"""


def main() -> None:
    parser = argparse.ArgumentParser(description="Render custom Trailhead hero SVGs.")
    parser.add_argument("--input", help="Optional path to Trailhead-Stats v3 JSON file")
    parser.add_argument("--out-dir", default="images", help="Output directory (default: images)")
    args = parser.parse_args()

    stats = load_stats(args.input)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    for theme in ("dark", "light"):
        svg = render_svg(stats, theme)
        out_path = out_dir / f"TScard-{theme}.svg"
        out_path.write_text(svg, encoding="utf-8")
        print(f"Wrote {out_path} ({len(svg):,} bytes)")


if __name__ == "__main__":
    main()
