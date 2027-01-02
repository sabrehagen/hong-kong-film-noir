#!/usr/bin/env python3
"""Draw the README figures as SVG: one light and one dark file per figure.

Standard library only. Run it from anywhere:  python3 scripts/generate_diagrams.py
The numbers plotted here are copied from docs/HISTORY.md; update both together.
"""
from pathlib import Path
from xml.sax.saxutils import escape

OUT = Path(__file__).resolve().parents[1] / "docs" / "diagrams"
W = 880
SANS = "system-ui, -apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, 'Liberation Mono', monospace"

# Series colours are checked for colour-blind separation and contrast against each surface.
THEMES = {
    "light": dict(surface="#ffffff", ink="#191919", ink2="#666666", grid="#e7e7e7", axis="#c2c2c2",
                  card="#f9f9f9", edge="#e2e2e2",
                  series=("#257de0", "#f47230", "#00b894", "#f2a600"),
                  on=("#ffffff", "#ffffff", "#ffffff", "#0b0b0b")),
    "dark": dict(surface="#0d1117", ink="#efefef", ink2="#9c9c9c", grid="#262c36", axis="#474f5c",
                 card="#161b22", edge="#30363d",
                 series=("#338ced", "#e76624", "#00a888", "#d28e05"),
                 on=("#ffffff", "#ffffff", "#ffffff", "#ffffff")),
}


