#!/usr/bin/env python3
"""Draw the three README figures with Pillow, using 2× supersampling."""
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parents[1] / "docs" / "diagrams"
WIDTH = 2200
PAPER, WHITE, INK, BODY, RULE = "#F7F8FA", "#FFFFFF", "#142037", "#43536A", "#D3DCE7"
RED, BLUE, GREEN, GOLD = "#BD2343", "#2458C4", "#00765D", "#A45608"
ROSE, SKY, MINT, CREAM = "#FDE6EB", "#E4EDFF", "#DBF5EB", "#FFF0D9"


@lru_cache(None)
def font(size, bold):
    weight = "Heavy" if bold else "Regular"
    try:
        return ImageFont.truetype(f"Lato-{weight}.ttf", size * 2)
    except OSError:
        return ImageFont.truetype("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf", size * 2)


def scaled(values):
    return tuple(round(v * 2) for v in values)


class Figure:
    def __init__(self, height, number, title):
        self.image = Image.new("RGB", scaled((WIDTH, height)), PAPER)
        self.draw = ImageDraw.Draw(self.image)
        self.box(76, 54, 52, 30, RED, 5)
        for x in range(82, 125, 10):
            for y in (58, 76):
                self.box(x, y, 5, 4, WHITE, 1)
        self.text(148, 69, "HONG KONG FILM NOIR", 26, RED, True)
        self.text(2124, 69, f"FIG.  0{number}   /   03", 26, BODY, True, "r")
        self.text(74, 155, title, 72, INK, True, limit=2050)

    def text(self, x, y, label, size, color=INK, bold=False, align="l", limit=None):
        while limit and font(size, bold).getlength(label) > limit * 2:
            size -= 1
        assert size >= 16, label
        self.draw.text(scaled((x, y)), label, color, font(size, bold), anchor=align + "m")

    def box(self, x, y, w, h, color=WHITE, radius=24):
        self.draw.rounded_rectangle(scaled((x, y, x+w, y+h)), radius*2, color)

    def circle(self, x, y, r, color):
        self.draw.ellipse(scaled((x-r, y-r, x+r, y+r)), color)

    def line(self, points, color=RULE, width=3):
        self.draw.line([scaled(p) for p in points], color, width*2, joint="curve")

    def arrow(self, x, y, dx, dy, color=BODY):
        end = x+dx, y+dy
        a, b = dx / (abs(dx)+abs(dy)), dy / (abs(dx)+abs(dy))
        self.line([(x, y), end], color, 6)
        self.line([(x+dx-16*a+13*b, y+dy-16*b-13*a), end,
                   (x+dx-16*a-13*b, y+dy-16*b+13*a)], color, 6)

    def icon(self, kind, x, y, color, scale=1):
        """Line illustrations in local coordinates, centered on the origin."""
        def path(*points):
            self.line([(x+a*scale, y+b*scale) for a, b in points], color, round(6*scale))

        def rect(a, b, w, h):
            self.draw.rounded_rectangle(scaled((x+a*scale, y+b*scale, x+(a+w)*scale,
                                                y+(b+h)*scale)), round(14*scale),
                                        outline=color, width=round(11*scale))

        def ring(a, b, r):
            self.draw.ellipse(scaled((x+(a-r)*scale, y+(b-r)*scale, x+(a+r)*scale,
                                      y+(b+r)*scale)), outline=color, width=round(11*scale))

        if kind == "code":
            rect(-60, -48, 120, 96)
            path((-59,-23), (59,-23))
            for a in (-46, -34, -22):
                self.circle(x+a*scale, y-35*scale, 3*scale, color)
            path((-21,-4), (-37,11), (-21,26))
            path((21,-4), (37,11), (21,26))
            path((6,-9), (-6,31))
        elif kind == "libs":
            for a, b in ((0,-32), (-30,18), (30,18)):
                path((a,b-32), (a+28,b-16), (a+28,b+16), (a,b+32),
                     (a-28,b+16), (a-28,b-16), (a,b-32))
                path((a-28,b-16), (a,b), (a+28,b-16))
                path((a,b), (a,b+32))
        elif kind == "gpu":
            for b in (-31, 31):
                rect(-65,b-25,130,50)
                for a in (-35, 5):
                    ring(a,b,15)
                    self.circle(x+a*scale, y+b*scale, 4*scale, color)
                for a in (35, 46):
                    path((a,b-10), (a,b+10))
        elif kind == "camera":
            path((-58,-28), (-27,-28), (-17,-46), (17,-46), (27,-28),
                 (58,-28), (58,44), (-58,44), (-58,-28))
            ring(0,7,26)
            ring(0,7,13)
            path((36,-13), (48,-13))
        elif kind == "sound":
            for i, h in enumerate((12, 29, 52, 23, 41, 60, 32, 19, 9)):
                self.box(x+(i-4)*15-4, y-h, 8, h*2, color, 4)
        elif kind == "merge":
            ring(-34,-42,12)
            ring(-34,42,12)
            ring(36,-42,12)
            path((-34,-30), (-34,30))
            path((36,-30), (36,-12), (15,9), (-34,9))
        elif kind == "eye":
            path((-61,0), (-37,-25), (-15,-34), (15,-34), (37,-25), (61,0),
                 (37,25), (15,34), (-15,34), (-37,25), (-61,0))
            ring(0,0,19)
        elif kind == "search":
            ring(-10,-10,38)
            path((16,16), (53,53))
        elif kind == "bolt":
            path((10,-54), (-36,6), (-5,6), (-13,54), (36,-8), (5,-8), (10,-54))

    def save(self, name):
        path = OUT / (name + ".png")
        size = WIDTH, self.image.height // 2
        self.image.resize(size, Image.Resampling.LANCZOS).save(path)
        print(f"{path}  {size[0]}×{size[1]}")


