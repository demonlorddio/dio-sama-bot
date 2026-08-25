"""Game board image renderer for Buckshot Roulette — Table layout.

Layout inspired by the actual Buckshot Roulette game:
  - Center: Shotgun image + cylinder shells
  - Top scattered: Dealer's power-ups (orange cards)
  - Bottom scattered: Player's power-ups (cyan cards)
  - Right sidebar: Round info, player names, HP bolts
"""

from PIL import Image, ImageDraw, ImageFont
import os
import io
import math
import random

# ---- Canvas ---------------------------------------------------------------
WIDTH = 1100
HEIGHT = 650

# ---- Table area (left ~80%) ------------------------------------------------
TABLE_W = 860
TABLE_H = HEIGHT

# ---- Sidebar (right ~20%) --------------------------------------------------
SIDEBAR_X = TABLE_W + 10
SIDEBAR_W = WIDTH - SIDEBAR_X - 10

# ---- Colors ---------------------------------------------------------------
BG = (12, 12, 25)
TABLE_BG = (18, 18, 38)
SIDEBAR_BG = (22, 25, 45)
BORDER = (50, 55, 80)
BORDER_LIGHT = (70, 75, 100)

TEXT_WHITE = (235, 235, 245)
TEXT_DIM = (120, 120, 155)
TEXT_YELLOW = (255, 210, 60)
TEXT_ORANGE = (255, 160, 50)
TEXT_RED = (237, 66, 69)
TEXT_GREEN = (87, 242, 135)
TEXT_CYAN = (80, 200, 230)
TEXT_BLURPLE = (88, 101, 242)

# Dealer power-up card colors (warm)
DEALER_CARD_BG = (60, 50, 30)
DEALER_CARD_BORDER = (200, 160, 40)
DEALER_CARD_TEXT = (255, 210, 80)

# Player power-up card colors (cool)
PLAYER_CARD_BG = (25, 50, 65)
PLAYER_CARD_BORDER = (60, 160, 200)
PLAYER_CARD_TEXT = (100, 210, 240)

# Shell colors
SHELL_LIVE = (220, 55, 55)
SHELL_BLANK = (70, 100, 180)
SHELL_UNKNOWN = (45, 48, 65)
SHELL_BORDER = (90, 95, 120)

# HP bolt
BOLT_ON = (255, 210, 50)
BOLT_OFF = (50, 50, 70)

# Gun colors
GUN_BODY = (65, 68, 85)
GUN_BARREL = (55, 58, 75)
GUN_ACCENT = (90, 95, 115)
GUN_DETAIL = (45, 48, 65)


def _get_font(size):
    font_paths = [
        "C:/Windows/Fonts/consola.ttf",
        "C:/Windows/Fonts/segoeui.ttf",
        "C:/Windows/Fonts/segoeuib.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/System/Library/Fonts/Menlo.ttc",
    ]
    for path in font_paths:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                continue
    return ImageFont.load_default()


def _draw_rounded_rect(draw, bbox, radius, fill, outline=None, width=1):
    draw.rounded_rectangle(bbox, radius=radius, fill=fill, outline=outline, width=width)


