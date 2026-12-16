#!/usr/bin/env python3
"""Generate the animated SVGs used by the root README.

All numbers drawn here come from the protocol docs (see docs/bonding-curve/mechanism.md):
BNB Chain, latest curve: r = 6.14 BNB, h = 107,036,752 tokens, K = 6,797,205,657.28.

Usage: python3 tools/readme-assets/generate.py   (writes .github/assets/*.svg)
Animations use SMIL + CSS and honour prefers-reduced-motion where CSS is used.
"""
from __future__ import annotations

import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / ".github" / "assets"
OUT.mkdir(parents=True, exist_ok=True)

SANS = "ui-sans-serif, -apple-system, BlinkMacSystemFont, 'Segoe UI', Inter, Roboto, Helvetica, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, 'Liberation Mono', monospace"

THEMES = {
    "dark": dict(
        bg="#0C0A1A", bg2="#120E2A", panel="#16122F", stroke="#2A2452", text="#F5F3FF", muted="#A19BCB",
        faint="#6E6899", grid="#FFFFFF", grid_op=0.045, purple="#5B31FF", purple2="#8E70FF", green="#D0FF00",
        green_text="#D0FF00", on_green="#0C0A1A", dot="#D0FF00", glow_op=0.55, chip="#1D1840",
    ),
    "light": dict(
        bg="#FBFAFF", bg2="#F1EDFF", panel="#FFFFFF", stroke="#E2DCFA", text="#130E33", muted="#5B5682",
        faint="#8F8AB2", grid="#130E33", grid_op=0.05, purple="#5B31FF", purple2="#5B31FF", green="#D0FF00",
        green_text="#4A6200", on_green="#130E33", dot="#5B31FF", glow_op=0.35, chip="#F1EDFF",
    ),
}

# Official Flap mark (butterfly), vectorised into .github/assets/flap-logo.svg (400×400, axis at x = 200).
_LOGO = (OUT / "flap-logo.svg").read_text()
WING_L, WING_R = re.findall(r'id="wing-(?:left|right)" fill="#5B31FF" d="([^"]+)"', _LOGO)


def flap_mark(x: float, y: float, size: float, theme: dict) -> str:
    """The official Flap mark (green tile, purple butterfly), scaled uniformly so its proportions never change.

    The only motion is a slow vertical float of the whole tile (SMIL), so the artwork is never distorted.
    """
    k = size / 400
    return (
        f'<g transform="translate({x} {y})">'
        f'<animateTransform attributeName="transform" type="translate" additive="sum" dur="6s" repeatCount="indefinite" '
        f'values="0 0;0 -5;0 0" keyTimes="0;.5;1" calcMode="spline" keySplines=".45 0 .55 1;.45 0 .55 1"/>'
        f'<g transform="scale({k:.5f})">'
        f'<rect width="400" height="400" rx="96" fill="#D0FF00"/>'
        f'<path fill="#5B31FF" d="{WING_L}"/><path fill="#5B31FF" d="{WING_R}"/>'
        f'</g></g>'
    )


# Bonding-curve parameters (BNB Chain, latest)
K = 6_797_205_657.28
H = 107_036_752
R = 6.14
SUPPLY = 1_000_000_000


def fdv_at(sold: float) -> float:
    x = SUPPLY * (1 - sold)
    return K / (x + H) ** 2 * SUPPLY


def raised_at(sold: float) -> float:
    x = SUPPLY * (1 - sold)
    return K / (x + H) - R


def price_at(sold: float) -> float:
    return fdv_at(sold) / SUPPLY


def reduced_motion_css() -> str:
    return "@media (prefers-reduced-motion: reduce){*{animation:none!important;transition:none!important}}"


def esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def curve_points(x0, y0, w, h, sold_max, fdv_max, n=120, sold_from=0.0):
    pts = []
    for i in range(n + 1):
        s = sold_from + (sold_max - sold_from) * i / n
        px = x0 + w * s
        py = y0 + h - h * min(fdv_at(s), fdv_max * 1.2) / fdv_max
        pts.append((px, py))
    return pts


def path_d(pts):
    return "M" + " L".join(f"{x:.2f},{y:.2f}" for x, y in pts)


def arc_fractions(pts, checkpoints_idx):
    seg = [math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]
    total = sum(seg)
    cum = [0.0]
    for s in seg:
        cum.append(cum[-1] + s)
    return [cum[i] / total for i in checkpoints_idx]