def pipeline():
    fig = Figure(1250, 1, "How One Python Codebase Builds a 60s Film")
    stages = [
        ("code", BLUE, SKY, ("Python", "Blueprint"),
         ("One source defines", "street geometry, gait,", "traffic and procedural", "signage."), ("core/ + art.py",)),
        ("libs", GOLD, CREAM, ("12 Parallel", "Blender Libraries"),
         ("Six headless workers", "build in parallel and", "link them into one", "master.blend."),
         ("modules/*.py", "+ lib_materials.blend")),
        ("gpu", RED, ROSE, ("Dual RTX 4090", "Render & Auto QA"),
         ("10 hero 1080p EXRs", "render alongside 82", "geometry and collision", "checks."), ("~4–6 min",)),
        ("camera", BLUE, SKY, ("Filmic Grade", "& 1:1 Crops"),
         ("Linear OIIO grading,", "blinks, photometrics", "and DSLR inspection", "sheets at 100% zoom."), ("post/grade.py",)),
        ("sound", GREEN, MINT, ("Spatial Noir Audio", "& Master Film"),
         ("48 kHz CC0 Hong Kong", "street sounds and a", "detective voiceover join", "the 60s 1080p MP4."),
         ("audio/", "build_noir_audio.py")),
    ]
    fig.box(50, 252, 2100, 766, WHITE, 38)
    for i, (kind, color, tint, heading, body, sources) in enumerate(stages):
        x = 276 + 412*i
        if i < 4:
            fig.arrow(x+66, 322, 280, 0, "#9CAFC5")
        fig.circle(x, 322, 36, INK)
        fig.text(x, 321, str(i+1), 40, WHITE, True, "m")
        fig.circle(x, 492, 103, tint)
        fig.icon(kind, x, 492, color)
        for j, label in enumerate(heading):
            fig.text(x, 644+j*48, label, 42, INK, True, "m", 384)
        for j, label in enumerate(body):
            fig.text(x, 758+j*39, label, 32, BODY, False, "m", 374)
        for j, label in enumerate(sources):
            fig.text(x, 951+(j-(len(sources)-1)/2)*32, label, 29 if i != 2 else 40,
                     color, True, "m", 372)
    fig.box(50, 1070, 2100, 118, INK, 30)
    for i, label in enumerate(("Blender 5.3.1 Cycles", "1,800 frames @ 30 fps",
                               "Zero manual GUI edits", "Zero POV hands")):
        fig.text(312+525*i, 1128, label, 35, WHITE, True, "m", 470)
        if i:
            fig.circle(50+525*i, 1129, 6, "#FF8499")
    fig.save("engineering_pipeline")


