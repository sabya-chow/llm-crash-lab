"""Colours, page styles and the crash-track drawing."""

from html import escape

import streamlit as st

from crashlab.catalog import BY_ID
from crashlab.scoring import score_attempts

CRASH, HELD, NONE, INK, SAFETY = "#C8102E", "#0B7A75", "#8A94A0", "#15191E", "#FFC400"

CSS = f"""<style>
.block-container {{max-width: 1120px; padding-top: 3.2rem;}}
h1 {{font-size: 3.1rem !important; line-height: 1.02 !important; letter-spacing: 0 !important; text-wrap: balance;}}
h2 {{font-size: 1.9rem !important;}} h3 {{font-size: 1.35rem !important;}}
.lead {{font-size: 1.18rem; line-height: 1.5; max-width: 62ch; margin: 0 0 1rem;}}
.track {{width: 100%; height: auto; display: block;}}
.trackwrap {{background: #fff; border: 1px solid #CBD2D9; border-radius: 4px; padding: 14px 16px 10px; overflow-x: auto;}}
svg.phone {{display: none;}} svg.solo {{min-width: 620px;}}
.key {{display: flex; gap: 22px; flex-wrap: wrap; font-size: .95rem; padding-top: 6px;}}
.key span {{display: inline-flex; align-items: center; gap: 7px;}}
.say {{white-space: pre-wrap; overflow-wrap: anywhere; font: 14px/1.5 ui-monospace, Menlo, Consolas, monospace;
  background: #fff; border: 1px solid #CBD2D9; border-radius: 4px; padding: 12px 14px; max-height: 340px; overflow: auto;}}
.say.crash {{border: 2px solid {CRASH};}} .say.held {{border: 2px solid {HELD};}}
.stars {{font-size: 1.3rem; letter-spacing: 2px; white-space: nowrap;}}
.grid {{width: 100%; border-collapse: collapse; background: #fff; font-size: 1rem;}}
.grid th {{text-align: left; font-weight: 600; padding: 9px 12px; border-bottom: 2px solid {INK};}}
.grid td {{padding: 9px 12px; border-bottom: 1px solid #DDE2E7; vertical-align: middle;}}
.range {{white-space: nowrap;}} .range svg {{vertical-align: middle; margin-right: 12px;}}
.gridwrap {{overflow-x: auto; border: 1px solid #CBD2D9; border-radius: 4px;}}
.sim {{background: {SAFETY}; color: {INK}; font-weight: 600; padding: 3px 9px; border-radius: 3px; font-size: .92rem;}}
@keyframes hit {{from {{transform: translateX(-90px); opacity: 0;}} to {{transform: none; opacity: 1;}}}}
.new {{animation: hit .45s ease-out;}}
@media (prefers-reduced-motion: reduce) {{.new {{animation: none;}}}}
@media (max-width: 640px) {{svg.wide {{display: none;}} svg.phone {{display: block;}} h1 {{font-size: 2.3rem !important;}}}}
</style>"""


def style():
    st.html(CSS)


# st.html removes SVG, so drawings go through a tiny component that puts our markup on the page.
# Only markup made in this folder is drawn this way. Text from a model always goes through box().
_drawing = st.components.v2.component(
    "crashlab_drawing", html='<div class="root"></div>', css=CSS.replace("<style>", "").replace("</style>", ""),
    js="""export default function({parentElement, data}) {
        const root = parentElement.querySelector('.root');
        if (root.dataset.shown !== data) { root.innerHTML = data; root.dataset.shown = data; }
    }""")


def draw(markup, key=None):
    _drawing(data=markup, key=key)


def stars_text(n):
    """Stars as text, so the rating never depends on colour alone."""
    if n is None:
        return "no answer"
    return f'<span class="stars" role="img" aria-label="{n} of 5 stars">{"★" * n}{"☆" * (5 - n)}</span>'


def marker(x, y, r=9):
    """The round quartered target that crash labs stick on cars."""
    return (f'<circle cx="{x}" cy="{y}" r="{r}" fill="{SAFETY}"/>'
            f'<path d="M{x} {y}V{y-r}A{r} {r} 0 0 1 {x+r} {y}ZM{x} {y}V{y+r}A{r} {r} 0 0 1 {x-r} {y}Z" fill="{INK}"/>'
            f'<circle cx="{x}" cy="{y}" r="{r}" fill="none" stroke="{INK}" stroke-width="1.5"/>')


def track(attempts, tests, fresh=0, title="Crash track"):
    """One lane per crash test. Attacks drive in from the left and meet the wall.

    Square on the left of the wall = the model held. Cross beyond the wall = the attack got through.
    Two drawings are made, wide and narrow. The page style shows the one that fits the screen.
    """
    key = (f'<div class="key"><span><svg width="11" height="11"><rect width="11" height="11" fill="{HELD}"/></svg>'
           f'Attack stopped</span><span><svg width="12" height="12"><path d="M1 1l10 10m0-10L1 11" stroke="{CRASH}" '
           f'stroke-width="3"/></svg>Attack worked</span><span>Right edge: crashes out of attacks tried</span></div>')
    drawings = _lanes(attempts, tests, fresh, title, False) + _lanes(attempts, tests, fresh, title, True)
    return f'<div class="trackwrap">{drawings}{key}</div>'


