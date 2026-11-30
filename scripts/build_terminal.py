#!/usr/bin/env python3
"""Generate assets/terminal.svg: an animated tmux/terminal session (SMIL, no JS).

Edit the SESSION list below and run:  python3 scripts/build_terminal.py
"""
from html import escape
from pathlib import Path

# gruvbox dark
BG, BG1, FG, GRAY = "#1d2021", "#282828", "#ebdbb2", "#928374"
RED, GREEN, YELLOW, BLUE = "#fb4934", "#b8bb26", "#fabd2f", "#83a598"
PURPLE, AQUA, ORANGE = "#d3869b", "#8ec07c", "#fe8019"

W = 900
FS = 14            # font size
LH = 19            # line height
CW = FS * 0.62     # estimated char width (slightly generous for the typing mask)
PAD_X = 22
TOP = 46           # first baseline
TYPE_SPEED = 0.045 # seconds per typed char

BANNER = [
    "███╗   ███╗ █████╗ ████████╗███████╗██╗   ██╗███████╗",
    "████╗ ████║██╔══██╗╚══██╔══╝██╔════╝██║   ██║██╔════╝",
    "██╔████╔██║███████║   ██║   █████╗  ██║   ██║███████╗",
    "██║╚██╔╝██║██╔══██║   ██║   ██╔══╝  ██║   ██║╚════██║",
    "██║ ╚═╝ ██║██║  ██║   ██║   ███████╗╚██████╔╝███████║",
    "╚═╝     ╚═╝╚═╝  ╚═╝   ╚═╝   ╚══════╝ ╚═════╝ ╚══════╝",
]

INFO = [
    ("user", "mateus sampaio (apolo442)"),
    ("role", "software engineer"),
    ("focus", "fullstack · automation · ai integrations"),
    ("os", "fedora 44 (desk) / debian 13 (homelab)"),
    ("stack", "typescript · python · node · next.js"),
    ("infra", "docker · systemd · nginx · tailscale"),
    ("edu", "b.eng. computer engineering"),
    ("loc", "feira de santana, br [utc-3]"),
    ("status", "open to work · remote"),
]

PROMPT = [("apolo", GREEN), ("@", FG), ("fedora", AQUA), (" ~ ", BLUE), ("$ ", FG)]
PROMPT_LEN = sum(len(t) for t, _ in PROMPT)


def tspans(parts):
    return "".join(f'<tspan fill="{c}">{escape(t)}</tspan>' for t, c in parts)


out, defs = [], []
t = 0.6          # animation clock (s)
y = TOP
clip_id = 0


def appear(at):
    return f'<set attributeName="opacity" to="1" begin="{at:.2f}s" fill="freeze"/>'


def line(parts, at, x=PAD_X, extra=""):
    out.append(f'<text x="{x}" y="{y}" opacity="0"{extra}>{tspans(parts)}{appear(at)}</text>')


def command(cmd):
    """prompt appears, then the command is typed char by char."""
    global t, y, clip_id
    clip_id += 1
    x0 = PAD_X + PROMPT_LEN * CW
    n = len(cmd)
    widths = ";".join(f"{i * CW:.1f}" for i in range(n + 1))
    times = ";".join(f"{i / n:.3f}" for i in range(n + 1))
    dur = n * TYPE_SPEED
    defs.append(
        f'<clipPath id="c{clip_id}"><rect x="{x0 - 1:.1f}" y="{y - FS}" width="0" height="{LH + 2}">'
        f'<animate attributeName="width" values="{widths}" keyTimes="{times}" calcMode="discrete" '
        f'begin="{t + 0.35:.2f}s" dur="{dur:.2f}s" fill="freeze"/></rect></clipPath>'
    )
    line(PROMPT, t)
    out.append(
        f'<text x="{x0:.1f}" y="{y}" fill="{FG}" clip-path="url(#c{clip_id})">{escape(cmd)}</text>'
    )
    t += 0.35 + dur + 0.35
    y += LH


