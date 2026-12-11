"""
Builds assets/banner-terminal.svg: a macOS terminal that types a C program with syntax
colours, compiles it and prints the output, then loops. Pure SVG + CSS, so it animates
inside a GitHub README with no scripts.

Edit the SCRIPT below, then run:   python tools/make_banner.py
"""
from pathlib import Path
from xml.sax.saxutils import escape

OUT = Path(__file__).resolve().parent.parent / "assets" / "banner-terminal.svg"

# ── colours (VS Code "Dark+" for code) ──
K = {"kw": "#569CD6", "fn": "#DCDCAA", "str": "#CE9178", "esc": "#D7BA7D", "num": "#B5CEA8",
     "pre": "#C586C0", "p": "#D4D4D4", "user": "#3FB950", "path": "#58A6FF", "dim": "#8B949E",
     "out": "#00F7FF", "ok": "#3FB950"}

PROMPT = [("nethuli@macbook", "user"), (" ", "p"), ("~/stem", "path"), (" % ", "p")]

# Each step: (kind, segments). kind = "static" (shown at once), "cmd" (prompt + typed command),
# "code" (typed line), "out" (printed at once after a short pause), "end" (prompt + blinking cursor)
SCRIPT = [
    ("cmd",    [("cat > main.c", "p")]),
    ("code",   [("#include", "pre"), (" ", "p"), ("<stdio.h>", "str")]),
    ("code",   []),
    ("code",   [("int", "kw"), (" ", "p"), ("main", "fn"), ("() {", "p")]),
    ("code",   [("    ", "p"), ("printf", "fn"), ("(", "p"), ('"Women in STEM!', "str"), ("\\n", "esc"), ('"', "str"), (");", "p")]),
    ("code",   [("    ", "p"), ("return", "kw"), (" ", "p"), ("0", "num"), (";", "p")]),
    ("code",   [("}", "p")]),
    ("cmd",    [("gcc main.c -o stem && ./stem", "p")]),
    ("out",    [("Women in STEM!", "out")]),
    ("end",    []),
]
TITLE = "nethuli — ~/stem — zsh — 120×30"

# ── layout + timing ──
FS, CW, LH = 24, 15, 38          # font size, fixed character advance, line height
W, PAD_X, TOP = 1200, 34, 104      # canvas width, text left edge, first baseline
CHAR_T, LINE_GAP, OUT_PAUSE, HOLD = 0.055, 0.25, 0.55, 3.2
MONO = "'SF Mono','JetBrains Mono','Fira Code',Menlo,Consolas,'DejaVu Sans Mono','Liberation Mono',monospace"

t = 0.5
chunks = []   # (row, col0, segments, start, end)
end_row = end_t = None
for row, (kind, segs) in enumerate(SCRIPT):
    if kind == "static":
        chunks.append((row, 0, segs, 0.0, 0.0)); continue
    if kind in ("cmd", "end"):
        plen = sum(len(s) for s, _ in PROMPT)
        chunks.append((row, 0, PROMPT, t, t))           # prompt appears instantly
        if kind == "end":
            end_row, end_col, end_t = row, plen, t
            break
        n = sum(len(s) for s, _ in segs)
        t += 0.45                                        # "thinking" before typing
        chunks.append((row, plen, segs, t, t + n * CHAR_T)); t += n * CHAR_T + LINE_GAP
    elif kind == "code":
        n = sum(len(s) for s, _ in segs)
        chunks.append((row, 0, segs, t, t + max(n, 1) * CHAR_T)); t += max(n, 1) * CHAR_T + LINE_GAP
    elif kind == "out":
        t += OUT_PAUSE
        chunks.append((row, 0, segs, t, t)); t += 0.3

LOOP = round(end_t + HOLD, 2)
RESET = (LOOP - 0.25) / LOOP * 100
H = TOP + (len(SCRIPT) - 1) * LH + 46
pct = lambda s: f"{s / LOOP * 100:.3f}%"