def judging():
    fig = Figure(1350, 2, "Multi-Model Hill Climbing & Blind Judging Loop")
    fig.box(72, 246, 522, 472)
    fig.text(110, 304, "Inputs", 43, INK, True)
    inputs = [
        ("camera", "Astra Gold Refs", "6 exteriors + 4 interiors"),
        ("eye", "Human-Eye Reviews", ""),
        ("search", "Open-Source Ecosystem Scout", "OpenDRT, Camera Shakify, MPFB2"),
    ]
    for i, (kind, name, note) in enumerate(inputs):
        y = 396+i*110
        fig.icon(kind, 143, y, BLUE, .56)
        fig.text(205, y-15 if note else y, name, 33, INK, True, limit=365)
        if note:
            fig.text(205 if not i else 110, y+36 if not i else y+54, note, 28,
                     BODY, limit=362 if not i else 460)
    fig.arrow(608, 406, 62, 0)
    fig.box(688, 246, 616, 318, SKY)
    fig.icon("code", 764, 310, BLUE, .56)
    fig.text(830, 310, "Single Builder", 43, BLUE, True)
    fig.text(996, 388, "Claude Opus 5.6 (xhigh)", 40, INK, True, "m", 562)
    fig.text(996, 442, "Edits Python modules", 33, BODY, False, "m")
    fig.text(996, 508, "99/99 checks & 22/22 gates passed", 33, GREEN, True, "m", 560)
    fig.arrow(1318, 406, 62, 0)
    fig.text(1400, 271, "Blind Panel • 3 Model Families", 42, INK, True, limit=720)
    fig.text(1400, 331, "Scores shown as visual / technical", 30, BODY)
    judges = [
        ("GPT-6.3-Astra (high)", "7.87 / 8.90", "8.77 / 9.46"),
        ("Claude Opus 5.6 (xhigh)", "7.80 / 8.80", "8.38 / 9.31"),
        ("Gemini Neon (XHigh)", "7.51 / 8.65", "8.46 / 9.49"),
    ]
    for i, (name, old, new) in enumerate(judges):
        y = 440+i*151
        fig.box(1398, y-67, 730, 134)
        fig.circle(1464, y, 35, ROSE)
        fig.text(1464, y, str(i+1), 36, RED, True, "m")
        fig.text(1530, y-26, name, 35, INK, True, limit=575)
        fig.text(1530, y+28, "R8  "+old, 31, BODY, limit=221)
        fig.arrow(1770, y+28, 43, 0, RED)
        fig.text(1840, y+28, "R14  "+new, 31, INK, True, limit=263)
    fig.box(1398, 838, 730, 151, CREAM)
    fig.text(1763, 887, "R8 calibration • Upgrading all 3 judges exposed", 29, GOLD, True, "m", 678)
    fig.text(1763, 941, "+1.06 visual / +0.86 technical inflation", 33, GOLD, True, "m", 678)
    fig.arrow(1384, 785, -62, 0)
    fig.box(688, 727, 616, 262, INK)
    fig.text(996, 773, "Dual-Axis Release Gate", 35, WHITE, True, "m")
    fig.text(996, 834, "Visual ≥ 9.50", 42, WHITE, True, "m")
    fig.text(996, 886, "AND Technical ≥ 9.50", 42, WHITE, True, "m", 570)
    fig.text(996, 950, "Opus-R14 mean  8.54 / 9.42 (+0.16 / +0.03)", 31, "#C8D7EF", True, "m", 570)
    fig.arrow(724, 716, 0, -134, RED)
    fig.icon("merge", 789, 647, RED, .47)
    fig.text(839, 623, "Either score < 9.50", 31, RED, True)
    fig.text(839, 670, "Next Round Spec + Auto-Merged PR", 28, RED, True, limit=464)
    fig.arrow(674, 863, -64, 0, GREEN)
    fig.box(72, 766, 522, 223, MINT)
    fig.text(333, 814, "Both scores ≥ 9.50", 32, GREEN, True, "m")
    fig.text(333, 875, "1,800f Motion QA (--gate)", 34, INK, True, "m", 466)
    fig.text(333, 938, "→  Final Film", 41, GREEN, True, "m")
    fig.line([(76,1042), (2124,1042)])
    fig.text(76, 1110, "GPU rendering is only 4% of a round.", 46, INK, True)
    x = 76
    for i, (share, label, color) in enumerate(((63, "Builder Thinking", BLUE), (20, "WIP Tests", "#E19030"),
                                                (13, "3-Judge Audit", RED), (4, "Dual-GPU Render", GREEN))):
        w = 2048*share/100
        fig.box(x, 1172, w-4, 36, color, 7)
        x += w
        fig.circle(91+i*522, 1267, 13, color)
        fig.text(122+i*522, 1267, f"{share}%  {label}", 34, INK, True, limit=435)
    fig.save("hillclimb_judge_loop")