def output(parts_list, step=0.07, x=PAD_X):
    global t, y
    for parts in parts_list:
        line(parts, t, x=x)
        t += step
        y += LH
    t += 0.25


# ── session ──────────────────────────────────────────────────────────────
command("figlet -f ansi_shadow mateus")
# banner drawn as pixel cells (font-independent): █ = lit, box-drawing = shadow
for row in BANNER:
    cells = []
    for i, ch in enumerate(row):
        if ch == " ":
            continue
        fill = GREEN if ch == "█" else "#3a3d14"
        cells.append(f'<rect x="{PAD_X + i * CW:.1f}" y="{y - FS + 1}" width="{CW + 0.4:.1f}" height="{LH:.0f}" fill="{fill}"/>')
    out.append(f'<g opacity="0">{"".join(cells)}{appear(t)}</g>')
    t += 0.09
    y += LH
t += 0.25
y += 4

command("fastfetch --logo none")
info_rows = []
for k, v in INFO:
    info_rows.append([(f"{k:<8}", YELLOW), ("│ ", GRAY), (v, FG)])
info_rows.append([("-" * 46, GRAY)])
output(info_rows, step=0.06)
# color palette blocks
blocks_y = y - LH + 6
palette = [BG1, RED, GREEN, YELLOW, BLUE, PURPLE, AQUA, FG]
for i, c in enumerate(palette):
    out.append(
        f'<rect x="{PAD_X + i * 30}" y="{blocks_y}" width="26" height="12" fill="{c}" opacity="0">'
        f'{appear(t + i * 0.05)}</rect>'
    )
t += 0.6
y += 8

# final prompt + blinking cursor
line(PROMPT, t)
cx = PAD_X + PROMPT_LEN * CW
out.append(
    f'<rect x="{cx:.1f}" y="{y - FS + 2}" width="{CW:.1f}" height="{FS + 2}" fill="{FG}" opacity="0">'
    f'<animate attributeName="opacity" values="1;1;0;0" keyTimes="0;0.5;0.5;1" dur="1.1s" '
    f'begin="{t:.2f}s" repeatCount="indefinite"/></rect>'
)
y += LH

# ── frame ────────────────────────────────────────────────────────────────
H = y + 26
status_y = H - 22
frame = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Terminal session: mateus sampaio, software engineer">
<style>
  text {{ font-family: 'JetBrains Mono','Fira Code','DejaVu Sans Mono','Cascadia Mono',Menlo,Consolas,monospace; font-size: {FS}px; white-space: pre; }}
  .sb {{ font-size: 12px; }}
</style>
<defs>{"".join(defs)}</defs>
<rect width="{W}" height="{H}" rx="6" fill="{BG}" stroke="#3c3836" stroke-width="2"/>
<rect x="1" y="1" width="{W - 2}" height="22" rx="5" fill="{BG1}"/>
<text class="sb" x="{W / 2}" y="16" fill="{GRAY}" text-anchor="middle">apolo@fedora: ~  ─  bash  ─  {W // 9}x{(H - 48) // LH}</text>
<text class="sb" x="12" y="16" fill="{GRAY}">[x]</text>
{"".join(out)}
<rect x="1" y="{status_y}" width="{W - 2}" height="21" fill="{GREEN}"/>
<text class="sb" x="10" y="{status_y + 15}" fill="{BG}">[apolo442] 0:bash*  1:dev  2:logs  3:ssh-homelab-</text>
<text class="sb" x="{W - 10}" y="{status_y + 15}" fill="{BG}" text-anchor="end">"fedora" · feira de santana · utc-3</text>
</svg>
'''

dest = Path(__file__).resolve().parent.parent / "assets" / "terminal.svg"
dest.parent.mkdir(exist_ok=True)
dest.write_text(frame, encoding="utf-8")
print(f"wrote {dest} ({W}x{H}, animation {t:.1f}s)")
