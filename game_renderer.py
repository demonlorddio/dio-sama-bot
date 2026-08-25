"""Game board image renderer for Buckshot Roulette.

Generates a full visual game board as a PIL Image:
  - Player names + HP bars
  - Anonymous cylinder with shell states
  - Inventory display
  - Turn indicator + buffs
  - Round info

Usage:
    img = render_game_board(state)
    img.save("board.png")
"""

from PIL import Image, ImageDraw, ImageFont
import os
import io

# ---- Dimensions -----------------------------------------------------------
WIDTH = 800
HEIGHT = 520

# ---- Colors ---------------------------------------------------------------
BG = (15, 15, 35)            # dark navy background
PANEL_BG = (30, 30, 60)      # slightly lighter panel
BORDER = (60, 60, 100)       # subtle border
TEXT_WHITE = (230, 230, 240)
TEXT_DIM = (140, 140, 170)
TEXT_YELLOW = (254, 231, 92)
TEXT_RED = (237, 66, 69)
TEXT_GREEN = (87, 242, 135)
TEXT_ORANGE = (255, 165, 0)
TEXT_BLURPLE = (88, 101, 242)

SHELL_LIVE_COLOR = (237, 66, 69)     # red
SHELL_BLANK_COLOR = (88, 101, 242)   # blurple
SHELL_UNKNOWN_COLOR = (50, 50, 75)   # dark gray
SHELL_BORDER = (80, 80, 120)

HP_BAR_BG = (40, 40, 65)
HP_BAR_FULL = (87, 242, 135)    # green
HP_BAR_MID = (254, 231, 92)     # yellow
HP_BAR_LOW = (237, 66, 69)      # red

ITEM_COLORS = {
    "magnifier": (255, 200, 50),
    "phone": (100, 200, 255),
    "cigar": (180, 120, 60),
    "beer": (200, 170, 50),
    "knife": (220, 60, 60),
    "handcuffs": (150, 150, 180),
    "sawed": (180, 140, 80),
}

ITEM_EMOJI = {
    "magnifier": "🔍",
    "phone": "📱",
    "cigar": "🚬",
    "beer": "🍺",
    "knife": "🔪",
    "handcuffs": "⛓",
    "sawed": "🪚",
}

ITEM_NAMES = {
    "magnifier": "PEEK",
    "phone": "REVEAL",
    "cigar": "+1HP",
    "beer": "EJECT",
    "knife": "x2",
    "handcuffs": "SKIP",
    "sawed": "SHUFFLE",
}


def _get_font(size):
    """Get a monospace or sans-serif font. Falls back to default if unavailable."""
    font_paths = [
        "C:/Windows/Fonts/consola.ttf",     # Windows Consolas
        "C:/Windows/Fonts/segoeui.ttf",      # Windows Segoe UI
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",  # Linux
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/System/Library/Fonts/Menlo.ttc",   # macOS
        "/System/Library/Fonts/Helvetica.ttc",
    ]
    for path in font_paths:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                continue
    return ImageFont.load_default()


def _draw_rounded_rect(draw, bbox, radius, fill, outline=None):
    """Draw a rounded rectangle."""
    x0, y0, x1, y1 = bbox
    draw.rounded_rectangle(bbox, radius=radius, fill=fill, outline=outline)


def _hp_bar_color(ratio):
    """Return HP bar color based on remaining ratio."""
    if ratio > 0.5:
        return HP_BAR_FULL
    elif ratio > 0.25:
        return HP_BAR_MID
    else:
        return HP_BAR_LOW


class GameState:
    """Simple data container for the renderer."""

    def __init__(self):
        self.round_num = 1
        self.max_rounds = 3
        self.current_turn = ""          # display name of whose turn

        # Player 1
        self.p1_name = "Player 1"
        self.p1_hp = 2
        self.p1_max_hp = 2
        self.p1_powerups = []           # list of powerup string IDs
        self.p1_knife_active = False

        # Player 2 (or "Dealer")
        self.p2_name = "Dealer"
        self.p2_hp = 2
        self.p2_max_hp = 2
        self.p2_powerups = []
        self.p2_knife_active = False

        # Cylinder
        self.chambers = []              # list of SHELL_LIVE / SHELL_BLANK
        self.revealed = []              # parallel bool list

        # Buffs
        self.p1_cuffs_on_p2 = 0         # p2 skips N turns
        self.p2_cuffs_on_p1 = 0         # p1 skips N turns

        # Footer text
        self.footer = ""


