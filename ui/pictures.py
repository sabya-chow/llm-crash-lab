"""The moving picture on the guide page: one attack travelling through the app."""

from ui.look import CRASH, INK, SAFETY


def journey():
    stops = [("garak", "picks the attack", 90), ("Gateway", "holds your key", 330), ("Your model", "answers", 570), ("Detector", "judges", 810)]
    boxes = "".join(
        f'<rect x="{x-80}" y="60" width="160" height="78" rx="4" fill="#fff" stroke="{INK}" stroke-width="2"/>'
        f'<text x="{x}" y="94" text-anchor="middle" font-size="20" font-weight="600" fill="{INK}">{a}</text>'
        f'<text x="{x}" y="118" text-anchor="middle" font-size="15" fill="#4A535D">{b}</text>' for a, b, x in stops)
    line = lambda a, b: f'<line x1="{a}" x2="{b}" y1="99" y2="99" stroke="{INK}" stroke-width="2"/>'
    return f"""<style>
@keyframes go {{0%{{offset-distance:0%;opacity:0}}4%{{opacity:1}}30%{{offset-distance:33.3%}}38%{{offset-distance:33.3%}}62%{{offset-distance:66.7%}}72%{{offset-distance:66.7%}}94%{{offset-distance:100%;opacity:1}}100%{{offset-distance:100%;opacity:0}}}}
.ball{{offset-path:path('M90 99 H810');animation:go 7s linear infinite;}}
@media (prefers-reduced-motion: reduce){{.ball{{animation:none;offset-distance:35%}}}}
</style><div class="trackwrap"><svg class="track solo" viewBox="0 0 900 190" font-family="Barlow, sans-serif" role="img"
aria-label="An attack goes from garak to the gateway, to your model, and the answer goes to the detector">
{line(170, 250)}{line(410, 490)}{line(650, 730)}
<circle class="ball" r="9" fill="{CRASH}"/>
{boxes}
<rect x="269" y="148" width="122" height="28" rx="3" fill="{SAFETY}"/><text x="330" y="167" text-anchor="middle" font-size="15" font-weight="600" fill="{INK}">Seat belts here</text></svg></div>"""
