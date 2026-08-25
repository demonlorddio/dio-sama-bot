# Game Assets

Drop PNG images here. The renderer uses them when available, falls back to drawn versions otherwise.

## `guns/`
- `shotgun.png` — Main shotgun image (center of table, ~400x80px recommended)
- `shotgun_ejected.png` — Shotgun with ejection port open (optional)

## `powerups/`
These replace the drawn card icons. Size: ~128x128px each, transparent PNG.

| Filename        | Item         |
|-----------------|--------------|
| `magnifier.png` | 🔍 Magnifier |
| `phone.png`     | 📱 Phone     |
| `cigar.png`     | 🚬 Cigar     |
| `beer.png`      | 🍺 Beer      |
| `knife.png`     | 🔪 Knife     |
| `handcuffs.png` | ⛓ Handcuffs  |
| `sawed.png`     | 🪚 Sawed-off |

## `misc/`
- `table_bg.png` — Table background texture (~1100x650px)
- `shell_live.png` — Live shell (~40x80px)
- `shell_blank.png` — Blank shell (~40x80px)
- `shell_unknown.png` — Unknown shell (~40x80px)
- `hp_bolt_on.png` — Active HP bolt (~32x32px)
- `hp_bolt_off.png` — Depleted HP bolt (~32x32px)
- `logo.png` — Game logo/branding (optional)

## Tips
- Use transparent PNGs for items so they blend into the table
- Dark/gritty style matches the game's horror aesthetic
- Images are loaded at startup — restart the bot after adding new ones
- If an image is missing, the drawn fallback is used automatically