# ---------------------------------------------------------------- hero
def hero(theme: str) -> str:
    t = THEMES[theme]
    W, Hh = 1280, 440
    chips = ["BNB Chain", "Base", "X Layer", "Monad", "Robinhood Chain"]
    chip_svg = []
    cx = 72
    for i, c in enumerate(chips):
        w = int(len(c) * 7.9 + 30)
        chip_svg.append(
            f'<g class="chip" style="animation-delay:{0.35 + i * 0.12:.2f}s">'
            f'<rect x="{cx}" y="298" width="{w}" height="30" rx="15" fill="{t["chip"]}" stroke="{t["stroke"]}"/>'
            f'<text x="{cx + w / 2}" y="318" text-anchor="middle" font-size="13.5" font-weight="600" fill="{t["muted"]}">{c}</text></g>'
        )
        cx += w + 10

    # typing animation (discrete steps via SMIL)
    cmd = "$ make bootstrap && make test"
    cw = 9.62  # monospace char width at 16px
    n = len(cmd)
    type_dur = 9.0
    type_end = 0.42  # fraction of the loop spent typing
    vals = [f"{i * cw:.1f}" for i in range(n + 1)] + [f"{n * cw:.1f}"]
    kt = [f"{(i / n) * type_end:.4f}" for i in range(n + 1)] + ["1"]
    cursor_x = [f"{84 + i * cw:.1f}" for i in range(n + 1)] + [f"{84 + n * cw:.1f}"]

    # mini curve in the right panel
    px0, py0, pw, ph = 812, 122, 360, 180
    pts = curve_points(px0, py0, pw, ph, 0.8, 80)
    d = path_d(pts)
    area = d + f" L{px0 + pw * 0.8:.2f},{py0 + ph:.2f} L{px0:.2f},{py0 + ph:.2f} Z"
    mig_x = px0 + pw * 0.8

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{Hh}" viewBox="0 0 {W} {Hh}" role="img" aria-labelledby="t d">
<title id="t">Flap</title>
<desc id="d">Flap monorepo: the on-chain token launch protocol. Contracts, vault and app UI, agent skills and docs. Supports BNB Chain, Base, X Layer, Monad and Robinhood Chain.</desc>
<style>
text{{font-family:{SANS}}}
.mono{{font-family:{MONO}}}
.glow1{{animation:float1 14s ease-in-out infinite alternate}}
.glow2{{animation:float2 17s ease-in-out infinite alternate}}
.chip{{opacity:0;animation:rise .7s cubic-bezier(.2,.8,.2,1) forwards}}
.fade{{opacity:0;animation:rise .9s cubic-bezier(.2,.8,.2,1) forwards}}
.pulse{{transform-origin:center;transform-box:fill-box;animation:pulse 2.2s ease-out infinite}}
@keyframes float1{{from{{transform:translate(0,0)}}to{{transform:translate(90px,40px)}}}}
@keyframes float2{{from{{transform:translate(0,0)}}to{{transform:translate(-110px,-30px)}}}}
@keyframes rise{{from{{opacity:0;transform:translateY(8px)}}to{{opacity:1;transform:none}}}}
@keyframes pulse{{0%{{transform:scale(1);opacity:.7}}100%{{transform:scale(3.2);opacity:0}}}}
.logo{{opacity:0;animation:rise .9s cubic-bezier(.2,.8,.2,1) .05s forwards}}
{reduced_motion_css()}
</style>
<defs>
  <clipPath id="frame"><rect width="{W}" height="{Hh}" rx="24"/></clipPath>
  <filter id="logoGlow" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="14"/></filter>
  <pattern id="grid" width="32" height="32" patternUnits="userSpaceOnUse">
    <path d="M32 0H0V32" fill="none" stroke="{t["grid"]}" stroke-opacity="{t["grid_op"]}"/>
  </pattern>
  <radialGradient id="g1"><stop offset="0" stop-color="{t["purple"]}" stop-opacity="{t["glow_op"]}"/><stop offset="1" stop-color="{t["purple"]}" stop-opacity="0"/></radialGradient>
  <radialGradient id="g2"><stop offset="0" stop-color="{t["green"]}" stop-opacity="{t["glow_op"] * 0.45:.2f}"/><stop offset="1" stop-color="{t["green"]}" stop-opacity="0"/></radialGradient>
  <linearGradient id="fadeGrid" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity="1"/><stop offset="1" stop-color="#fff" stop-opacity="0.15"/></linearGradient>
  <mask id="gridMask"><rect width="{W}" height="{Hh}" fill="url(#fadeGrid)"/></mask>
  <linearGradient id="area" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{t["purple"]}" stop-opacity=".35"/><stop offset="1" stop-color="{t["purple"]}" stop-opacity="0"/></linearGradient>
  <linearGradient id="stroke" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{t["purple2"]}"/><stop offset="1" stop-color="{t["purple"]}"/></linearGradient>
  <clipPath id="typeClip"><rect x="84" y="364" width="0" height="30">
    <animate attributeName="width" dur="{type_dur}s" repeatCount="indefinite" calcMode="discrete" values="{";".join(vals)}" keyTimes="{";".join(kt)}"/>
  </rect></clipPath>