def _draw_shotgun(draw, cx, cy, scale=1.0):
    """Draw a stylized top-down shotgun in the center."""
    s = scale
    # Barrel (two parallel lines)
    barrel_w = int(200 * s)
    barrel_h = int(16 * s)
    bx0 = cx - barrel_w // 2
    by0 = cy - barrel_h // 2
    _draw_rounded_rect(draw, (bx0, by0, bx0 + barrel_w, by0 + barrel_h), 4, GUN_BARREL, GUN_ACCENT, 2)

    # Barrel holes (two tubes)
    hole_r = int(5 * s)
    for dx in [-int(6 * s), int(6 * s)]:
        draw.ellipse(
            (bx0 + int(10 * s) + dx - hole_r, cy - hole_r,
             bx0 + int(10 * s) + dx + hole_r, cy + hole_r),
            fill=GUN_DETAIL
        )

    # Receiver (body)
    rec_w = int(120 * s)
    rec_h = int(50 * s)
    rx0 = bx0 + barrel_w - int(10 * s)
    ry0 = cy - rec_h // 2
    _draw_rounded_rect(draw, (rx0, ry0, rx0 + rec_w, ry0 + rec_h), 6, GUN_BODY, GUN_ACCENT, 2)

    # Trigger guard
    tg_x = rx0 + int(40 * s)
    tg_y = ry0 + rec_h
    tg_w = int(30 * s)
    tg_h = int(20 * s)
    draw.arc(
        (tg_x, tg_y, tg_x + tg_w, tg_y + tg_h * 2),
        0, 180, fill=GUN_ACCENT, width=2
    )

    # Stock
    st_w = int(60 * s)
    st_h = int(35 * s)
    sx0 = rx0 + rec_w - int(5 * s)
    sy0 = cy - st_h // 2
    _draw_rounded_rect(draw, (sx0, sy0, sx0 + st_w, sy0 + st_h), 4, GUN_BODY, GUN_ACCENT, 2)

    # Ejection port
    ep_x = rx0 + int(15 * s)
    ep_y = ry0 + int(8 * s)
    ep_w = int(25 * s)
    ep_h = int(12 * s)
    _draw_rounded_rect(draw, (ep_x, ep_y, ep_x + ep_w, ep_y + ep_h), 3, GUN_DETAIL)


def _draw_bolts(draw, x, y, current, max_hp, label, font_bolt, font_name, color_accent):
    """Draw HP as lightning bolts with a label."""
    # Label
    draw.text((x, y), label, fill=TEXT_WHITE, font=font_name)
    # Bolts row
    bolt_y = y + 28
    for i in range(max_hp):
        bx = x + i * 32
        if i < current:
            color = BOLT_ON
            symbol = "⚡"
        else:
            color = BOLT_OFF
            symbol = "⚡"
        draw.text((bx + 8, bolt_y), symbol, fill=color, font=font_bolt, anchor="mt")


def _scatter_positions(n, area_x0, area_y0, area_w, area_h, card_w, card_h, seed=0):
    """Generate scattered but non-overlapping card positions within an area."""
    rng = random.Random(seed)
    positions = []
    attempts = 0
    while len(positions) < n and attempts < 200:
        x = rng.randint(area_x0, area_x0 + area_w - card_w)
        y = rng.randint(area_y0, area_y0 + area_h - card_h)
        # Check overlap
        ok = True
        for px, py in positions:
            if abs(x - px) < card_w + 8 and abs(y - py) < card_h + 8:
                ok = False
                break
        if ok:
            positions.append((x, y))
        attempts += 1
    # Fallback: grid positions if scatter fails
    while len(positions) < n:
        col = len(positions) % 4
        row = len(positions) // 4
        x = area_x0 + col * (card_w + 12)
        y = area_y0 + row * (card_h + 12)
        positions.append((x, y))
    return positions


class GameState:
    """Data container for the renderer."""

    def __init__(self):
        self.round_num = 1
        self.max_rounds = 3
        self.current_turn = ""

        self.p1_name = "Player"
        self.p1_hp = 2
        self.p1_max_hp = 2
        self.p1_powerups = []
        self.p1_knife_active = False

        self.p2_name = "Dealer"
        self.p2_hp = 2
        self.p2_max_hp = 2
        self.p2_powerups = []
        self.p2_knife_active = False

        self.chambers = []
        self.revealed = []

        self.p1_cuffs_on_p2 = 0
        self.p2_cuffs_on_p1 = 0

        self.footer = ""


