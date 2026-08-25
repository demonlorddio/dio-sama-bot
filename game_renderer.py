"""Game board image renderer for Buckshot Roulette — Table layout.

Loads images from assets/ when available, falls back to drawn versions.
Table has gritty dark aesthetic with grid lines like the real game.
"""

from PIL import Image, ImageDraw, ImageFont, ImageEnhance
import os
import io
import math
import random

# ---- Canvas ---------------------------------------------------------------
WIDTH = 1100
HEIGHT = 650

ASSETS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")

# ---- Colors ---------------------------------------------------------------
BG = (12, 12, 25)
TABLE_BG = (22, 28, 22)        # dark green-brown like the real table
TABLE_GRID = (35, 42, 35)      # subtle grid lines
SIDEBAR_BG = (18, 18, 32)
BORDER = (50, 55, 70)

TEXT_WHITE = (235, 235, 245)
TEXT_DIM = (110, 115, 130)
TEXT_YELLOW = (255, 210, 60)
TEXT_ORANGE = (255, 160, 50)
TEXT_RED = (237, 66, 69)
TEXT_GREEN = (87, 242, 135)
TEXT_CYAN = (80, 200, 230)

DEALER_CARD_BG = (55, 45, 25)
DEALER_CARD_BORDER = (180, 140, 40)
DEALER_CARD_TEXT = (255, 210, 80)

PLAYER_CARD_BG = (20, 45, 60)
PLAYER_CARD_BORDER = (50, 150, 190)
PLAYER_CARD_TEXT = (90, 200, 230)

SHELL_LIVE = (200, 50, 50)
SHELL_BLANK = (60, 90, 160)
SHELL_UNKNOWN = (40, 43, 58)
SHELL_BORDER = (80, 85, 110)

BOLT_ON = (255, 210, 50)
BOLT_OFF = (45, 45, 65)

# Sidebar position
SIDEBAR_X = 830
SIDEBAR_W = WIDTH - SIDEBAR_X - 10


# ---- Asset loading --------------------------------------------------------

_image_cache = {}


def _load_asset(name, subdir="misc", size=None):
    """Load an image from assets/, return PIL Image or None if missing."""
    key = (name, subdir, size)
    if key in _image_cache:
        return _image_cache[key]

    path = os.path.join(ASSETS_DIR, subdir, name)
    if not os.path.exists(path):
        _image_cache[key] = None
        return None

    try:
        img = Image.open(path).convert("RGBA")
        if size:
            img = img.resize(size, Image.LANCZOS)
        _image_cache[key] = img
        return img
    except Exception:
        _image_cache[key] = None
        return None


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


def _draw_table_bg(img):
    """Draw a gritty table background with grid lines."""
    draw = ImageDraw.Draw(img)
    # Base table color
    draw.rectangle((0, 0, 820, HEIGHT), fill=TABLE_BG)

    # Grid lines (like the real game)
    # Horizontal
    for y in range(0, HEIGHT, 80):
        draw.line((0, y, 820, y), fill=TABLE_GRID, width=1)
    # Vertical
    for x in range(0, 820, 100):
        draw.line((x, 0, x, HEIGHT), fill=TABLE_GRID, width=1)

    # Center circle (subtle)
    cx, cy = 410, HEIGHT // 2
    r = 160
    draw.ellipse((cx - r, cy - r, cx + r, cy + r), outline=TABLE_GRID, width=1)

    # Add noise/grain for gritty look
    noise = Image.new("RGB", (820, HEIGHT))
    noise_draw = ImageDraw.Draw(noise)
    rng = random.Random(12345)
    for _ in range(3000):
        x = rng.randint(0, 819)
        y = rng.randint(0, HEIGHT - 1)
        v = rng.randint(15, 35)
        noise_draw.point((x, y), fill=(v, v, v))
    # Blend noise subtly
    img.paste(Image.blend(img.crop((0, 0, 820, HEIGHT)), noise, 0.08), (0, 0))