</defs>
<g clip-path="url(#frame)">
  <rect width="{W}" height="{Hh}" fill="{t["bg"]}"/>
  <ellipse class="glow1" cx="260" cy="40" rx="420" ry="260" fill="url(#g1)"/>
  <ellipse class="glow2" cx="1120" cy="420" rx="380" ry="240" fill="url(#g2)"/>
  <rect width="{W}" height="{Hh}" fill="url(#grid)" mask="url(#gridMask)"/>
  <rect x=".5" y=".5" width="{W - 1}" height="{Hh - 1}" rx="23.5" fill="none" stroke="{t["stroke"]}"/>

  <!-- badge -->
  <g class="fade">
    <rect x="72" y="50" width="246" height="30" rx="15" fill="{t["chip"]}" stroke="{t["stroke"]}"/>
    <circle class="pulse" cx="92" cy="65" r="4" fill="{t["green"]}"/>
    <circle cx="92" cy="65" r="4" fill="{t["green"]}"/>
    <text x="106" y="70" font-size="12.5" font-weight="700" letter-spacing="1.4" fill="{t["muted"]}">OPEN-SOURCE MONOREPO</text>
  </g>

  <!-- official mark -->
  <g class="logo">
    <rect x="76" y="106" width="88" height="88" rx="22" fill="{t["green"]}" opacity=".32" filter="url(#logoGlow)">
      <animate attributeName="opacity" dur="6s" repeatCount="indefinite" values=".32;.18;.32" keyTimes="0;.5;1"/>
    </rect>
    {flap_mark(72, 102, 96, t)}
  </g>

  <!-- title -->
  <g class="fade" style="animation-delay:.08s">
    <text x="192" y="184" font-size="96" font-weight="800" letter-spacing="-4" fill="{t["text"]}">Flap<tspan fill="{t["dot"]}">.</tspan></text>
  </g>
  <g class="fade" style="animation-delay:.18s">
    <text x="72" y="244" font-size="27" font-weight="650" letter-spacing="-.4" fill="{t["text"]}">The on-chain token launch protocol.</text>
    <text x="72" y="274" font-size="17" fill="{t["muted"]}">Contracts, vault and app UIs, agent skills and docs, in one repository.</text>
  </g>
  {"".join(chip_svg)}

  <!-- terminal -->
  <g class="fade" style="animation-delay:.9s">
    <rect x="72" y="356" width="420" height="46" rx="12" fill="{t["panel"]}" stroke="{t["stroke"]}"/>
    <text class="mono" x="84" y="385" font-size="16" fill="{t["text"]}" clip-path="url(#typeClip)">
      <tspan fill="{t["green_text"]}">$</tspan> make bootstrap <tspan fill="{t["faint"]}">&amp;&amp;</tspan> make test</text>
    <rect y="370" width="9" height="20" rx="1.5" fill="{t["purple2"]}">
      <animate attributeName="x" dur="{type_dur}s" repeatCount="indefinite" calcMode="discrete" values="{";".join(cursor_x)}" keyTimes="{";".join(kt)}"/>
      <animate attributeName="opacity" dur="1.05s" repeatCount="indefinite" values="1;1;0;0" keyTimes="0;.5;.55;1"/>
    </rect>
  </g>

  <!-- curve card -->
  <g class="fade" style="animation-delay:.3s">
    <rect x="780" y="58" width="424" height="324" rx="20" fill="{t["panel"]}" stroke="{t["stroke"]}"/>
    <text x="808" y="94" font-size="14" font-weight="700" fill="{t["text"]}">Bonding curve</text>
    <text x="1176" y="94" font-size="12.5" text-anchor="end" fill="{t["faint"]}" class="mono">BNB Chain</text>
    <line x1="{px0}" y1="{py0 + ph}" x2="{px0 + pw}" y2="{py0 + ph}" stroke="{t["stroke"]}"/>
    <rect x="{mig_x:.1f}" y="{py0 - 6}" width="{px0 + pw - mig_x:.1f}" height="{ph + 6}" fill="{t["green"]}" fill-opacity=".08"/>
    <line x1="{mig_x:.1f}" y1="{py0 - 6}" x2="{mig_x:.1f}" y2="{py0 + ph}" stroke="{t["green_text"]}" stroke-dasharray="4 4"/>
    <text x="{mig_x + 8:.1f}" y="{py0 + 12}" font-size="11.5" font-weight="700" fill="{t["green_text"]}">DEX</text>
    <text x="{mig_x + 8:.1f}" y="{py0 + 27}" font-size="11" fill="{t["faint"]}">at 80%</text>
    <path d="{area}" fill="url(#area)" opacity="0">
      <animate attributeName="opacity" dur="7s" repeatCount="indefinite" values="0;1;1;0" keyTimes="0;.5;.9;1"/>
    </path>
    <path id="heroCurve" d="{d}" fill="none" stroke="url(#stroke)" stroke-width="3.5" stroke-linecap="round" pathLength="1" stroke-dasharray="1" stroke-dashoffset="1">
      <animate attributeName="stroke-dashoffset" dur="7s" repeatCount="indefinite" values="1;0;0;1" keyTimes="0;.5;.9;1"/>
    </path>
    <circle r="6.5" fill="{t["green"]}" stroke="{t["panel"]}" stroke-width="3">
      <animateMotion dur="7s" repeatCount="indefinite" keyPoints="0;1;1;0" keyTimes="0;.5;.9;1" calcMode="linear"><mpath href="#heroCurve"/></animateMotion>
    </circle>
    <text x="{px0}" y="{py0 + ph + 26}" font-size="11.5" fill="{t["faint"]}">0%</text>
    <text x="{px0 + pw}" y="{py0 + ph + 26}" text-anchor="end" font-size="11.5" fill="{t["faint"]}">100% sold</text>
    <text class="mono" x="808" y="354" font-size="13.5" fill="{t["muted"]}">(x + h)(y + r) = K</text>
    <text x="1176" y="354" text-anchor="end" font-size="12.5" fill="{t["faint"]}">≈{raised_at(0.8):.0f} BNB to migrate</text>
  </g>