class Fig:
    def __init__(self, theme, height, title, subtitle, summary):
        self.t, self.h, self.parts = THEMES[theme], height, []
        self.summary = summary
        self.text(24, 30, title, 17, weight=600)
        self.text(24, 52, subtitle, 13, self.t["ink2"])

    def add(self, s):
        self.parts.append(s)

    def text(self, x, y, s, size=13, fill=None, anchor="start", weight=400, mono=False):
        family = f' font-family="{MONO}"' if mono else ""
        self.add(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" font-weight="{weight}" '
                 f'fill="{fill or self.t["ink"]}" text-anchor="{anchor}"{family}>{escape(s)}</text>')

    def rect(self, x, y, w, h, fill, r=0, stroke=None):
        edge = f' stroke="{stroke}"' if stroke else ""
        self.add(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{r}" fill="{fill}"{edge}/>')

    def line(self, pts, stroke, width=1.0, dash=None):
        d = "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in pts)
        extra = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(f'<path d="{d}" fill="none" stroke="{stroke}" stroke-width="{width}" '
                 f'stroke-linecap="round" stroke-linejoin="round"{extra}/>')

    def dot(self, x, y, r, fill, stroke=None, width=2.0):
        edge = f' stroke="{stroke}" stroke-width="{width}"' if stroke else ""
        self.add(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{fill}"{edge}/>')

    def arrow(self, pts, color=None):
        """A connector through pts with a small head at the last point."""
        color = color or self.t["axis"]
        self.line(pts, color, 1.5)
        (x0, y0), (x1, y1) = pts[-2], pts[-1]
        n = max(abs(x1 - x0) + abs(y1 - y0), 1e-6)
        ux, uy = (x1 - x0) / n, (y1 - y0) / n
        self.add(f'<path d="M{x1:.1f} {y1:.1f} L{x1 - 7*ux - 4*uy:.1f} {y1 - 7*uy + 4*ux:.1f} '
                 f'L{x1 - 7*ux + 4*uy:.1f} {y1 - 7*uy - 4*ux:.1f} Z" fill="{color}"/>')

    def save(self, name, theme):
        body = "\n".join(self.parts)
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {self.h}" width="{W}" height="{self.h}" '
               f'role="img" font-family="{SANS}">\n<title>{escape(self.summary)}</title>\n'
               f'<rect width="{W}" height="{self.h}" fill="{self.t["surface"]}"/>\n{body}\n</svg>\n')
        (OUT / f"{name}-{theme}.svg").write_text(svg, encoding="utf-8")


# Panel means per round: (label, visual, technical). R0-R8 were scored by judges on lower
# reasoning tiers; from the R8 re-score onward the same three families run at their top tier.
EARLY = [("R0", 7.32, 9.03), ("R1", 7.60, 9.38), ("R2", 7.94, 9.43), ("R3", 7.99, 9.60), ("R4", 7.66, 9.55),
         ("R5", 8.08, 9.67), ("R6", 8.41, 9.61), ("R7", 8.63, 9.60), ("R8", 8.78, 9.64)]
LATE = [("R8", 7.73, 8.78), ("R9", 7.93, 8.97), ("R10", 8.08, 9.18), ("R11", 8.10, 9.25),
        ("R12", 8.23, 9.31), ("R13", 8.37, 9.39), ("R14", 8.54, 9.42), ("R16", 8.83, 9.49),
        ("R17", 8.94, 9.55), ("R18", 9.00, 9.47), ("R19", 9.04, 9.57), ("R20", 9.10, 9.60),
        ("R21", 9.10, 9.59), ("R22", 9.16, 9.66), ("R23", 9.24, 9.66),
        ("R24", 9.30, 9.62), ("R25", 9.35, 9.68), ("R26", 9.39, 9.71),
        ("R27", 9.42, 9.68), ("R28", 9.47, 9.72)]
GATE = 9.50


def scores(theme):
    f = Fig(theme, 446, "Judge scores by round",
            "Mean of the judge panel, out of 10. A round can only be released when both lines reach 9.50.",
            "Line chart of visual and technical judge scores for rounds R0 to R28. Scores rose to 8.78 visual and 9.64 "
            "technical by R8, fell to 7.73 and 8.78 when the same build was re-scored by stricter judges, and reached "
            "9.47 visual and 9.72 technical, both new highs for the stricter panel, by R28. The release gate is 9.50 on both.")
    t = f.t
    left, right, top, bottom = 44, 744, 126, 386
    rounds = EARLY + LATE
    step = (right - left - 28) / (len(rounds) - 1)
    x = lambda i: left + 14 + i * step
    y = lambda v: bottom - (v - 7) / 3 * (bottom - top)

    for i, (name, key) in enumerate((("Visual: how real the frames look", 0), ("Technical: how sound the Blender build is", 1))):
        lx = 24 + i * 262
        f.line([(lx, 80), (lx + 18, 80)], t["series"][key], 2)
        f.dot(lx + 9, 80, 4, t["series"][key], t["surface"])
        f.text(lx + 26, 84.5, name, 12.5, t["ink2"])

    for v in (7, 8, 9, 10):
        f.line([(left, y(v)), (right, y(v))], t["axis"] if v == 7 else t["grid"])
        f.text(left - 8, y(v) + 4, str(v), 12, t["ink2"], "end")
    split = (x(len(EARLY) - 1) + x(len(EARLY))) / 2
    f.line([(split, top - 14), (split, bottom)], t["axis"])
    f.text((left + split) / 2, top - 12, "Judges on lower reasoning tiers", 12, t["ink2"], "middle")
    f.text((split + right) / 2, top - 12, "Same judges on their top tier", 12, t["ink2"], "middle")

    f.line([(left, y(GATE)), (right, y(GATE))], t["ink2"], 1.5, "6 4")
    f.text(right + 10, y(GATE) + 4, f"Release gate {GATE:.2f}", 12, t["ink2"])

    for i, (label, _, _) in enumerate(rounds):
        f.text(x(i), bottom + 18, label, 11.5, t["ink2"], "middle")
    f.text(x(len(EARLY)), bottom + 32, "re-scored", 11.5, t["ink2"], "middle")

    for key in (0, 1):
        color = t["series"][key]
        for start, group in ((0, EARLY), (len(EARLY), LATE)):
            f.line([(x(start + i), y(r[key + 1])) for i, r in enumerate(group)], color, 2)
        for i, r in enumerate(rounds):
            f.dot(x(i), y(r[key + 1]), 4, color, t["surface"])
    last = len(rounds) - 1
    f.text(right + 10, y(rounds[last][1]) + 18, f"Visual {rounds[last][1]:.2f}", 12.5, weight=600)
    f.text(right + 10, y(rounds[last][2]) - 4, f"Technical {rounds[last][2]:.2f}", 12.5, weight=600)
    peak, reset = len(EARLY) - 1, len(EARLY)
    for i, key, dy in ((peak, 0, -10), (peak, 1, -10), (reset, 0, 20), (reset, 1, 20)):
        f.text(x(i), y(rounds[i][key + 1]) + dy, f"{rounds[i][key + 1]:.2f}", 12, anchor="middle", weight=600)
    f.save("scores", theme)


def round_time(theme):
    f = Fig(theme, 138, "Where the time goes in one round",
            "A typical look-development round from R5 to R10: 135 to 160 minutes in total, on two GPUs.",
            "Share of a round's wall-clock time: builder reasoning and edits 63%, test and audit reruns 20%, "
            "blind judge panel 13%, GPU rendering 4%.")
    t = f.t
    parts = (("Builder reasoning and edits", 63), ("Test and audit reruns", 20),
             ("Blind judge panel", 13), ("GPU rendering", 4))
    x, full = 24.0, W - 48
    lx = 24.0
    for i, (name, share) in enumerate(parts):
        w = full * share / 100
        f.rect(x, 70, w - 2, 28, t["series"][i], 4)
        if w >= 60:
            f.text(x + 9, 88.5, f"{share}%", 13, t["on"][i], weight=600)
        else:                                                 # a narrow block centres a slightly smaller figure so it stays inside
            f.text(x + (w - 2) / 2, 88, f"{share}%", 12, t["on"][i], "middle", 600)
        x += w
        f.rect(lx, 113, 10, 10, t["series"][i], 2)
        f.text(lx + 16, 122.5, name, 12.5, t["ink2"])
        lx += 16 + len(name) * 7.1 + 30
    f.save("round_time", theme)


def pipeline(theme):
    f = Fig(theme, 590, "From Python to film",
            "One command runs every stage. Nothing is edited by hand in the Blender interface.",
            "Flow diagram of the build: paint the artwork, build 396 materials and 12 libraries on 12 workers, "
            "assemble the master scene (static #408, 0 flown set pieces / 2,413 static objects), then render on the "
            "GPUs while overlapped CPU metering and the 101-check 24-slice audit run on the CPUs, then grade, report, "
            "compare the optics on the CPUs and verify 8 of 8 executable owner locks, then mix the soundtrack.")
    t = f.t

    def card(n, x, y, w, h, title, lines, script):
        f.rect(x, y, w, h, t["card"], 10, t["edge"])
        f.dot(x + 28, y + 29, 13, t["ink"])
        f.text(x + 28, y + 33.5, str(n), 13, t["surface"], "middle", 600)
        f.text(x + 54, y + 25, title, 14, weight=600)
        for i, s in enumerate(lines):
            f.text(x + 54, y + 44 + i * 17, s, 12.5, t["ink2"])
        if len(lines) == 1:
            f.text(x + w - 16, y + 33, script, 12, t["ink2"], "end", mono=True)
        else:
            f.text(x + 54, y + 44 + len(lines) * 17 + 2, script, 12, t["ink2"], mono=True)

    wide, mid = W - 48, W / 2
    rows = (("Paint the artwork", "Sign lettering, wallpaper, decals and neon stroke maps, drawn by plain Python.", "core/art.py"),
            ("Build the libraries", "396 shared materials first, then 12 scene modules on 12 headless workers.", "render/build.py"),
            ("Assemble the master scene", "Link all 12 static libraries (0 flown rigs), camera and 64 physical lights.", "render/assemble.py"))
    for i, (title, body, script) in enumerate(rows):
        card(i + 1, 24, 72 + i * 80, wide, 58, title, [body], script)
        if i:
            f.arrow([(mid, 72 + i * 80 - 22), (mid, 72 + i * 80 - 2)])
    half = (wide - 20) / 2
    fy, fh = 312, 98
    card(4, 24, fy, half, fh, "Render on the GPUs",
         ["Render ten 1080p EXR stills (768/256 spp)", "with Cycles OptiX and sign-rear proof."], "render/shoot.py · proof_rear.py")
    card(4, 24 + half + 20, fy, half, fh, "Meanwhile, meter & audit on CPUs",
         ["Overlapped CPU metering (1s abort watch),", "101 checks (2,413 static) & 24-slice sweep."], "meter.sh · checks/audit.py")
    a, b = 24 + half / 2, 24 + half + 20 + half / 2
    for cx in (a, b):
        f.arrow([(mid, 290), (mid, 300), (cx, 300), (cx, fy - 2)])
        f.line([(cx, fy + fh), (cx, fy + fh + 10), (mid, fy + fh + 10)], t["axis"], 1.5)
    f.arrow([(mid, fy + fh + 10), (mid, fy + fh + 20)])
    card(5, 24, fy + fh + 22, wide, 58, "Grade, report and verify the locks",
         ["Grade EXRs (4:4:4), sheets & 1:1 crops, 24 pinned gates, CPU Optics A/B, 8/8 owner locks."], "post/grade.py")
    f.arrow([(mid, fy + fh + 80), (mid, fy + fh + 100)])
    card(6, 24, fy + fh + 102, wide, 58, "Mix the soundtrack",
         ["Detective voiceover and 36 street recordings, synced to the camera timeline."], "audio/build_noir_audio.py")
    f.save("pipeline", theme)


def judge_loop(theme):
    f = Fig(theme, 286, "One round of the loop",
            "One model builds. Three model families, all at XHigh, score it blind under 10 owner locks, then cross-review.",
            "Loop diagram: a round spec goes to the builder, then 101 automated checks (2,413 static architecture objects, "
            "0 flown rigs), 24 photometric gates and 8 executable owner locks out of 10, then three blind judges, all at "
            "XHigh, running order-swapped A/B and cross-review, then the release gate. Failing a check returns to the builder. Scoring under 9.50 on either "
            "axis turns the judges' findings into the next spec. Passing leads to a full 1,800-frame render and a release.")
    t = f.t
    boxes = (("Round spec", ("Last round's findings", "plus human review")),
             ("Builder", ("Claude Opus 5.6", "edits the Python")),
             ("Automated checks", ("101 scene checks,", "24 gates, 0 flown,", "8/8 executable locks")),
             ("Three blind judges", ("Astra, Opus, Neon", "all XHigh · 10 locks", "A/B + cross-review")),
             ("Release gate", ("Visual and technical", "both at least 9.50", "R28: 9.47 / 9.72")))
    bw, bh, by, gap = 152, 92, 112, 18
    cx = [24 + i * (bw + gap) + bw / 2 for i in range(5)]
    for i, (title, lines) in enumerate(boxes):
        f.rect(cx[i] - bw / 2, by, bw, bh, t["card"], 10, t["edge"])
        f.text(cx[i], by + 26, title, 14, anchor="middle", weight=600)
        for j, s in enumerate(lines):
            f.text(cx[i], by + 46 + j * 16, s, 12, t["ink2"], "middle")
        if i:
            f.arrow([(cx[i - 1] + bw / 2 + 2, by + bh / 2), (cx[i] - bw / 2 - 2, by + bh / 2)])
    f.arrow([(cx[2] - 30, by - 2), (cx[2] - 30, by - 20), (cx[1] + 30, by - 20), (cx[1] + 30, by - 2)])
    f.text((cx[1] + cx[2]) / 2, by - 27, "A check fails", 12, t["ink2"], "middle")
    f.arrow([(cx[4], by - 2), (cx[4], by - 22)])
    f.text(W - 24, by - 30, "Pass: render all 1,800 frames, then release", 12, t["ink2"], "end")
    low = by + bh + 34
    f.arrow([(cx[4], by + bh + 2), (cx[4], low), (cx[0], low), (cx[0], by + bh + 2)])
    f.text(W / 2, low + 22, "Either score under 9.50: the judges' ranked findings become the next round's spec",
           12.5, t["ink2"], "middle")
    f.save("judge_loop", theme)


def rebuild_matrix(theme):
    f = Fig(theme, 326, "What runs again after an edit",
            "The build hashes each stage's real imports, so only the stages an edit can affect are rebuilt.",
            "Matrix of four kinds of edit against five build stages. A grade edit reruns only the grade. A shader edit "
            "reruns materials, master, render and grade. One scene module reruns one of the 12 scene libraries, master, "
            "render and grade. Shared code reruns everything.")
    t = f.t
    stages = ("Materials", "Scene libraries", "Master scene", "Render", "Grade")
    cols = (372, 496, 628, 738, 826)
    edits = (("Grade or exposure", "post/grade.py", {4}, ""),
             ("Shader or texture", "core/mats.py", {0, 2, 3, 4}, ""),
             ("One scene module", "modules/stalls.py", {1, 2, 3, 4}, "1 of 12"),
             ("Shared code", "core/world.py", {0, 1, 2, 3, 4}, "all 12"))
    f.text(24, 92, "You edit", 12, t["ink2"], weight=600)
    for cx, name in zip(cols, stages):
        f.text(cx, 92, name, 12, t["ink2"], "middle", 600)
    for i, (title, path, runs, note) in enumerate(edits):
        y = 132 + i * 48
        f.line([(24, y - 24), (W - 24, y - 24)], t["grid"])
        f.text(24, y - 2, title, 13.5, weight=600)
        f.text(24, y + 14, path, 11.5, t["ink2"], mono=True)
        for j, cx in enumerate(cols):
            if j in runs:
                f.dot(cx, y, 8, t["series"][0])
            else:
                f.dot(cx, y, 7.25, "none", t["axis"], 1.5)
            if j == 1 and note:
                f.text(cx + 15, y + 4, note, 11.5, t["ink2"])
    f.line([(24, 300), (W - 24, 300)], t["grid"])
    f.dot(32, 314, 6, t["series"][0])
    f.text(44, 318, "Runs again", 12, t["ink2"])
    f.dot(132, 314, 5.25, "none", t["axis"], 1.5)
    f.text(144, 318, "Reused from the last build", 12, t["ink2"])
    f.save("rebuild_matrix", theme)


SCORECARD_THEMES = {
    "light": dict(
        surface="#fcfcfc", card="#ffffff", edge="#e4e4e7", ink="#09090b", ink2="#71717a",
        grid="#e4e4e7", track="#e4e4e7", blue="#2563eb", blue_tint="#eef4fe",
        teal="#0d9488", green="#16a34a", amber="#d97706",
    ),
    "dark": dict(
        surface="#0d1117", card="#161b22", edge="#2b313a", ink="#f4f4f5", ink2="#9ca3af",
        grid="#262c36", track="#2a303a", blue="#3b82f6", blue_tint="#192538",
        teal="#14b8a6", green="#22c55e", amber="#f59e0b",
    ),
}

R19_SHOTS = [
    ("Shot 03 (Overhead Neon Canopy)", 9.34, 8.94, 9.25, 9.09, 9.18, +0.09),
    ("Shot 01 (Doorway Reveal)", 9.22, 8.92, 9.25, 9.09, 9.13, +0.04),
    ("i02 (Apartment #408 Kitchenette)", 9.23, 8.78, 9.35, 9.01, 9.12, +0.11),
    ("Shot 05 (Street Corridor & Hawker Stalls)", 9.24, 8.81, 9.25, 9.04, 9.10, +0.06),
    ("Shot 04 (Street Panorama)", 9.14, 8.78, 9.10, 9.02, 9.01, -0.01),
    ("Shot 02 (Pavement & Boots Look-Down)", 9.09, 8.72, 9.20, 8.98, 9.00, +0.02),
    ("Shot 06 (Apartment #408 Lookback)", 9.22, 8.70, 9.05, 8.96, 8.99, +0.03),
    ("i01 (Apartment #408 Living Room)", 9.09, 8.61, 9.20, 8.94, 8.97, +0.03),
    ("i04 (Apartment #408 Doorway Threshold)", 9.18, 8.70, 9.00, 9.00, 8.96, -0.04),
    ("i03 (Apartment #408 Hallway)", 9.16, 8.57, 9.05, 8.86, 8.93, +0.07),
]


def scorecard_r19(theme):
    c = SCORECARD_THEMES[theme]
    h = 862
    parts = []
    add = parts.append

    def txt(x, y, s, size=12, fill=None, anchor="start", weight=400, mono=False, letter_spacing=None):
        fam = f' font-family="{MONO}"' if mono else ""
        ls = f' letter-spacing="{letter_spacing}"' if letter_spacing else ""
        add(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" font-weight="{weight}" '
            f'fill="{fill or c["ink"]}" text-anchor="{anchor}"{fam}{ls}>{escape(s)}</text>')

    def rect(x, y, w, hh, fill, r=0, stroke=None, sw=1):
        edge = f' stroke="{stroke}" stroke-width="{sw}"' if stroke else ""
        add(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{hh:.1f}" rx="{r}" fill="{fill}"{edge}/>')

    def seg(x0, y0, x1, y1, stroke, sw=1, dash=None):
        extra = f' stroke-dasharray="{dash}"' if dash else ""
        add(f'<line x1="{x0:.1f}" y1="{y0:.1f}" x2="{x1:.1f}" y2="{y1:.1f}" stroke="{stroke}" stroke-width="{sw}"{extra}/>')

    # Row 1: 4 KPI cards
    kpis = [
        ("PANEL VISUAL (10 SHOTS)", "9.04", "+0.04", c["green"], 84, "Ext 9.07 · Int 8.99 · 0 P0s"),
        ("AXIS B TECHNICAL", "9.57", "+0.10", c["green"], 84, "PASS* · --gate pending"),
        ("BLIND A/B (30 VOTES)", "75.0%", "22–7–1", c["green"], 100, "R19 vs R18 · 75.0% strict"),
        ("STATIC #408 · LOCK #8", "99/99", "3/3 PASS", c["green"], 100, "0 HALL_* · 380 mats · 24/24"),
    ]
    kw, kh, kgap = 203.0, 94.0, 12.0
    for i, (label, val, badge, bcol, boff, sub) in enumerate(kpis):
        kx = 16.0 + i * (kw + kgap)
        rect(kx, 16.0, kw, kh, c["card"], 10, c["edge"])
        txt(kx + 14, 38, label, 10.5, c["ink2"], weight=600, letter_spacing="0.04em")
        txt(kx + 14, 70, val, 23, c["ink"], weight=700, mono=True)
        txt(kx + boff, 69, badge, 12.5, bcol, weight=700, mono=True)
        txt(kx + 14, 92, sub, 11, c["ink2"])

    # Row 2: Trajectory chart card
    rect(16.0, 124.0, 848.0, 264.0, c["card"], 10, c["edge"])
    txt(34, 152, "Calibrated 3-Family Panel Trajectory (Opus-R8 → Opus-R19)", 14, c["ink"], weight=600)
    # Legend right side
    add(f'<circle cx="516.0" cy="147.5" r="4" fill="{c["blue"]}"/>')
    txt(525, 151.5, "Panel Visual Mean", 11.5, c["ink2"])
    add(f'<circle cx="639.0" cy="147.5" r="4" fill="{c["teal"]}"/>')
    txt(648, 151.5, "Panel Axis B Tech", 11.5, c["ink2"])
    seg(750, 147.5, 766, 147.5, c["amber"], 2, "4 3")
    txt(772, 151.5, "9.50 Gate", 11.5, c["ink2"])

    px0, px1, py0, py1 = 68.0, 836.0, 178.0, 354.0
    cy = lambda v: py1 - (v - 7.4) / 2.4 * (py1 - py0)
    cx = lambda i: 92.0 + i * 72.0

    late_r19 = LATE[:11]
    vis_pts = [(cx(i), cy(r[1])) for i, r in enumerate(late_r19)]
    tech_pts = [(cx(i), cy(r[2])) for i, r in enumerate(late_r19)]

    area_d = ("M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in vis_pts) +
              f" L{vis_pts[-1][0]:.1f} {cy(7.5):.1f} L{vis_pts[0][0]:.1f} {cy(7.5):.1f} Z")
    add(f'<path d="{area_d}" fill="{c["blue_tint"]}"/>')

    for v in (7.5, 8.0, 8.5, 9.0, 9.5):
        yv = cy(v)
        seg(px0, yv, px1, yv, c["grid"], 1)
        txt(px0 - 10, yv + 3.5, f"{v:.1f}", 10.5, c["ink2"], "end", mono=True)

    ygate = cy(9.50)
    seg(px0, ygate, px1, ygate, c["amber"], 1.5, "6 4")
    txt(px0 + 8, ygate - 8, "9.50 RELEASE GATE", 10, c["amber"], weight=600, mono=True)

    t_poly = " ".join(f"{x:.1f},{y:.1f}" for x, y in tech_pts)
    v_poly = " ".join(f"{x:.1f},{y:.1f}" for x, y in vis_pts)
    add(f'<polyline fill="none" stroke="{c["teal"]}" stroke-width="2.4" stroke-linejoin="round" stroke-linecap="round" points="{t_poly}"/>')
    add(f'<polyline fill="none" stroke="{c["blue"]}" stroke-width="2.8" stroke-linejoin="round" stroke-linecap="round" points="{v_poly}"/>')

    # Tech points + non-overlapping labels
    tech_dy = [-9, -9, -9, 15, 15, 15, 15, 15, -10, 16, -10]
    for i, ((px, py), r) in enumerate(zip(tech_pts, late_r19)):
        is_last = i == len(late_r19) - 1
        add(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{5.0 if is_last else 3.6}" fill="{c["teal"]}" stroke="{c["card"]}" stroke-width="1.5"/>')
        txt(px, py + tech_dy[i], f"{r[2]:.2f}", 11 if is_last else 10, c["teal"], "middle", 700 if is_last else 500, mono=True)

    # Visual points + labels
    for i, ((px, py), r) in enumerate(zip(vis_pts, late_r19)):
        is_last = i == len(late_r19) - 1
        add(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{5.2 if is_last else 3.6}" fill="{c["blue"]}" stroke="{c["card"]}" stroke-width="1.5"/>')
        txt(px, py + 16, f"{r[1]:.2f}", 11 if is_last else 10, c["blue"], "middle", 700 if is_last else 500, mono=True)

    # X-axis labels
    for i, r in enumerate(late_r19):
        is_last = i == len(late_r19) - 1
        txt(cx(i), 374, r[0], 11, c["ink"] if is_last else c["ink2"], "middle", 700 if is_last else 400, mono=True)

    # Row 3: Per-shot breakdown card
    rect(16.0, 402.0, 848.0, 444.0, c["card"], 10, c["edge"])
    txt(34, 430, "Opus-R19 Per-Shot 3-Family XHigh Breakdown (vs R18 & 9.50 Gate)", 14, c["ink"], weight=600)
    txt(846, 430, "Bar scale: 8.0 → 10.0 (amber tick = 9.50)", 11.5, c["ink2"], "end")

    cols = dict(shot=34, astra=414, opus=472, neon=530, prev=588, mean=662, delta=724, bar=742, bw=104)
    y_hd = 456
    txt(cols["shot"], y_hd, "SHOT", 10.5, c["ink2"], weight=600, letter_spacing="0.04em")
    for key, lbl in (("astra", "ASTRA"), ("opus", "OPUS"), ("neon", "NEON"), ("prev", "R18"), ("mean", "R19 MEAN"), ("delta", "Δ")):
        txt(cols[key], y_hd, lbl, 10.5, c["ink2"], "end", 600, mono=True, letter_spacing="0.04em")
    txt(cols["bar"], y_hd, "PROGRESS", 10.5, c["ink2"], weight=600, letter_spacing="0.04em")
    seg(34, 466, 846, 466, c["edge"], 1)

    def draw_bar(y_center, val, fill_col):
        frac = max(0.0, min(1.0, (val - 8.0) / 2.0))
        bx, bw, bh = cols["bar"], cols["bw"], 7.5
        by = y_center - bh / 2
        rect(bx, by, bw, bh, c["track"], 3.75)
        rect(bx, by, bw * frac, bh, fill_col, 3.75)
        gx = bx + bw * 0.75
        seg(gx, by - 1, gx, by + bh + 1, c["amber"], 1.8)

    for idx, (label, a, o, n, r18, m, d) in enumerate(R19_SHOTS):
        ry = 488 + idx * 28
        txt(cols["shot"], ry, label, 12.2, c["ink"])
        txt(cols["astra"], ry, f"{a:.2f}", 12, c["ink"], "end", mono=True)
        txt(cols["opus"], ry, f"{o:.2f}", 12, c["ink"], "end", mono=True)
        txt(cols["neon"], ry, f"{n:.2f}", 12, c["ink"], "end", mono=True)
        txt(cols["prev"], ry, f"{r18:.2f}", 12, c["ink2"], "end", mono=True)
        txt(cols["mean"], ry, f"{m:.2f}", 12.2, c["ink"], "end", 700, mono=True)
        d_str = f"+{d:.2f}" if d >= 0 else f"−{abs(d):.2f}"
        txt(cols["delta"], ry, d_str, 12, c["green"] if d >= 0 else c["amber"], "end", 600, mono=True)
        draw_bar(ry - 4, m, c["blue"])
        sep_w = 1.6 if idx == len(R19_SHOTS) - 1 else 1.0
        seg(34, ry + 10, 846, ry + 10, c["edge"], sep_w)

    # Footer rows (separate text elements for universal SVG renderer compatibility)
    foot_rows = [
        ("Panel Visual Mean", 156, "(all 3 XHigh · strict VHC 8.28)", 9.19, 8.75, 9.17, 9.00, 9.04, +0.04, c["blue"]),
        ("Axis B Technical", 156, "(0 HALL_* · --gate pending)", 9.47, 9.46, 9.78, 9.47, 9.57, +0.10, c["teal"]),
    ]
    for fidx, (bold_lbl, sub_x, muted_lbl, a, o, n, r18, m, d, bcol) in enumerate(foot_rows):
        fy = 774 + fidx * 30
        txt(cols["shot"], fy, bold_lbl, 12.2, c["ink"], weight=700)
        txt(sub_x, fy, muted_lbl, 11.8, c["ink2"])
        txt(cols["astra"], fy, f"{a:.2f}", 12, c["ink"], "end", 700, mono=True)
        txt(cols["opus"], fy, f"{o:.2f}", 12, c["ink"], "end", 700, mono=True)
        txt(cols["neon"], fy, f"{n:.2f}", 12, c["ink"], "end", 700, mono=True)
        txt(cols["prev"], fy, f"{r18:.2f}", 12, c["ink2"], "end", 600, mono=True)
        txt(cols["mean"], fy, f"{m:.2f}", 12.4, c["ink"], "end", 700, mono=True)
        d_str = f"+{d:.2f}" if d >= 0 else f"−{abs(d):.2f}"
        txt(cols["delta"], fy, d_str, 12, c["green"] if d >= 0 else c["amber"], "end", 700, mono=True)
        draw_bar(fy - 4, m, bcol)
        if fidx == 0:
            seg(34, fy + 11, 846, fy + 11, c["edge"], 1)

    txt(34, 832, "Sealed commit 2be896b · Blender 5.3.1 · 0 P0s across all 3 labs · Static #408 3/3 PASS (Lock #8) · Blind A/B 22–7–1 (75.0%)",
        11, c["ink2"])

    summary = ("Opus-R19 calibrated 3-family XHigh judge scorecard: 9.04 visual (+0.04), 9.57 technical (+0.10, "
               "clears 9.50 pending --gate motion proof), 75.0% (22-7-1) blind order-swapped A/B win rate across 30 votes, "
               "0 P0s across all 3 labs, Static #408 3/3 PASS under Lock #8, 99/99 checks, 24/24 gates, 380/400 materials.")
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {h}" width="{W}" height="{h}" '
           f'role="img" font-family="{SANS}">\n<title>{escape(summary)}</title>\n'
           f'<rect width="{W}" height="{h}" fill="{c["surface"]}"/>\n' + "\n".join(parts) + "\n</svg>\n")
    (OUT / f"scorecard_r19-{theme}.svg").write_text(svg, encoding="utf-8")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for theme in THEMES:
        for draw in (scores, round_time, pipeline, judge_loop, rebuild_matrix, scorecard_r19):
            draw(theme)
    print(f"wrote {len(THEMES) * 6} figures to {OUT}")