def _draw_shotgun(cx, cy, scale=1.0, gun_img=None):
    """Draw shotgun. Use image if available, otherwise draw."""
    if gun_img is not None:
        # Paste the gun image centered
        w, h = gun_img.size
        paste_x = cx - w // 2
        paste_y = cy - h // 2
        return (paste_x, paste_y, w, h)

    # Fallback: drawn shotgun
    return None


def _scatter_positions(n, area_x0, area_y0, area_w, area_h, card_w, card_h, seed=0):
    """Generate scattered card positions."""
    rng = random.Random(seed)
    positions = []
    attempts = 0
    while len(positions) < n and attempts < 300:
        x = rng.randint(area_x0, area_x0 + area_w - card_w)
        y = rng.randint(area_y0, area_y0 + area_h - card_h)
        ok = True
        for px, py in positions:
            if abs(x - px) < card_w + 10 and abs(y - py) < card_h + 10:
                ok = False
                break
        if ok:
            positions.append((x, y))
        attempts += 1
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
    """Render the full game board."""
    img = Image.new("RGB", (WIDTH, HEIGHT), BG)

    # Draw gritty table background
    _draw_table_bg(img)

    draw = ImageDraw.Draw(img)

    font_title = _get_font(20)
    font_name = _get_font(16)
    font_bolt = _get_font(26)
    font_small = _get_font(13)
    font_card = _get_font(11)
    font_shell = _get_font(18)
    font_label = _get_font(12)
    font_sidebar = _get_font(22)

    # ---- Table border -----------------------------------------------------
    draw.rectangle((0, 0, 820, HEIGHT), outline=BORDER, width=3)

    # ---- Dealer label (top center) ----------------------------------------
    draw.text((410, 30), f"▾ {state.p2_name}", fill=TEXT_ORANGE, font=font_name, anchor="mm")

    # ---- Dealer power-ups (scattered top area) ----------------------------
    if state.p2_powerups:
        positions = _scatter_positions(
            len(state.p2_powerups), 30, 50, 760, 100, 80, 60, seed=42
        )
        for item, (px, py) in zip(state.p2_powerups, positions):
            # Try loading image, fallback to card
            img_asset = _load_asset(f"{item}.png", "powerups", (64, 64))
            if img_asset is not None:
                img.paste(img_asset, (px + 8, py - 2), img_asset)
            else:
                _draw_rounded_rect(draw, (px, py, px + 80, py + 60), 6,
                                   DEALER_CARD_BG, DEALER_CARD_BORDER, 2)
                draw.text((px + 40, py + 25), item[:6].upper(),
                          fill=DEALER_CARD_TEXT, font=font_card, anchor="mm")
                if item == "knife" and state.p2_knife_active:
                    draw.text((px + 40, py + 45), "ACTIVE",
                              fill=TEXT_YELLOW, font=font_card, anchor="mm")

    # ---- Center: Shotgun --------------------------------------------------
    center_y = HEIGHT // 2 - 30
    gun_img = _load_asset("shotgun.png", "guns", (350, 70))

    if gun_img is not None:
        gx = 410 - gun_img.width // 2
        gy = center_y - gun_img.height // 2
        img.paste(gun_img, (gx, gy), gun_img)
    else:
        # Draw fallback shotgun
        bw, bh = 300, 18
        bx0 = 410 - bw // 2
        by0 = center_y - bh // 2
        _draw_rounded_rect(draw, (bx0, by0, bx0 + bw, by0 + bh), 4, (60, 63, 78), (85, 88, 105), 2)
        # Barrel holes
        for dx in [-7, 7]:
            draw.ellipse((bx0 + 15 + dx - 4, center_y - 4, bx0 + 15 + dx + 4, center_y + 4), fill=(40, 43, 58))
        # Receiver
        rx0 = bx0 + bw - 15
        _draw_rounded_rect(draw, (rx0, center_y - 25, rx0 + 100, center_y + 25), 6, (55, 58, 73), (80, 83, 100), 2)
        # Stock
        _draw_rounded_rect(draw, (rx0 + 95, center_y - 18, rx0 + 155, center_y + 18), 4, (50, 53, 68), (75, 78, 95), 2)

    # Red border around gun area
    _draw_rounded_rect(draw, (410 - 190, center_y - 65, 410 + 200, center_y + 65), 8, None, (180, 45, 45), 2)

    # ---- Cylinder shells (below gun) --------------------------------------
    cyl_y = center_y + 100
    chambers = state.chambers
    revealed = state.revealed
    n = len(chambers)
    if n > 0:
        shell_w = 24
        shell_h = 58
        gap = 8
        total_w = n * shell_w + (n - 1) * gap
        start_x = (820 - total_w) // 2

        # Shell container
        _draw_rounded_rect(
            draw,
            (start_x - 12, cyl_y - 8, start_x + total_w + 12, cyl_y + shell_h + 8),
            5, (20, 22, 35), BORDER, 1
        )

        for i in range(n):
            sx = start_x + i * (shell_w + gap)
            sy = cyl_y

            # Try loading shell image
            if revealed[i]:
                shell_key = "shell_live" if chambers[i] == 1 else "shell_blank"
            else:
                shell_key = "shell_unknown"
            shell_img = _load_asset(f"{shell_key}.png", "misc", (shell_w, shell_h))

            if shell_img is not None:
                img.paste(shell_img, (sx, sy), shell_img)
            else:
                if revealed[i]:
                    color = SHELL_LIVE if chambers[i] == 1 else SHELL_BLANK
                    dot = (255, 180, 180) if chambers[i] == 1 else (180, 180, 255)
                else:
                    color = SHELL_UNKNOWN
                    dot = (70, 72, 90)
                _draw_rounded_rect(draw, (sx, sy, sx + shell_w, sy + shell_h), 4, color, SHELL_BORDER, 1)
                draw.ellipse(
                    (sx + shell_w // 2 - 4, sy + 8, sx + shell_w // 2 + 4, sy + 16),
                    fill=dot
                )

        # Arrow on next shell
        arrow_x = start_x + (n - 1) * (shell_w + gap) + shell_w + 6
        draw.text((arrow_x, cyl_y + shell_h // 2), "▶", fill=TEXT_YELLOW, font=font_shell, anchor="lm")

    # ---- Player power-ups (scattered bottom area) -------------------------
    if state.p1_powerups:
        positions = _scatter_positions(
            len(state.p1_powerups), 30, HEIGHT - 185, 760, 100, 80, 60, seed=99
        )
        for item, (px, py) in zip(state.p1_powerups, positions):
            img_asset = _load_asset(f"{item}.png", "powerups", (64, 64))
            if img_asset is not None:
                img.paste(img_asset, (px + 8, py - 2), img_asset)
            else:
                _draw_rounded_rect(draw, (px, py, px + 80, py + 60), 6,
                                   PLAYER_CARD_BG, PLAYER_CARD_BORDER, 2)
                draw.text((px + 40, py + 25), item[:6].upper(),
                          fill=PLAYER_CARD_TEXT, font=font_card, anchor="mm")
                if item == "knife" and state.p1_knife_active:
                    draw.text((px + 40, py + 45), "ACTIVE",
                              fill=TEXT_YELLOW, font=font_card, anchor="mm")

    # Player label (bottom center)
    draw.text((410, HEIGHT - 30), f"▴ {state.p1_name}", fill=TEXT_CYAN, font=font_name, anchor="mm")

    # ---- Sidebar ----------------------------------------------------------
    _draw_rounded_rect(draw, (SIDEBAR_X, 10, WIDTH - 10, HEIGHT - 10), 10, SIDEBAR_BG, BORDER, 2)
    sb_cx = SIDEBAR_X + SIDEBAR_W // 2
    sy = 30

    # Round number
    draw.text((sb_cx, sy), f"ROUND {state.round_num}", fill=TEXT_YELLOW, font=font_sidebar, anchor="mt")
    sy += 45
    draw.line((SIDEBAR_X + 15, sy, WIDTH - 25, sy), fill=BORDER, width=1)
    sy += 20

    # Player 1
    draw.text((sb_cx, sy), state.p1_name, fill=TEXT_CYAN, font=font_name, anchor="mt")
    sy += 28
    for i in range(state.p1_max_hp):
        bx = sb_cx - (state.p1_max_hp * 16) + i * 32
        bolt_img = _load_asset("hp_bolt_on.png" if i < state.p1_hp else "hp_bolt_off.png", "misc", (28, 28))
        if bolt_img is not None:
            img.paste(bolt_img, (bx, sy), bolt_img)
        else:
            color = BOLT_ON if i < state.p1_hp else BOLT_OFF
            draw.text((bx + 14, sy + 4), "⚡", fill=color, font=font_bolt, anchor="mt")
    sy += 48
    draw.line((SIDEBAR_X + 15, sy, WIDTH - 25, sy), fill=BORDER, width=1)
    sy += 20

    # Dealer
    draw.text((sb_cx, sy), state.p2_name, fill=TEXT_ORANGE, font=font_name, anchor="mt")
    sy += 28
    for i in range(state.p2_max_hp):
        bx = sb_cx - (state.p2_max_hp * 16) + i * 32
        bolt_img = _load_asset("hp_bolt_on.png" if i < state.p2_hp else "hp_bolt_off.png", "misc", (28, 28))
        if bolt_img is not None:
            img.paste(bolt_img, (bx, sy), bolt_img)
        else:
            color = BOLT_ON if i < state.p2_hp else BOLT_OFF
            draw.text((bx + 14, sy + 4), "⚡", fill=color, font=font_bolt, anchor="mt")
    sy += 48
    draw.line((SIDEBAR_X + 15, sy, WIDTH - 25, sy), fill=BORDER, width=1)
    sy += 20

    # Turn indicator
    turn_color = TEXT_GREEN if state.current_turn == state.p1_name else TEXT_ORANGE
    draw.text((sb_cx, sy), f"▶ {state.current_turn}", fill=turn_color, font=font_name, anchor="mt")
    sy += 35

    # Buffs
    if state.p1_knife_active:
        draw.text((sb_cx, sy), f"🔪 {state.p1_name}: x2", fill=TEXT_YELLOW, font=font_small, anchor="mt")
        sy += 18
    if state.p2_knife_active:
        draw.text((sb_cx, sy), f"🔪 {state.p2_name}: x2", fill=TEXT_YELLOW, font=font_small, anchor="mt")
        sy += 18
    if state.p1_cuffs_on_p2:
        draw.text((sb_cx, sy), f"⛓ {state.p2_name} skips {state.p1_cuffs_on_p2}", fill=TEXT_YELLOW, font=font_small, anchor="mt")
        sy += 18
    if state.p2_cuffs_on_p1:
        draw.text((sb_cx, sy), f"⛓ {state.p1_name} skips {state.p2_cuffs_on_p1}", fill=TEXT_YELLOW, font=font_small, anchor="mt")
        sy += 18

    # Footer
    footer = state.footer or "🔍peek 📱reveal 🚬+1HP 🍺eject 🔪x2 ⛓skip 🪚shuffle"
    draw.text((sb_cx, HEIGHT - 35), footer, fill=TEXT_DIM, font=font_label, anchor="mt")

    return img


def render_to_bytes(state: GameState, fmt="PNG") -> io.BytesIO:
    """Render and return as BytesIO for Discord."""
    img = render_game_board(state)
    buf = io.BytesIO()
    img.save(buf, format=fmt)
    buf.seek(0)
    return buf