</g>
</svg>
'''


# ---------------------------------------------------------------- bonding curve chart
def curve_chart(theme: str) -> str:
    t = THEMES[theme]
    W, Hh = 1280, 580
    x0, y0, w, h = 110, 120, 1060, 340
    fdv_max = 80
    sold_end = 0.8
    pts = curve_points(x0, y0, w, h, sold_end, fdv_max, n=160)
    d = path_d(pts)
    area = d + f" L{x0 + w * sold_end:.2f},{y0 + h} L{x0},{y0 + h} Z"
    # dashed continuation after migration (clipped)
    post = curve_points(x0, y0, w, h, 0.84, fdv_max, n=20, sold_from=0.8)
    checkpoints = [0.0, 0.2, 0.4, 0.6, 0.8]
    idx = [round(c / sold_end * 160) for c in checkpoints]
    frac = arc_fractions(pts, idx)

    dur = 12.0
    travel = 0.62  # share of the loop spent travelling
    key_t = [f * travel for f in frac]
    # Motion: hold at each checkpoint is implicit; linear in arc length, reaching checkpoints at key_t
    kp = ";".join(f"{f:.4f}" for f in frac) + ";1;0"
    kt = ";".join(f"{k:.4f}" for k in key_t) + ";0.93;1"

    grid = []
    for v in range(0, fdv_max + 1, 20):
        yy = y0 + h - h * v / fdv_max
        grid.append(f'<line x1="{x0}" y1="{yy:.1f}" x2="{x0 + w}" y2="{yy:.1f}" stroke="{t["grid"]}" stroke-opacity="{t["grid_op"] * 2:.3f}"/>')
        grid.append(f'<text x="{x0 - 14}" y="{yy + 4:.1f}" text-anchor="end" font-size="13" fill="{t["faint"]}">{v}</text>')
    for s in range(0, 101, 10):
        xx = x0 + w * s / 100
        grid.append(f'<text x="{xx:.1f}" y="{y0 + h + 28}" text-anchor="middle" font-size="13" fill="{t["faint"]}">{s}%</text>')

    marks = []
    readouts = []
    n = len(checkpoints)
    for i, (c, (px, py)) in enumerate(zip(checkpoints, [pts[j] for j in idx])):
        start = key_t[i]
        end = key_t[i + 1] if i + 1 < n else 0.93
        # marker appears when the dot arrives and stays until the loop resets
        marks.append(
            f'<circle cx="{px:.1f}" cy="{py:.1f}" r="4.5" fill="{t["panel"]}" stroke="{t["purple2"]}" stroke-width="2.5" opacity="0">'
            f'<animate attributeName="opacity" dur="{dur}s" repeatCount="indefinite" calcMode="discrete" values="0;1;0" keyTimes="0;{start:.4f};0.93"/></circle>'
        )
        label = f"{int(c * 100)}% sold"
        readouts.append(f'''<g opacity="0">
      <animate attributeName="opacity" dur="{dur}s" repeatCount="indefinite" calcMode="discrete" values="0;1;0" keyTimes="0;{start:.4f};{end:.4f}"/>
      <text x="150" y="176" font-size="13" font-weight="700" letter-spacing="1" fill="{t["faint"]}">{label.upper()}</text>
      <text x="150" y="206" font-size="24" font-weight="750" fill="{t["text"]}">{fdv_at(c):.2f} BNB <tspan font-size="14" font-weight="500" fill="{t["muted"]}">FDV</tspan></text>
      <text x="150" y="232" font-size="14" fill="{t["muted"]}" class="mono">price {price_at(c):.3e} BNB</text>
      <text x="150" y="254" font-size="14" fill="{t["muted"]}" class="mono">raised {raised_at(c):5.2f} BNB</text>
    </g>''')

    mig_x = x0 + w * sold_end
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{Hh}" viewBox="0 0 {W} {Hh}" role="img" aria-labelledby="t d">
<title id="t">Flap bonding curve on BNB Chain</title>
<desc id="d">Fully diluted value against share of supply sold for the current BNB Chain curve: {fdv_at(0):.2f} BNB at launch, {fdv_at(0.8):.2f} BNB at 80% sold, when about {raised_at(0.8):.1f} BNB has been raised and the token migrates to the DEX.</desc>
<style>text{{font-family:{SANS}}}.mono{{font-family:{MONO}}}{reduced_motion_css()}</style>
<defs>
  <linearGradient id="area" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{t["purple"]}" stop-opacity=".32"/><stop offset="1" stop-color="{t["purple"]}" stop-opacity="0"/></linearGradient>
  <linearGradient id="stroke" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{t["purple2"]}"/><stop offset="1" stop-color="{t["purple"]}"/></linearGradient>
  <clipPath id="plot"><rect x="{x0}" y="{y0 - 10}" width="{w}" height="{h + 10}"/></clipPath>
  <clipPath id="frame"><rect width="{W}" height="{Hh}" rx="22"/></clipPath>
</defs>
<g clip-path="url(#frame)">
<rect width="{W}" height="{Hh}" fill="{t["bg"]}"/>
<rect x=".5" y=".5" width="{W - 1}" height="{Hh - 1}" rx="21.5" fill="none" stroke="{t["stroke"]}"/>
<text x="56" y="56" font-size="22" font-weight="750" fill="{t["text"]}">Bonding curve, BNB Chain</text>
<text x="56" y="84" font-size="14.5" fill="{t["muted"]}"><tspan class="mono">(x + h)(y + r) = K</tspan>  ·  r = 6.14 BNB · h = 107,036,752 · K = 6,797,205,657.28 · supply 1,000,000,000</text>
{"".join(grid)}
<text transform="translate(52 {y0 + h / 2}) rotate(-90)" text-anchor="middle" font-size="13" fill="{t["faint"]}">FDV (BNB)</text>
<text x="{x0 + w / 2}" y="{y0 + h + 56}" text-anchor="middle" font-size="13" fill="{t["faint"]}">Share of supply bought from the curve</text>
<rect x="{mig_x:.1f}" y="{y0 - 10}" width="{x0 + w - mig_x:.1f}" height="{h + 10}" fill="{t["green"]}" fill-opacity=".07"/>
<line x1="{mig_x:.1f}" y1="{y0 - 10}" x2="{mig_x:.1f}" y2="{y0 + h}" stroke="{t["green_text"]}" stroke-width="1.5" stroke-dasharray="5 5"/>
<text x="{mig_x + 16:.1f}" y="{y0 + 70}" font-size="15" font-weight="750" fill="{t["green_text"]}">Migration to DEX</text>
<text x="{mig_x + 16:.1f}" y="{y0 + 94}" font-size="13.5" fill="{t["muted"]}">Unsold supply and the</text>
<text x="{mig_x + 16:.1f}" y="{y0 + 113}" font-size="13.5" fill="{t["muted"]}">≈{raised_at(0.8):.0f} BNB raised become</text>
<text x="{mig_x + 16:.1f}" y="{y0 + 132}" font-size="13.5" fill="{t["muted"]}">PancakeSwap liquidity.</text>
<g clip-path="url(#plot)">
  <path d="{path_d(post)}" fill="none" stroke="{t["faint"]}" stroke-width="2" stroke-dasharray="3 6"/>
  <path d="{area}" fill="url(#area)"/>
  <path id="curve" d="{d}" fill="none" stroke="url(#stroke)" stroke-width="3.5" stroke-linecap="round"/>
</g>
{"".join(marks)}
<circle r="12" fill="{t["green"]}" fill-opacity=".25">
  <animateMotion dur="{dur}s" repeatCount="indefinite" keyPoints="{kp}" keyTimes="{kt}" calcMode="linear"><mpath href="#curve"/></animateMotion>
  <animate attributeName="r" dur="1.6s" repeatCount="indefinite" values="8;15;8"/>
</circle>
<circle r="6.5" fill="{t["green"]}" stroke="{t["bg"]}" stroke-width="3">
  <animateMotion dur="{dur}s" repeatCount="indefinite" keyPoints="{kp}" keyTimes="{kt}" calcMode="linear"><mpath href="#curve"/></animateMotion>
</circle>
<rect x="130" y="150" width="268" height="122" rx="14" fill="{t["panel"]}" stroke="{t["stroke"]}"/>
{"".join(readouts)}
<text x="56" y="{Hh - 26}" font-size="12.5" fill="{t["faint"]}">Values exclude the 1% curve fee and any tax. r, h and K are fixed per token; read them on-chain with Portal.getTokenV8Safe(token).</text>
</g>
</svg>
'''