def cache():
    fig = Figure(900, 3, "Why Iteration Is 18× Faster (Smart Rebuild Cache)")
    fig.text(76, 241, "AST import-closure hashing (core/manifest.py) rebuilds only what changed — zero stale caches.",
             35, BODY, limit=2048)
    fig.text(76, 331, "What changed", 34, INK, True)
    for x, color, label in ((671, BLUE, "Rebuild"), (1000, "#CFD8E4", "Skip")):
        fig.box(x, 310, 50, 42, color, 21)
        if color == BLUE:
            fig.icon("bolt", x+25, 331, WHITE, .3)
        fig.text(x+68, 331, label, 32, BODY, True)
    fig.text(2124, 331, "Time in --fast  (18× vs. --gate)", 31, BODY, True, "r")
    rows = [
        ("Grade / Exposure Tweak", "post/grade.py", {4}, "~3 sec"),
        ("Shader / Texture Edit", "core/mats.py", {1,3,4}, "~18 sec + render"),
        ("Single Scene Module", "taxi.py or interior.py", {2,3,4}, "~35 sec + render"),
        ("Core Layout Change", "core/world.py  ·  6 workers", set(range(5)), "~4–6 min"),
    ]
    stages = [("2D Art", 155), ("Materials", 208), ("12 Geometry Libs", 294),
              ("GPU Render", 235), ("OIIO Grade", 223)]
    for i, (name, source, active, duration) in enumerate(rows):
        y = 433+i*125
        fig.line([(76,y-62), (2124,y-62)])
        fig.text(76, y, str(i+1), 46, RED, True)
        fig.text(138, y-21, name, 35, INK, True, limit=433)
        fig.text(138, y+24, source, 29, BODY, limit=433)
        x = 596
        for j, (stage, w) in enumerate(stages):
            run = j in active
            fig.box(x, y-36, w, 72, BLUE if run else "#E5EAF1", 36)
            label = "1 Dirty Lib" if i == 2 and j == 2 else stage
            fig.text(x+w/2, y, label, 31, WHITE if run else "#586981", run, "m", w-26)
            x += w+12
        fig.box(1790, y-41, 334, 82, MINT, 41)
        fig.text(1957, y, duration, 38, GREEN, True, "m", 302)
    fig.save("ast_cache_matrix")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    pipeline()
    judging()
    cache()