css, body = [], []
for i, (row, col0, segs, s, e) in enumerate(chunks):
    y = TOP + row * LH
    x0 = PAD_X + col0 * CW
    text = "".join(seg for seg, _ in segs)
    n = len(text)
    if n == 0:
        continue
    # glyphs at fixed x positions (immune to font width differences)
    col, spans = 0, []
    for seg, k in segs:
        xs = " ".join(f"{x0 + (col + j) * CW:.1f}" for j in range(len(seg)))
        spans.append(f'<tspan x="{xs}" fill="{K[k]}">{escape(seg)}</tspan>')
        col += len(seg)
    weight = ' font-weight="700"' if any(k == "out" for _, k in segs) else ""
    glow = ' filter="url(#glow)"' if any(k == "out" for _, k in segs) else ""
    body.append(f'<text y="{y}" xml:space="preserve"{weight}{glow}>{"".join(spans)}</text>')
    wpx = n * CW
    if s == 0 and e == 0:
        continue                                          # always visible
    # cover block slides right in steps → reveals one character per step
    cls = f"c{i}"
    instant = e - s < 1e-6
    steps = 1 if instant else n
    e2 = s + 0.01 if instant else e
    body.append(f'<rect class="{cls}" x="{x0 - 8:.0f}" y="{y - FS - 6}" width="{wpx + 16:.0f}" height="{LH + 2}" fill="#16181d"/>')
    css.append(f".{cls}{{animation:{cls} {LOOP}s infinite}}"
               f"@keyframes {cls}{{0%,{pct(s)}{{transform:translateX(0);animation-timing-function:steps({steps},end)}}"
               f"{pct(e2)},{RESET:.3f}%{{transform:translateX({wpx + 8:.0f}px)}}"
               f"{RESET + 0.01:.3f}%,100%{{transform:translateX(0)}}}}")
    if not instant:
        # typing cursor travels with the text while this line is being typed
        ccls = f"k{i}"
        body.append(f'<rect class="{ccls}" x="{x0:.1f}" y="{y - FS + 3}" width="{CW - 2:.1f}" height="{FS + 4}" fill="#E6EDF3" opacity="0"/>')
        css.append(f".{ccls}{{animation:{ccls} {LOOP}s infinite}}"
                   f"@keyframes {ccls}{{0%,{pct(max(s - 0.01, 0))}{{opacity:0;transform:translateX(0)}}"
                   f"{pct(s)}{{opacity:1;transform:translateX(0);animation-timing-function:steps({n},end)}}"
                   f"{pct(e)}{{opacity:1;transform:translateX({wpx:.1f}px)}}"
                   f"{pct(e + 0.02)},100%{{opacity:0;transform:translateX({wpx:.1f}px)}}}}")

# final blinking cursor
ex = PAD_X + end_col * CW
ey = TOP + end_row * LH
body.append(f'<g class="endv"><rect class="blink" x="{ex:.1f}" y="{ey - FS + 3}" width="{CW - 2:.1f}" height="{FS + 4}" fill="#E6EDF3"/></g>')
css.append(f".endv{{animation:endv {LOOP}s infinite}}@keyframes endv{{0%,{pct(end_t - 0.01)}{{opacity:0}}{pct(end_t)},{RESET:.3f}%{{opacity:1}}{RESET + 0.01:.3f}%,100%{{opacity:0}}}}"
           ".blink{animation:blink 1s steps(1) infinite}@keyframes blink{50%{opacity:0}}")

svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H + 40}" viewBox="0 0 {W} {H + 40}" role="img" aria-label="macOS terminal typing a C program that prints Women in STEM!">
<title>int main() {{ printf("Women in STEM!\\n"); return 0; }}</title>
<defs>
  <linearGradient id="bar" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2f3137"/><stop offset="1" stop-color="#26282d"/></linearGradient>
  <filter id="shadow" x="-10%" y="-10%" width="120%" height="140%"><feDropShadow dx="0" dy="12" stdDeviation="14" flood-color="#000" flood-opacity="0.55"/></filter>
  <filter id="glow" x="-20%" y="-50%" width="140%" height="200%"><feGaussianBlur stdDeviation="3" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
  <clipPath id="win"><rect x="10" y="8" width="{W - 20}" height="{H}" rx="12"/></clipPath>
</defs>
<style>
  text{{font-family:{MONO};font-size:{FS}px}}
  {"".join(css)}
  @media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}
</style>
<g filter="url(#shadow)"><rect x="10" y="8" width="{W - 20}" height="{H}" rx="12" fill="#16181d"/></g>
<g clip-path="url(#win)">
  <rect x="10" y="8" width="{W - 20}" height="{H}" fill="#16181d"/>
  <rect x="10" y="8" width="{W - 20}" height="44" fill="url(#bar)"/>
  <rect x="10" y="51" width="{W - 20}" height="1" fill="#000" opacity=".6"/>
  <circle cx="38" cy="30" r="7.5" fill="#FF5F57"/><circle cx="62" cy="30" r="7.5" fill="#FEBC2E"/><circle cx="86" cy="30" r="7.5" fill="#28C840"/>
  <text x="{W / 2}" y="36" text-anchor="middle" style="font-family:-apple-system,'Segoe UI',Helvetica,Arial,sans-serif;font-size:15px;font-weight:600" fill="#9DA3AD">{escape(TITLE)}</text>
  {"".join(body)}
</g>
<rect x="10.5" y="8.5" width="{W - 21}" height="{H - 1}" rx="12" fill="none" stroke="#3a3d44"/>
</svg>'''
OUT.write_text(svg)
print(f"Saved {OUT}  (loop {LOOP}s)")