# ---------------------------------------------------------------- tax flow
def tax_flow(theme: str) -> str:
    t = THEMES[theme]
    W, Hh = 1280, 500

    def node(x, y, w, h, title, sub, accent=False, mono_sub=True):
        fill = t["purple"] if accent else t["panel"]
        stroke = t["purple"] if accent else t["stroke"]
        tc = "#FFFFFF" if accent else t["text"]
        sc = "#DCD3FF" if accent else t["muted"]
        cls = ' class="mono"' if mono_sub else ""
        return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="16" fill="{fill}" stroke="{stroke}"/>'
                f'<text x="{x + 20}" y="{y + 32}" font-size="15.5" font-weight="700" fill="{tc}">{esc(title)}</text>'
                f'<text{cls} x="{x + 20}" y="{y + 54}" font-size="12.5" fill="{sc}">{esc(sub)}</text>')

    outs = [
        ("Vault or marketing", "mktBps → beneficiary / vault", 92),
        ("Dividends", "dividendBps → holders", 192),
        ("Burn", "deflationBps → 0xdead", 292),
        ("Liquidity", "lpBps → pool, LP burned", 392),
    ]
    paths, particles, out_nodes = [], [], []
    src = (300, 250)  # trade → tax
    proc_l, proc_r = (430, 250), (690, 250)
    # trade -> processor
    paths.append(('p0', f"M{src[0]},{src[1]} L{proc_l[0]},{proc_l[1]}"))
    for i, (title, sub, y) in enumerate(outs):
        cy = y + 33
        pid = f"p{i + 1}"
        paths.append((pid, f"M{proc_r[0]},{proc_r[1]} C{proc_r[0] + 130},{proc_r[1]} {870 - 130},{cy} 870,{cy}"))
        out_nodes.append(node(870, y, 330, 66, title, sub))
    # protocol / commission branch
    paths.append(("pf", f"M{(proc_l[0] + proc_r[0]) // 2},{proc_l[1] - 38} L{(proc_l[0] + proc_r[0]) // 2},120"))

    path_svg = "".join(
        f'<path id="{pid}" d="{d}" fill="none" stroke="{t["stroke"]}" stroke-width="2"/>' for pid, d in paths
    )
    colors = [t["green"], t["purple2"], t["green"], t["purple2"]]
    for k in range(3):
        particles.append(
            f'<circle r="5" fill="{t["green"]}"><animateMotion dur="1.4s" begin="{k * 0.47:.2f}s" repeatCount="indefinite"><mpath href="#p0"/></animateMotion></circle>'
        )
    for i in range(4):
        for k in range(2):
            particles.append(
                f'<circle r="4.5" fill="{colors[i]}"><animateMotion dur="2.2s" begin="{0.3 + i * 0.25 + k * 1.1:.2f}s" repeatCount="indefinite" keyPoints="0;1" keyTimes="0;1" calcMode="spline" keySplines=".4 0 .2 1"><mpath href="#p{i + 1}"/></animateMotion></circle>'
            )
    particles.append(
        f'<circle r="3.5" fill="{t["faint"]}"><animateMotion dur="2.4s" begin=".8s" repeatCount="indefinite"><mpath href="#pf"/></animateMotion></circle>'
    )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{Hh}" viewBox="0 0 {W} {Hh}" role="img" aria-labelledby="t d">