def render_game_board(state: GameState) -> Image.Image:
    """Render the full game board with table layout."""
    img = Image.new("RGB", (WIDTH, HEIGHT), BG)
    draw = ImageDraw.Draw(img)

    font_title = _get_font(20)
    font_name = _get_font(16)
    font_bolt = _get_font(24)
    font_small = _get_font(13)
    font_card = _get_font(11)
    font_shell = _get_font(18)
    font_label = _get_font(12)
    font_sidebar = _get_font(22)

    # ---- Table background -------------------------------------------------
    _draw_rounded_rect(draw, (8, 8, TABLE_W - 8, TABLE_H - 8), 12, TABLE_BG, BORDER, 2)

    # ---- Dealer label (top center of table) -------------------------------
    draw.text((TABLE_W // 2, 35), f"▾ {state.p2_name}", fill=TEXT_ORANGE, font=font_name, anchor="mm")

    # ---- Dealer power-ups (scattered across top area) ----------------------
    if state.p2_powerups:
        positions = _scatter_positions(
            len(state.p2_powerups),
            40, 55, TABLE_W - 80, 100,
            65, 50, seed=42
        )
        for i, (item, (px, py)) in enumerate(zip(state.p2_powerups, positions)):
            _draw_rounded_rect(draw, (px, py, px + 65, py + 50), 6, DEALER_CARD_BG, DEALER_CARD_BORDER, 2)
            draw.text((px + 32, py + 18), item[:4].upper(), fill=DEALER_CARD_TEXT, font=font_card, anchor="mm")
            if item == "knife" and state.p2_knife_active:
                draw.text((px + 32, py + 35), "ACTIVE", fill=TEXT_YELLOW, font=font_card, anchor="mm")

    # ---- Center: Shotgun + Cylinder ---------------------------------------
    center_y = TABLE_H // 2

    # Shotgun
    _draw_shotgun(draw, TABLE_W // 2 - 60, center_y - 20, scale=1.2)

    # Gun outline glow
    _draw_rounded_rect(draw, (TABLE_W // 2 - 180, center_y - 80, TABLE_W // 2 + 120, center_y + 70), 10, None, (180, 50, 50), 2)

    # Cylinder shells (below gun)
    cyl_y = center_y + 100
    chambers = state.chambers
    revealed = state.revealed
    n = len(chambers)
    if n > 0:
        shell_w = 22
        shell_h = 55
        gap = 8
        total_w = n * shell_w + (n - 1) * gap
        start_x = (TABLE_W - total_w) // 2

        # Shell container
        _draw_rounded_rect(
            draw,
            (start_x - 15, cyl_y - 10, start_x + total_w + 15, cyl_y + shell_h + 10),
            6, (25, 25, 45), BORDER, 1
        )

        for i in range(n):
            sx = start_x + i * (shell_w + gap)
            sy = cyl_y

            if revealed[i]:
                if chambers[i] == 1:
                    color = SHELL_LIVE
                    dot_color = (255, 180, 180)
                else:
                    color = SHELL_BLANK
                    dot_color = (180, 180, 255)
            else:
                color = SHELL_UNKNOWN
                dot_color = (80, 80, 100)

            # Shell body (vertical rectangle)
            _draw_rounded_rect(draw, (sx, sy, sx + shell_w, sy + shell_h), 4, color, SHELL_BORDER, 1)
            # Shell dot indicator
            dot_r = 4
            draw.ellipse(
                (sx + shell_w // 2 - dot_r, sy + 8, sx + shell_w // 2 + dot_r, sy + 8 + dot_r * 2),
                fill=dot_color
            )

        # Arrow pointing to last shell (next to fire)
        arrow_x = start_x + (n - 1) * (shell_w + gap) + shell_w + 8
        draw.text((arrow_x, cyl_y + shell_h // 2), "▶", fill=TEXT_YELLOW, font=font_shell, anchor="lm")

    # ---- Player power-ups (scattered across bottom area) -------------------
    if state.p1_powerups:
        positions = _scatter_positions(
            len(state.p1_powerups),
            40, TABLE_H - 180, TABLE_W - 80, 100,
            65, 50, seed=99
        )
        for i, (item, (px, py)) in enumerate(zip(state.p1_powerups, positions)):
            _draw_rounded_rect(draw, (px, py, px + 65, py + 50), 6, PLAYER_CARD_BG, PLAYER_CARD_BORDER, 2)
            draw.text((px + 32, py + 18), item[:4].upper(), fill=PLAYER_CARD_TEXT, font=font_card, anchor="mm")
            if item == "knife" and state.p1_knife_active:
                draw.text((px + 32, py + 35), "ACTIVE", fill=TEXT_YELLOW, font=font_card, anchor="mm")

    # Player label (bottom center)
    draw.text((TABLE_W // 2, TABLE_H - 35), f"▴ {state.p1_name}", fill=TEXT_CYAN, font=font_name, anchor="mm")

    # ---- Sidebar ----------------------------------------------------------
    _draw_rounded_rect(draw, (SIDEBAR_X, 10, WIDTH - 10, HEIGHT - 10), 10, SIDEBAR_BG, BORDER, 2)

    sb_cx = SIDEBAR_X + SIDEBAR_W // 2
    sy = 30

    # Round number
    draw.text((sb_cx, sy), f"ROUND {state.round_num}", fill=TEXT_YELLOW, font=font_sidebar, anchor="mt")
    sy += 45

    # Separator
    draw.line((SIDEBAR_X + 20, sy, WIDTH - 30, sy), fill=BORDER_LIGHT, width=1)
    sy += 20

    # Player 1 info
    draw.text((sb_cx, sy), state.p1_name, fill=TEXT_CYAN, font=font_name, anchor="mt")
    sy += 30
    # HP bolts
    for i in range(state.p1_max_hp):
        bx = sb_cx - (state.p1_max_hp * 16) + i * 32
        color = BOLT_ON if i < state.p1_hp else BOLT_OFF
        draw.text((bx + 8, sy), "⚡", fill=color, font=font_bolt, anchor="mt")
    sy += 50

    # Separator
    draw.line((SIDEBAR_X + 20, sy, WIDTH - 30, sy), fill=BORDER_LIGHT, width=1)
    sy += 20

    # Dealer info
    draw.text((sb_cx, sy), state.p2_name, fill=TEXT_ORANGE, font=font_name, anchor="mt")
    sy += 30
    for i in range(state.p2_max_hp):
        bx = sb_cx - (state.p2_max_hp * 16) + i * 32
        color = BOLT_ON if i < state.p2_hp else BOLT_OFF
        draw.text((bx + 8, sy), "⚡", fill=color, font=font_bolt, anchor="mt")
    sy += 50

    # Separator
    draw.line((SIDEBAR_X + 20, sy, WIDTH - 30, sy), fill=BORDER_LIGHT, width=1)
    sy += 20

    # Turn indicator
    turn_color = TEXT_GREEN if state.current_turn == state.p1_name else TEXT_ORANGE
    draw.text((sb_cx, sy), f"▶ {state.current_turn}", fill=turn_color, font=font_name, anchor="mt")
    sy += 35

    # Buffs
    if state.p1_knife_active:
        draw.text((sb_cx, sy), f"🔪 {state.p1_name}: x2", fill=TEXT_YELLOW, font=font_small, anchor="mt")
        sy += 20
    if state.p2_knife_active:
        draw.text((sb_cx, sy), f"🔪 {state.p2_name}: x2", fill=TEXT_YELLOW, font=font_small, anchor="mt")
        sy += 20
    if state.p1_cuffs_on_p2:
        draw.text((sb_cx, sy), f"⛓ {state.p2_name} skips {state.p1_cuffs_on_p2}", fill=TEXT_YELLOW, font=font_small, anchor="mt")
        sy += 20
    if state.p2_cuffs_on_p1:
        draw.text((sb_cx, sy), f"⛓ {state.p1_name} skips {state.p2_cuffs_on_p1}", fill=TEXT_YELLOW, font=font_small, anchor="mt")
        sy += 20

    # Footer legend at bottom of sidebar
    footer = state.footer or "🔍peek 📱reveal 🚬+1HP 🍺eject 🔪x2 ⛓skip 🪚shuffle"
    # Wrap footer text
    draw.text((sb_cx, HEIGHT - 40), footer, fill=TEXT_DIM, font=font_label, anchor="mt")

    return img


def render_to_bytes(state: GameState, fmt="PNG") -> io.BytesIO:
    """Render and return as a BytesIO buffer for Discord."""
    img = render_game_board(state)
    buf = io.BytesIO()
    img.save(buf, format=fmt)
    buf.seek(0)
    return buf
