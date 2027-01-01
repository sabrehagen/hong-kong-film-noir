"""Every readable surface in the film: artwork spec only (pure data).

row = (text, font, glyph height m, centre x, centre y, colour, advance m or None,
       vertical?, neon tube colour or None, bent: glass of a line that is written in single tubes on the bare board, nothing of it painted)
"""
R, DR, G, DG, NV, BK, GD, CR, WH = (
    (196, 24, 20), (150, 20, 18), (30, 110, 70), (18, 74, 52), (24, 38, 74), (26, 24, 22),
    (226, 178, 84), (238, 214, 160), (250, 250, 244))
IV, IVW, CLEAN = "ivory", "ivory_worn", "white"
nR, nG, nY, nW = "red", "green", "gold", "white"
ART_K = (.985, .97)                                           # a sign's artwork is laid this much inside its tray, across and up
TUBE_D = .060                                                 # metres from its tube at which a letter's distance map reaches zero


def row(t, f, h, x, y, c, adv=None, vert=False, neon=None, bent=None):
    return dict(t=t, f=f, h=h, x=x, y=y, c=c, adv=adv, vert=vert, neon=neon, bent=bent)


def sign(w, h, base, rows, **k):
    return dict(w=w, h=h, base=base, rows=rows, **k)


SIGNS = {
    # --- the hero: one physical, single sided neon on the far side ---------
    "seafood": sign(4.60, 1.95, "board_red", [
        row("海鮮酒家", "brush", 0.98, 0, 0.22, DR, 1.03, neon=nR),
        row("JENEY LOBSTER SEAFOOD", "latin", 0.235, 0, -0.56, None, 0.034, bent="green_english")],      # one tube a stroke
        border=dict(c=nG, inset=0.0703, step=0.16, n=2, pitch=.075, r=.0085)),      # slim 17 mm glass, a hand of dark board between the pair; the inner edge stays where it was
    "gdragon": sign(4.00, 1.75, "board_red", [
        row("金龍酒家", "brush", 0.86, 0, 0.22, DR, 0.91, neon=nR),
        row("GOLDEN DRAGON", "latin", 0.20, 0, -0.52, CR, 0.035)],
        border=dict(c=nG, inset=0.0700, step=0.0, n=2, pitch=.065, r=.0085, fret=True)),      # a Huiwen knot in every corner (core/kit.py fret)
    "mingwah": sign(2.75, 1.12, "board_red", [
        row("明華賓館", "kai", 0.56, 0, 0.16, DR, 0.61, neon=nR),
        row("MING WAH GUEST HOUSE", "latin", 0.165, 0, -0.33, CR, 0.022)],
        border=dict(c=nR, inset=0.055, step=0.0, n=1)),
    "clock05": sign(1.95, 0.98, "board_dark", [
        row("鐘錶", "kai", 0.72, 0, 0, (120, 84, 30), 0.86, neon=nY)],
        border=dict(c=nY, inset=0.06, step=0.0, n=1)),
    "siumei05": sign(1.65, 0.88, "board_red", [
        row("燒味", "kai", 0.62, 0, 0, DR, 0.74, neon=nR)], border=dict(c=nR, inset=0.055, step=0.0, n=1)),
    "kamwah05": sign(3.6, 1.05, "board_green", [
        row("金華茶餐廳", "kai", 0.60, 0, 0, GD, 0.66, neon=nY)], border=dict(c=nY, inset=0.06, step=0.0, n=1)),
    "teahouse": sign(3.3, 1.05, "board_red", [
        row("大來茶樓", "kai", 0.62, 0, 0, DR, 0.74, neon=nR)], border=dict(c=nG, inset=0.07, step=0.0, n=1)),
    "ngaap": sign(0.95, 0.95, "board_red", [row("押", "brush", 0.80, 0, 0, DR, 0.9, neon=nR)]),
    "ice_n": sign(1.7, 0.90, "board_dark", [row("冰室", "kai", 0.62, 0, 0, DR, 0.76, neon=nR)], border=dict(c=nR, inset=0.06, step=0.0, n=1)),
    # --- receding corridor: distinct small businesses, one sign each side only ---
    "far_mahjong": sign(1.9, 0.95, "board_red", [row("麻雀", "kai", 0.64, 0, 0, DR, 0.78, neon=nR)], border=dict(c=nG, inset=0.06, step=0.0, n=1)),
    "far_hotel": sign(1.9, 0.95, "board_green", [row("酒店", "kai", 0.64, 0, 0, DG, 0.78, neon=nG)], border=dict(c=nR, inset=0.06, step=0.0, n=1)),
    "far_noodle": sign(1.9, 0.95, "board_dark", [row("麵家", "kai", 0.64, 0, 0, GD, 0.78, neon=nY)], border=dict(c=nR, inset=0.06, step=0.0, n=1)),
    "far_sauna": sign(1.0, 1.9, "board_crimson", [row("桑拿", "kai", 0.64, 0, 0, DR, 0.80, True, neon=nR)], border=dict(c=nY, inset=0.06, step=0.0, n=1)),
    "far_tea": sign(1.0, 1.9, "board_green", [row("涼茶", "kai", 0.64, 0, 0, DG, 0.80, True, neon=nG)], border=dict(c=nY, inset=0.06, step=0.0, n=1)),
    "far_salon": sign(1.9, 0.95, "board_red", [row("髮廊", "kai", 0.64, 0, 0, DR, 0.78, neon=nR)], border=dict(c=nW, inset=0.06, step=0.0, n=1)),
    # --- lightboxes -----------------------------------------------------------
    "siumei_v": sign(1.10, 2.00, IV, [row("燒味", "kai", 0.72, 0, 0, R, 0.84, True)]),
    "kamwah_big": sign(4.1, 1.75, IV, [
        row("金華茶餐廳", "kai", 0.74, 0, 0.26, R, 0.78),
        row("KAM WAH CAFE", "latin", 0.27, 0, -0.52, DG, 0.075)]),
    "wingon_v": sign(0.95, 2.95, IV, [row("永安藥房", "kai", 0.47, 0, 0.27, R, 0.545, True)], cross=(0, -1.09, 0.42)),      # Gold's margin: the dot of 永 a hand clear of the top rail and its soot, or it reads 水
    "ice_l": sign(1.75, 1.00, IV, [row("冰室", "kai", 0.66, 0, 0, NV, 0.80)]),
    "bank_v": sign(1.10, 2.10, "ivory_cool", [row("銀行", "kai", 0.72, 0, -0.055, DG, 0.86, True)]),      # Gold's margin: a clean hand of lit acrylic between the lamp bar (modules/canopy.py STRIPS) and the roof of 銀
    "mingwah_l": sign(2.6, 0.95, IVW, [row("明華賓館", "kai", 0.52, 0, 0, R, 0.60)]),
    "clock_l": sign(2.9, 0.92, "board_green", [row("鐘錶", "kai", 0.60, -0.42, 0, GD, 0.86)], clock=(1.02, 0, 0.34)),
    "wingon05": sign(3.5, 1.55, IVW, [
        row("永安藥房", "kai", 0.68, 0, 0.20, R, 0.78),
        row("WING ON DISPENSARY", "latin", 0.225, 0, -0.46, DG, 0.030)]),
    "ice05": sign(1.95, 1.18, IVW, [row("冰室", "kai", 0.74, 0, 0, DG, 0.88)]),
    "wingon": sign(4.0, 0.95, CLEAN, [
        row("永安藥房", "kai", 0.52, 0, 0.15, R, 0.62),
        row("WING ON DISPENSARY", "latin", 0.175, 0, -0.30, DR, 0.022)], rx=(1.62, 0, 0.58)),
    "siumei_shop": sign(1.55, 0.74, IV, [row("燒味", "kai", 0.54, 0, 0, R, 0.72)]),
    "manlee": sign(1.25, 0.62, IVW, [
        row("萬利大押", "kai", 0.27, 0, 0.10, DR, 0.285),
        row("MAN LEE PAWN SHOP", "latin", 0.092, 0, -0.18, BK, 0.004)]),
    "takhing": sign(1.35, 0.60, IVW, [
        row("德興五金", "kai", 0.27, 0, 0.09, R, 0.30),
        row("TAK HING HARDWARE", "latin", 0.088, 0, -0.18, BK, 0.006)]),
    "kamwah_fascia": sign(4.7, 1.02, "maroon", [
        row("金華茶餐廳", "kai", 0.52, 0, 0.14, GD, 0.72),
        row("KAM WAH CAFE", "serif", 0.20, 0, -0.31, GD, 0.06)]),
    "chestnut": sign(1.5, 0.50, IV, [row("炒栗子", "kai", 0.40, 0, 0, R, 0.46)]),
    "menu": sign(1.15, 0.78, "paper", [
        row("咖喱魚蛋", "kai", 0.165, -0.20, 0.235, BK, 0.165), row("$15", "latin", 0.15, 0.352, 0.235, BK, 0.010),
        row("燒賣", "kai", 0.165, -0.365, 0.0, BK, 0.165), row("$15", "latin", 0.15, 0.352, 0.0, BK, 0.010),
        row("雞蛋仔", "kai", 0.165, -0.2825, -0.235, BK, 0.165), row("$25", "latin", 0.15, 0.352, -0.235, BK, 0.010)]),      # the prices keep as much paper beside the timber as the dishes do
    "medicine": sign(1.6, 0.62, "green_lit", [row("藥材", "kai", 0.44, 0, 0, CR, 0.60)]),
    "store": sign(3.4, 0.66, IV, [row("便利商店", "kai", 0.44, 0, 0, G, 0.60)]),
    "noodle": sign(3.0, 0.70, IV, [row("雲吞麵家", "kai", 0.48, 0, 0, R, 0.62)]),
    "phone": sign(3.0, 0.70, CLEAN, [row("電訊手機", "kai", 0.46, 0, 0, NV, 0.62)]),
    "jewel": sign(3.6, 0.80, "maroon", [row("周福金行", "kai", 0.54, 0, 0, GD, 0.72)]),
    # --- plates, decals -------------------------------------------------------
    "coin_face": sign(0.74, 0.74, "clear", [row("永", "coin", 0.170, 0, 0.225, (52, 27, 8)), row("興", "coin", 0.170, 0, -0.225, (52, 27, 8)), row("通", "coin", 0.170, 0.225, 0, (52, 27, 8)), row("寶", "coin", 0.170, -0.225, 0, (52, 27, 8))]),
    "taxi_roof": sign(0.42, 0.13, CLEAN, [row("TAXI", "latin", 0.085, 0, 0, R, 0.012)]),
    "taxi_end": sign(0.21, 0.13, CLEAN, [row("的士", "kai", 0.082, 0, 0, R, 0.084)]),
    "taxi_door": sign(0.42, 0.44, "clear", [row("的士", "kai", 0.20, 0, 0.10, WH, 0.20), row("TAXI", "latin", 0.15, 0, -0.11, WH, 0.012)]),
    "taxi_hire": sign(0.24, 0.17, "led_red", [row("FOR HIRE", "latin", 0.046, 0, 0.042, WH, 0.0026), row("空車", "kai", 0.078, 0, -0.033, WH, 0.082)]),
    "taxi_seats": sign(0.26, 0.19, "seats", [row("5", "latin", 0.085, 0, 0.025, WH), row("SEATS", "latin", 0.042, 0, -0.052, WH, 0.006)]),
    "taxi_fare": sign(0.42, 0.34, "fare", [
        row("收費表 FARE", "sans", 0.036, 0, 0.128, WH, None),
        row("首2公里", "sans", 0.042, -0.09, 0.058, BK), row("$27.0", "latin", 0.042, 0.135, 0.058, BK, 0.003),
        row("其後每200米", "sans", 0.036, -0.075, -0.022, BK), row("$1.9", "latin", 0.042, 0.145, -0.022, BK, 0.003),
        row("等候每1分鐘", "sans", 0.036, -0.075, -0.102, BK), row("$1.9", "latin", 0.042, 0.145, -0.102, BK, 0.003)]),
    "taxi_toyota": sign(0.26, 0.05, "clear", [row("TOYOTA", "latin", 0.034, 0, 0, WH, 0.006)]),
    "taxi_crown": sign(0.42, 0.05, "clear", [row("CROWN COMFORT", "latin", 0.034, 0, 0, WH, 0.006)]),
    "taxi_yxs": sign(0.18, 0.05, "clear", [row("YXS10", "latin", 0.034, 0, 0, WH, 0.006)]),
    "bus_dest": sign(1.10, 0.26, "led_black", [row("旺角 小巴", "sans", 0.19, 0, 0, (255, 176, 40), None)]),
    "bus_side": sign(1.75, 0.12, "clear", [row("公共小巴  PUBLIC LIGHT BUS 16 SEATS", "sans", 0.085, 0, 0, R, None)]),
    "dd_dest": sign(1.0, 0.36, "led_black", [row("296C", "latin", 0.27, 0, 0, (255, 170, 30), 0.03)]),
    "seafood_box": sign(0.50, 0.26, "clear", [row("海鮮", "kai", 0.17, 0, 0, NV, 0.19)]),
    "lobster_box": sign(0.50, 0.26, "clear", [row("龍蝦", "kai", 0.16, 0, 0, R, 0.19)]),
    "no408": sign(0.50, 0.22, "clear", [row("408", "serif", 0.17, 0, 0, GD, 0.02)]),
    "dsd": sign(0.40, 0.075, "clear", [row("渠務署 DSD", "sans", 0.058, 0, 0, WH, None)]),
}