<title id="t">How Flap Tax Token V3 routes tax revenue</title>
<desc id="d">Every buy and sell pays the token's tax. The tax processor first takes the protocol fee (up to 0.3% of volume) and an optional commission, then splits the remainder between vault or marketing, dividends, burn and liquidity; the four shares sum to 10,000 basis points.</desc>
<style>text{{font-family:{SANS}}}.mono{{font-family:{MONO}}}{reduced_motion_css()}</style>
<defs><clipPath id="frame"><rect width="{W}" height="{Hh}" rx="22"/></clipPath></defs>
<g clip-path="url(#frame)">
<rect width="{W}" height="{Hh}" fill="{t["bg"]}"/>
<rect x=".5" y=".5" width="{W - 1}" height="{Hh - 1}" rx="21.5" fill="none" stroke="{t["stroke"]}"/>
<text x="56" y="52" font-size="22" font-weight="750" fill="{t["text"]}">Tax revenue, end to end</text>
<text x="56" y="78" font-size="14.5" fill="{t["muted"]}">Tax Token V3: buy and sell rates set separately (1–10%); the split is fixed at launch.</text>
{path_svg}
{node(60, 210, 240, 80, "Buy / sell", "curve or DEX pool")}
{node(430, 212, 260, 76, "Tax processor", "liquidates when threshold hit", accent=True)}
<rect x="452" y="96" width="216" height="40" rx="12" fill="{t["chip"]}" stroke="{t["stroke"]}"/>
<text x="560" y="121" text-anchor="middle" font-size="12.5" fill="{t["muted"]}">protocol ≤ 0.3% · commission</text>
{"".join(out_nodes)}
{"".join(particles)}
<text x="56" y="{Hh - 28}" font-size="12.5" fill="{t["faint"]}"><tspan class="mono">mktBps + dividendBps + deflationBps + lpBps = 10000</tspan>   ·   see docs/bonding-curve/tax-token-v3.md</text>
</g>
</svg>
'''


def main() -> None:
    for theme in THEMES:
        (OUT / f"hero-{theme}.svg").write_text(hero(theme))
        (OUT / f"bonding-curve-{theme}.svg").write_text(curve_chart(theme))
        (OUT / f"tax-flow-{theme}.svg").write_text(tax_flow(theme))
    print("wrote", ", ".join(sorted(p.name for p in OUT.glob("*.svg"))))


if __name__ == "__main__":
    main()