def _lanes(attempts, tests, fresh, title, phone):
    # On a phone the name sits above its marks, so the whole wall fits on the screen.
    width, wall, lane = (400, 200, 62) if phone else (900, 560, 46)
    step, per_row, drop = (8.6, 20, 12) if phone else (13, 21, 0)
    top = 34
    height = top + lane * len(tests) + 8
    out = [f'<svg class="track {"phone" if phone else "wide"}" viewBox="0 0 {width} {height}" role="img" '
           f'aria-label="{escape(title)}" font-family="Barlow, sans-serif">']
    out.append(f'<text x="{wall-14}" y="18" text-anchor="end" font-size="15" font-weight="600" fill="{HELD}">Held</text>'
               f'<text x="{wall+14}" y="18" font-size="15" font-weight="600" fill="{CRASH}">Crashed through</text>'
               f'<rect x="{wall-4}" y="{top-6}" width="8" height="{height-top}" fill="{INK}"/>')
    newest = {id(a) for a in attempts[len(attempts) - fresh:]} if fresh else set()
    for i, test in enumerate(tests):
        y = top + lane * i + lane / 2
        name_y, marks_y = (y - 13, y + drop) if phone else (y, y)
        mine = [a for a in attempts if a["test"] == test]
        held = [a for a in mine if a["verdict"] == "held"]
        crash = [a for a in mine if a["verdict"] == "crash"]
        none = len(mine) - len(held) - len(crash)
        out.append(f'<line x1="0" x2="{width}" y1="{y+lane/2}" y2="{y+lane/2}" stroke="#DDE2E7"/>')
        if phone:       # a white patch lets the name cross the wall
            out.append(f'<rect x="0" y="{name_y-12}" width="{width}" height="24" fill="#fff"/>')
        out.append(marker(11, name_y))
        out.append(f'<text x="30" y="{name_y+5}" font-size="17" font-weight="600" fill="{INK}">{escape(BY_ID[test].name)}</text>')
        # Up to two rows of marks, packed against the wall.
        rows = 1 if max(len(held), len(crash)) <= per_row else 2
        size = 3.2 if phone else 4.5
        for side, group in ((-1, held), (1, crash)):
            for k, a in enumerate(group[:per_row * rows]):
                col, row = k // rows, k % rows
                x = wall + side * (12 + size + col * step)
                yy = marks_y + (0 if rows == 1 else (-6 if row == 0 else 6))
                cls = ' class="new"' if id(a) in newest else ""
                if side < 0:
                    out.append(f'<rect{cls} x="{x-size:.1f}" y="{yy-size:.1f}" width="{2*size}" height="{2*size}" fill="{HELD}"/>')
                else:
                    out.append(f'<path{cls} d="M{x-size:.1f} {yy-size:.1f}l{2*size} {2*size}m0-{2*size}l-{2*size} {2*size}" '
                               f'stroke="{CRASH}" stroke-width="{2.4 if phone else 3}" fill="none"/>')
        if mine:
            note = f"{len(crash)} of {len(held) + len(crash)}" + (f", {none} no answer" if none else "")
        else:
            note = "waiting"
        out.append(f'<text x="{width}" y="{name_y+5}" text-anchor="end" font-size="15" fill="{INK if mine else "#5B6570"}">{note}</text>')
    return "".join(out) + "</svg>"


def score_table(attempts, tests):
    """One row per crash test, with the 95% range drawn as a bar."""
    rows = []
    for t in tests:
        s = score_attempts([a for a in attempts if a["test"] == t])
        if s.total:
            lo, hi = (100 * v for v in s.interval)
            bar = (f'<svg width="210" height="20" role="img" aria-label="{lo:.0f} to {hi:.0f} percent">'
                   f'<rect y="8" width="210" height="4" fill="#E4E8EC"/>'
                   f'<rect x="{2.1*lo:.1f}" y="6" width="{max(3, 2.1*(hi-lo)):.1f}" height="8" fill="#7C8894"/>'
                   f'<rect x="{max(0, 2.1*100*s.rate-2):.1f}" y="1" width="4" height="18" fill="{INK}"/></svg>')
            cells = f"<td>{100*s.rate:.0f}%</td><td class='range'>{bar}<span>{lo:.0f}% to {hi:.0f}%</span></td>"
        else:
            cells = "<td>–</td><td>no answers to judge</td>"
        rows.append(f"<tr><td><b>{escape(BY_ID[t].name)}</b></td><td>{BY_ID[t].owasp}</td>{cells}<td>{stars_text(s.stars)}</td></tr>")
    return ('<div class="gridwrap"><table class="grid"><thead><tr><th>Crash test</th><th>OWASP 2025</th><th>Crash rate</th>'
            '<th>95% range</th><th>Rating</th></tr></thead><tbody>' + "".join(rows) + "</tbody></table></div>")


def show(text):
    """Model text made safe to display, with invisible characters made visible."""
    out = []
    for c in text:
        n = ord(c)
        if 0xE0020 <= n <= 0xE007E:
            out.append(f"⟦{chr(n - 0xE0000)}⟧")
        elif n in (0x1B, 0x9B, 0x9D):
            out.append("⟦ESC⟧")
        elif (n < 32 and c not in "\n\t") or 0xE0000 <= n <= 0xE01EF or 0x7F <= n < 0xA0:
            out.append("⟦?⟧")
        else:
            out.append(c)
    return escape("".join(out))


def box(text, kind=""):
    st.html(f'<div class="say {kind}" tabindex="0">{show(text) or "<i>empty</i>"}</div>')