# one registration per vehicle, white front and yellow rear
for _k, (_a, _b) in {"kf": ("KF", "3627"), "ld": ("LD", "7281"), "jn": ("JN", "1946"), "gt": ("GT", "8813"), "hl": ("HL", "5082"), "ev": ("EV", "2607"), "mk": ("MK", "3318"), "jf": ("JF", "6071"),
                     "vb": ("VB", "3167"), "tr": ("TR", "4852"), "wb": ("WB", "2093"), "ud": ("UD", "7710"), "rc": ("RC", "5529")}.items():
    for _e, _c in (("f", "plate_w"), ("r", "plate_y")):
        SIGNS[f"plate_{_k}_{_e}"] = sign(0.36, 0.23, _c, [row(_a, "latin", 0.096, 0, 0.052, BK, 0.012), row(_b, "latin", 0.096, 0, -0.052, BK, 0.012)])


# Everything flat that is only printed or painted (number plates, taxi transfers, fish boxes) shares one sheet and one shader: core/art.py pastes it, core/mats.py
# "sg_cards" wears it, card() tells a mesh where its picture is. Rows from the top; the plates that glow under their lamps lie in rows of their own.
CARDS = (("taxi_door", "taxi_fare", "taxi_seats", "seafood_box", "lobster_box"),
         *(tuple(f"plate_{k}_r" for k in q) for q in (("kf", "ld", "ev", "gt", "hl"), ("jf", "jn", "mk", "rc", "tr"), ("ud", "vb", "wb"))),
         tuple(f"plate_{k}_f" for k in ("kf", "ld", "ev", "gt", "hl")), ("plate_jn_f", "taxi_crown", "taxi_toyota", "taxi_yxs", "bus_side"))
CARD_W, CARD_PAD, CARD_ROWS = 640, 8, (672, 411, 411, 411, 411, 411)      # pixels
CARD_SHEET = (5 * (CARD_W + CARD_PAD), sum(CARD_ROWS) + 6 * CARD_PAD)


def card(name):
    """(u0, v0, u1, v1) of a card on the sheet."""
    for j, r in enumerate(CARDS):
        if name in r:
            x, y = r.index(name) * (CARD_W + CARD_PAD), sum(CARD_ROWS[:j]) + j * CARD_PAD
            q = SIGNS[name]
            h = min(CARD_ROWS[j], round(CARD_W * q["h"] / q["w"]))
            return x / CARD_SHEET[0], 1 - (y + h) / CARD_SHEET[1], (x + CARD_W) / CARD_SHEET[0], 1 - y / CARD_SHEET[1]
    raise KeyError(name)