def render_game_board(state: GameState) -> Image.Image:
    """Render a full game board image from the current game state."""
    img = Image.new("RGB", (WIDTH, HEIGHT), BG)
    draw = ImageDraw.Draw(img)

    font_title = _get_font(22)
    font_name = _get_font(18)
    font_hp = _get_font(16)
    font_small = _get_font(13)
    font_shell = _get_font(14)
    font_item = _get_font(11)

    y = 15

    # ---- Title bar --------------------------------------------------------
    _draw_rounded_rect(draw, (10, y, WIDTH - 10, y + 40), 8, PANEL_BG, BORDER)
    title = f"BUCKSHOT ROULETTE  —  Round {state.round_num}/{state.max_rounds}"
    draw.text((WIDTH // 2, y + 20), title, fill=TEXT_YELLOW, font=font_title, anchor="mm")

    turn_color = TEXT_GREEN if state.current_turn == state.p1_name else TEXT_ORANGE
    turn_text = f"▶ {state.current_turn}'s turn"
    draw.text((WIDTH - 30, y + 20), turn_text, fill=turn_color, font=font_name, anchor="rm")
    y += 55

    # ---- HP bars ----------------------------------------------------------
    hp_y = y
    hp_height = 50

    # Player 1
    _draw_rounded_rect(draw, (10, hp_y, WIDTH // 2 - 15, hp_y + hp_height), 8, PANEL_BG, BORDER)
    draw.text((25, hp_y + 12), state.p1_name, fill=TEXT_WHITE, font=font_name)
    p1_ratio = state.p1_hp / max(state.p1_max_hp, 1)
    bar_x0, bar_y0 = 25, hp_y + 32
    bar_x1 = WIDTH // 2 - 35
    bar_y1 = bar_y0 + 14
    _draw_rounded_rect(draw, (bar_x0, bar_y0, bar_x1, bar_y1), 5, HP_BAR_BG)
    if state.p1_hp > 0:
        fill_w = int((bar_x1 - bar_x0) * p1_ratio)
        _draw_rounded_rect(draw, (bar_x0, bar_y0, bar_x0 + fill_w, bar_y1), 5, _hp_bar_color(p1_ratio))
    hp_text = f"{state.p1_hp}/{state.p1_max_hp}"
    draw.text((bar_x1 + 8, bar_y0 + 7), hp_text, fill=TEXT_WHITE, font=font_hp, anchor="lm")

    # Player 2
    _draw_rounded_rect(draw, (WIDTH // 2 + 15, hp_y, WIDTH - 10, hp_y + hp_height), 8, PANEL_BG, BORDER)
    draw.text((WIDTH // 2 + 30, hp_y + 12), state.p2_name, fill=TEXT_WHITE, font=font_name)
    p2_ratio = state.p2_hp / max(state.p2_max_hp, 1)
    bar2_x0 = WIDTH // 2 + 30
    bar2_x1 = WIDTH - 50
    _draw_rounded_rect(draw, (bar2_x0, bar_y0, bar2_x1, bar_y1), 5, HP_BAR_BG)
    if state.p2_hp > 0:
        fill_w2 = int((bar2_x1 - bar2_x0) * p2_ratio)
        _draw_rounded_rect(draw, (bar2_x0, bar_y0, bar2_x0 + fill_w2, bar_y1), 5, _hp_bar_color(p2_ratio))
    hp_text2 = f"{state.p2_hp}/{state.p2_max_hp}"
    draw.text((bar2_x1 + 8, bar_y0 + 7), hp_text2, fill=TEXT_WHITE, font=font_hp, anchor="lm")

    y += hp_height + 20

    # ---- Cylinder ---------------------------------------------------------
    cyl_y = y
    cyl_height = 120
    _draw_rounded_rect(draw, (10, cyl_y, WIDTH - 10, cyl_y + cyl_height), 8, PANEL_BG, BORDER)
    draw.text((WIDTH // 2, cyl_y + 15), "CYLINDER", fill=TEXT_DIM, font=font_small, anchor="mt")

    chambers = state.chambers
    revealed = state.revealed
    n = len(chambers)
    if n > 0:
        shell_size = 48
        gap = 12
        total_w = n * shell_size + (n - 1) * gap
        start_x = (WIDTH - total_w) // 2
        shell_cy = cyl_y + 65

        for i in range(n):
            sx = start_x + i * (shell_size + gap)
            sy = shell_cy - shell_size // 2

            if revealed[i]:
                if chambers[i] == 1:  # SHELL_LIVE
                    color = SHELL_LIVE_COLOR
                    label = "●"
                    label_color = (255, 200, 200)
                else:
                    color = SHELL_BLANK_COLOR
                    label = "○"
                    label_color = (200, 200, 255)
            else:
                color = SHELL_UNKNOWN_COLOR
                label = "?"
                label_color = TEXT_DIM

            # Draw shell
            _draw_rounded_rect(draw, (sx, sy, sx + shell_size, sy + shell_size), 8, color, SHELL_BORDER)
            draw.text((sx + shell_size // 2, sy + shell_size // 2), label, fill=label_color, font=font_shell, anchor="mm")

            # Arrow on last shell (next to fire)
            if i == n - 1:
                arrow_x = sx + shell_size + 4
                draw.text((arrow_x, shell_cy), "▶", fill=TEXT_YELLOW, font=font_shell, anchor="lm")

    y += cyl_height + 20

    # ---- Inventories ------------------------------------------------------
    inv_y = y
    inv_height = 80
    _draw_rounded_rect(draw, (10, inv_y, WIDTH // 2 - 15, inv_y + inv_height), 8, PANEL_BG, BORDER)
    _draw_rounded_rect(draw, (WIDTH // 2 + 15, inv_y, WIDTH - 10, inv_y + inv_height), 8, PANEL_BG, BORDER)

    draw.text((25, inv_y + 8), f"{state.p1_name}'s Items", fill=TEXT_DIM, font=font_small)
    draw.text((WIDTH // 2 + 30, inv_y + 8), f"{state.p2_name}'s Items", fill=TEXT_DIM, font=font_small)

    # P1 items
    if state.p1_powerups:
        item_x = 25
        item_y = inv_y + 28
        for item in state.p1_powerups[:7]:  # max 7 visible
            color = ITEM_COLORS.get(item, TEXT_DIM)
            name = ITEM_NAMES.get(item, "?")
            _draw_rounded_rect(draw, (item_x, item_y, item_x + 48, item_y + 38), 5, color)
            draw.text((item_x + 24, item_y + 12), name, fill=(255, 255, 255), font=font_item, anchor="mm")
            # Knife indicator
            if item == "knife" and state.p1_knife_active:
                draw.text((item_x + 24, item_y + 28), "ACTIVE", fill=TEXT_YELLOW, font=font_item, anchor="mm")
            item_x += 56
    else:
        draw.text((25, inv_y + 40), "—", fill=TEXT_DIM, font=font_hp, anchor="lt")

    # P2 items
    if state.p2_powerups:
        item_x = WIDTH // 2 + 30
        item_y = inv_y + 28
        for item in state.p2_powerups[:7]:
            color = ITEM_COLORS.get(item, TEXT_DIM)
            name = ITEM_NAMES.get(item, "?")
            _draw_rounded_rect(draw, (item_x, item_y, item_x + 48, item_y + 38), 5, color)
            draw.text((item_x + 24, item_y + 12), name, fill=(255, 255, 255), font=font_item, anchor="mm")
            if item == "knife" and state.p2_knife_active:
                draw.text((item_x + 24, item_y + 28), "ACTIVE", fill=TEXT_YELLOW, font=font_item, anchor="mm")
            item_x += 56
    else:
        draw.text((WIDTH // 2 + 30, inv_y + 40), "—", fill=TEXT_DIM, font=font_hp, anchor="lt")

    y += inv_height + 15

    # ---- Buffs / Flags ----------------------------------------------------
    flags = []
    if state.p1_knife_active:
        flags.append(f"🔪 {state.p1_name}: next live = 2 dmg")
    if state.p2_knife_active:
        flags.append(f"🔪 {state.p2_name}: next live = 2 dmg")
    if state.p1_cuffs_on_p2:
        flags.append(f"⛓ {state.p2_name} skips {state.p1_cuffs_on_p2} turn(s)")
    if state.p2_cuffs_on_p1:
        flags.append(f"⛓ {state.p1_name} skips {state.p2_cuffs_on_p1} turn(s)")

    if flags:
        flag_y = y
        _draw_rounded_rect(draw, (10, flag_y, WIDTH - 10, flag_y + 20 + len(flags) * 18), 8, PANEL_BG, BORDER)
        for fi, flag in enumerate(flags):
            draw.text((25, flag_y + 10 + fi * 18), flag, fill=TEXT_YELLOW, font=font_small)
        y = flag_y + 25 + len(flags) * 18

    # ---- Footer -----------------------------------------------------------
    footer_text = state.footer or "🔍 peek  📱 reveal  🚬 +1HP  🍺 eject  🔪 x2  ⛓ skip  🪚 shuffle"
    _draw_rounded_rect(draw, (10, HEIGHT - 30, WIDTH - 10, HEIGHT - 5), 5, PANEL_BG)
    draw.text((WIDTH // 2, HEIGHT - 17), footer_text, fill=TEXT_DIM, font=font_item, anchor="mm")

    return img


def render_to_bytes(state: GameState, fmt="PNG") -> io.BytesIO:
    """Render and return as a BytesIO buffer suitable for Discord File."""
    img = render_game_board(state)
    buf = io.BytesIO()
    img.save(buf, format=fmt)
    buf.seek(0)
    return buf
