"""Buckshot Roulette — Discord port using real Buckshot Roulette rules.

Turn logic (the ONLY case of an extra turn is blank-self):
  - Live shell at opponent  -> opponent -1 HP, turn passes to opponent
  - Live shell at self      -> you -1 HP,      turn passes to opponent
  - Blank shell at opponent -> no damage,      turn passes to opponent
  - Blank shell at self     -> no damage,      you GO AGAIN (extra turn)

HP scaling:
  Round 1 = 2 HP, Round 2 = 4 HP, Round 3 = 5 HP.

Powerups (7 total):
  - Magnifying glass: peek the CURRENT (next-to-fire) shell.
  - Phone:            reveal a RANDOM unrevealed shell in the cylinder.
  - Cigar:            +1 HP, capped at the round's max HP.
  - Beer:             eject the CURRENT shell without firing.
  - Knife:            your NEXT live shot deals 2 damage instead of 1.
  - Handcuffs:        opponent skips their next turn.
  - Sawed-off:        shuffle the cylinder (re-randomize remaining shells).

Cylinder is ANONYMOUS — shells appear as ⬛ (unknown).
Use 🔍 magnifier to peek the current shell, or 📱 phone to reveal a random one.

Items per round:
  Round 1 = 0 items, Round 2 = 2 items each, Round 3 = 4 items each.
"""

import random
import discord
from discord.ext import commands
import asyncio

NARRATION_TTL = 4.0
INTRO_TTL = 4.0

# ---- Powerup IDs -----------------------------------------------------------
P_MAG = "magnifier"
P_PHONE = "phone"
P_CIGAR = "cigar"
P_BEER = "beer"
P_KNIFE = "knife"
P_CUFFS = "handcuffs"
P_SAWED = "sawed"
ALL_POWERUPS = [P_MAG, P_PHONE, P_CIGAR, P_BEER, P_KNIFE, P_CUFFS, P_SAWED]

POWERUP_EMOJI = {
    P_MAG: "🔍",
    P_PHONE: "📱",
    P_CIGAR: "🚬",
    P_BEER: "🍺",
    P_KNIFE: "🔪",
    P_CUFFS: "⛓️",
    P_SAWED: "🪚",
}

POWERUP_DESC = {
    P_MAG: "Peek current shell",
    P_PHONE: "Reveal random shell",
    P_CIGAR: "+1 HP",
    P_BEER: "Eject current shell",
    P_KNIFE: "Next live shot deals 2",
    P_CUFFS: "Opponent skips next turn",
    P_SAWED: "Shuffle cylinder",
}

SHELL_LIVE = 1
SHELL_BLANK = 0


async def narrate(ctx, text, color=discord.Color.default()):
    """Short one-line embed that auto-deletes after NARRATION_TTL seconds."""
    embed = discord.Embed(description=text, color=color)
    await ctx.send(embed=embed, delete_after=NARRATION_TTL)


def hp_bar(hp, max_hp):
    """⚡ for current HP, · for missing."""
    return "⚡" * max(0, hp) + "·" * max(0, max_hp - hp)


def chamber_visual(chambers, revealed):
    """Render cylinder with anonymous shells.

    Revealed shells show 🟥 (live) or 🦆 (blank).
    Unknown shells show ⬛. The NEXT-to-fire shell is on the right with ➤.
    """
    if not chambers:
        return "_(empty)_"
    parts = []
    for i, shell in enumerate(chambers):
        if revealed[i]:
            parts.append("🟥" if shell == SHELL_LIVE else "🟦")
        else:
            parts.append("⬛")
    parts[-1] = f"➤{parts[-1]}"
    return " ".join(parts)


def refill_chambers():
    """2-8 shells, at least one live + one blank, then shuffle."""
    n = random.randint(2, 8)
    chambers = [SHELL_LIVE, SHELL_BLANK]
    chambers += [random.choice([SHELL_LIVE, SHELL_BLANK]) for _ in range(n - 2)]
    random.shuffle(chambers)
    return chambers


def max_hp_for_round(round_num):
    """Real Buckshot: 2 / 4 / 5."""
    return [0, 2, 4, 5][round_num]


def items_per_round(round_num):
    """0 / 2 / 4 items each side per round."""
    return [0, 0, 2, 4][round_num]


def resolve_shell(shell, target):
    """Apply real Buckshot turn logic."""
    if shell == SHELL_LIVE:
        return target, True
    else:
        if target == 'self':
            return None, False
        else:
            return None, True


# ---------------------------------------------------------------------------
# Views
# ---------------------------------------------------------------------------

class ActionView(discord.ui.View):
    """Shown on a player's turn: pick target."""
    def __init__(self, author, has_powerups):
        super().__init__(timeout=30.0)
        self.author = author
        self.choice = None
        if not has_powerups:
            for item in self.children:
                if getattr(item, 'custom_id', None) == 'powerup':
                    item.disabled = True

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        return interaction.user == self.author

    async def _cleanup(self):
        if self.message is not None:
            try:
                await self.message.delete()
            except (discord.NotFound, discord.HTTPException):
                pass

    async def on_timeout(self):
        for item in self.children:
            item.disabled = True
        await self._cleanup()

    async def _respond(self, interaction, choice):
        await interaction.response.defer()
        await self._cleanup()
        self.choice = choice
        self.stop()

    @discord.ui.button(label="Shoot Self", style=discord.ButtonStyle.grey, custom_id="self")
    async def self_button(self, interaction, button):
        await self._respond(interaction, "self")

    @discord.ui.button(label="Shoot Dealer", style=discord.ButtonStyle.red, custom_id="enemy")
    async def enemy_button(self, interaction, button):
        await self._respond(interaction, "enemy")

    @discord.ui.button(label="Use Item", style=discord.ButtonStyle.blurple, custom_id="powerup")
    async def powerup_button(self, interaction, button):
        await self._respond(interaction, "powerup")


class PowerupView(discord.ui.View):
    """Item picker: one button per held item + Skip."""
    def __init__(self, author, inventory):
        super().__init__(timeout=30.0)
        self.author = author
        self.choice = None
        for item in inventory:
            self.add_item(PowerupButton(item))
        self.add_item(SkipButton())

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        return interaction.user == self.author

    async def _cleanup(self):
        if self.message is not None:
            try:
                await self.message.delete()
            except (discord.NotFound, discord.HTTPException):
                pass

    async def on_timeout(self):
        for item in self.children:
            item.disabled = True
        await self._cleanup()


class PowerupButton(discord.ui.Button):
    def __init__(self, item):
        self.item_name = item
        super().__init__(
            label=f"{POWERUP_EMOJI[item]} {item.capitalize()}",
            style=discord.ButtonStyle.blurple,
        )

    async def callback(self, interaction: discord.Interaction):
        await interaction.response.defer()
        if self.view.message is not None:
            try:
                await self.view.message.delete()
            except (discord.NotFound, discord.HTTPException):
                pass
        self.view.choice = self.item_name
        self.view.stop()


class SkipButton(discord.ui.Button):
    def __init__(self):
        super().__init__(label="Skip", style=discord.ButtonStyle.grey)

    async def callback(self, interaction: discord.Interaction):
        await interaction.response.defer()
        if self.view.message is not None:
            try:
                await self.view.message.delete()
            except (discord.NotFound, discord.HTTPException):
                pass
        self.view.choice = "skip"
        self.view.stop()


# ---------------------------------------------------------------------------
# Main game coroutine
# ---------------------------------------------------------------------------

async def play_buckshot(ctx):
    # ----- State ------------------------------------------------------------
    round_num = 1
    player_hp = max_hp_for_round(1)
    dealer_hp = max_hp_for_round(1)
    player_powerups = []
    dealer_powerups = []
    chambers = []
    revealed = []  # parallel bool list — True = shell type is known

    player_knife_active = False
    dealer_knife_active = False
    player_cuffs_on_dealer = 0
    dealer_cuffs_on_player = 0

    status_msg = None

    def whose_turn_label():
        return "Your turn" if current_player == 'player' else "Dealer's turn"

    def build_status_embed():
        max_hp = max_hp_for_round(round_num)
        turn = whose_turn_label()
        embed = discord.Embed(
            title=f"BUCKSHOT ROULETTE — Round {round_num}/3 — {turn}",
            color=discord.Color.dark_red(),
        )
        embed.add_field(
            name="HP",
            value=(
                f"**You**     `{hp_bar(player_hp, max_hp)}` {player_hp}/{max_hp}\n"
                f"**Dealer**  `{hp_bar(dealer_hp, max_hp)}` {dealer_hp}/{max_hp}"
            ),
            inline=False,
        )
        embed.add_field(
            name="Cylinder (next on the right)",
            value=chamber_visual(chambers, revealed),
            inline=False,
        )
        pp = " ".join(
            f"{POWERUP_EMOJI[i]}" for i in player_powerups
        ) or "—"
        dp = " ".join(
            f"{POWERUP_EMOJI[i]}" for i in dealer_powerups
        ) or "—"
        flags = []
        if player_knife_active:
            flags.append("🔪 Your next live shot deals **2**")
        if dealer_knife_active:
            flags.append("🔪 Dealer's next live shot deals **2**")
        if player_cuffs_on_dealer:
            flags.append(f"⛓️ Dealer skips **{player_cuffs_on_dealer}** turn(s)")
        if dealer_cuffs_on_player:
            flags.append(f"⛓️ You skip **{dealer_cuffs_on_player}** turn(s)")
        flag_text = "\n".join(flags)
        embed.add_field(
            name=f"Inventory (You: {pp} / Dealer: {dp})",
            value=flag_text or "—",
            inline=False,
        )
        embed.set_footer(
            text="🔍 peek current · 📱 reveal random · 🚬 +1HP · 🍺 eject · 🔪 x2 live · ⛓️ skip · 🪚 shuffle"
        )
        return embed

    async def safe_edit_status():
        nonlocal status_msg
        new_embed = build_status_embed()
        if status_msg is None:
            status_msg = await ctx.send(embed=new_embed)
            return
        try:
            await status_msg.edit(embed=new_embed)
        except discord.NotFound:
            status_msg = await ctx.send(embed=new_embed)
        except discord.HTTPException:
            await asyncio.sleep(1.2)
            try:
                await status_msg.edit(embed=new_embed)
            except discord.NotFound:
                status_msg = await ctx.send(embed=new_embed)

    # =======================================================================
    # Inner helpers
    # =======================================================================

    async def apply_item(item, shooter):
        """Use an item. shooter is 'player' or 'dealer'."""
        nonlocal \
            player_hp, dealer_hp, \
            player_powerups, dealer_powerups, \
            player_knife_active, dealer_knife_active, \
            player_cuffs_on_dealer, dealer_cuffs_on_player, \
            chambers, revealed
        inventory = player_powerups if shooter == 'player' else dealer_powerups
        if item not in inventory:
            return
        inventory.remove(item)

        verb = "You use" if shooter == 'player' else "Dealer uses"

        if item == P_MAG:
            # Reveal the CURRENT (next-to-fire) shell = last element
            if chambers:
                idx = len(chambers) - 1
                revealed[idx] = True
                if chambers[idx] == SHELL_LIVE:
                    await narrate(ctx, f"{verb} 🔍 — next shell is **LIVE**.", discord.Color.orange())
                else:
                    await narrate(ctx, f"{verb} 🔍 — next shell is **BLANK**.", discord.Color.green())
            else:
                await narrate(ctx, f"{verb} 🔍 — cylinder empty.", discord.Color.greyple())

        elif item == P_PHONE:
            # Reveal a random UNREVEALED shell
            unrevealed = [i for i, r in enumerate(revealed) if not r]
            if unrevealed:
                idx = random.choice(unrevealed)
                revealed[idx] = True
                shell_type = "LIVE" if chambers[idx] == SHELL_LIVE else "BLANK"
                pos = len(chambers) - idx  # position from next-to-fire (1 = current)
                if pos == 1:
                    await narrate(ctx, f"{verb} 📱 — the **current** shell is **{shell_type}**!", discord.Color.orange() if chambers[idx] == SHELL_LIVE else discord.Color.green())
                else:
                    await narrate(ctx, f"{verb} 📱 — shell #{pos} from firing is **{shell_type}**.", discord.Color.orange() if chambers[idx] == SHELL_LIVE else discord.Color.green())
            else:
                await narrate(ctx, f"{verb} 📱 — all shells already revealed!", discord.Color.greyple())

        elif item == P_CIGAR:
            target_hp = player_hp if shooter == 'player' else dealer_hp
            cap = max_hp_for_round(round_num)
            if target_hp < cap:
                if shooter == 'player':
                    player_hp = target_hp + 1
                else:
                    dealer_hp = target_hp + 1
                await narrate(ctx, f"{verb} 🚬 — +1 HP.", discord.Color.green())
            else:
                await narrate(ctx, f"{verb} 🚬 — already at max HP.", discord.Color.yellow())

        elif item == P_BEER:
            if chambers:
                ejected = chambers.pop()
                revealed.pop()
                kind = "live" if ejected == SHELL_LIVE else "blank"
                await narrate(ctx, f"{verb} 🍺 — ejected the {kind} shell.", discord.Color.green())
            else:
                await narrate(ctx, f"{verb} 🍺 — cylinder empty.", discord.Color.greyple())

        elif item == P_KNIFE:
            if shooter == 'player':
                player_knife_active = True
            else:
                dealer_knife_active = True
            await narrate(ctx, f"{verb} 🔪 — next live shot deals 2.", discord.Color.red())

        elif item == P_CUFFS:
            if shooter == 'player':
                player_cuffs_on_dealer += 1
                await narrate(ctx, f"{verb} ⛓️ — dealer skips next turn.", discord.Color.blurple())
            else:
                dealer_cuffs_on_player += 1
                await narrate(ctx, f"{verb} ⛓️ — you skip next turn.", discord.Color.blurple())

        elif item == P_SAWED:
            # Shuffle shells AND their revealed status together
            combined = list(zip(chambers, revealed))
            random.shuffle(combined)
            chambers = [c for c, _ in combined]
            revealed = [r for _, r in combined]
            await narrate(ctx, f"{verb} 🪚 — cylinder shuffled.", discord.Color.greyple())

    async def fire_shell(target, shooter):
        """Fire the next shell. Returns the next 'current_player'."""
        nonlocal \
            player_hp, dealer_hp, \
            player_knife_active, dealer_knife_active, \
            revealed

        if not chambers:
            await reload_mid_round()
            if not chambers:
                return 'player' if shooter == 'dealer' else 'dealer'

        shell = chambers.pop()
        revealed.pop()
        damage_to, swap = resolve_shell(shell, target)
        who = "You" if shooter == 'player' else "Dealer"
        target_word = "yourself" if target == 'self' else ("the dealer" if shooter == 'player' else "you")

        if shell == SHELL_LIVE:
            knife_active = (shooter == 'player' and player_knife_active) or \
                           (shooter == 'dealer' and dealer_knife_active)
            damage = 2 if knife_active else 1

            if shooter == 'player':
                player_knife_active = False
            else:
                dealer_knife_active = False

            if damage_to == 'self':
                if shooter == 'player':
                    player_hp = max(0, player_hp - damage)
                else:
                    dealer_hp = max(0, dealer_hp - damage)
                await narrate(
                    ctx,
                    f"💥 {who} fire{'s' if shooter == 'dealer' else ''} at {target_word} — LIVE. -{damage} HP.",
                    discord.Color.red(),
                )
            else:
                if shooter == 'player':
                    dealer_hp = max(0, dealer_hp - damage)
                else:
                    player_hp = max(0, player_hp - damage)
                await narrate(
                    ctx,
                    f"💥 {who} fire{'s' if shooter == 'dealer' else ''} at {target_word} — LIVE. -{damage} HP.",
                    discord.Color.red(),
                )
        else:
            if target == 'self':
                await narrate(
                    ctx,
                    f"*click* {who} fire{'s' if shooter == 'dealer' else ''} at {target_word} — BLANK. Extra turn.",
                    discord.Color.green(),
                )
            else:
                await narrate(
                    ctx,
                    f"*click* {who} fire{'s' if shooter == 'dealer' else ''} at {target_word} — BLANK.",
                    discord.Color.greyple(),
                )

        next_player = ('dealer' if shooter == 'player' else 'player') if swap else shooter
        return next_player

    async def reload_mid_round():
        """Cylinder empty mid-round: refill and (round 2+) give new items."""
        nonlocal chambers, revealed, player_powerups, dealer_powerups
        chambers = refill_chambers()
        revealed = [False] * len(chambers)
        n = items_per_round(round_num)
        if n > 0:
            player_powerups = (player_powerups + random.sample(ALL_POWERUPS, n))[:8]
            dealer_powerups = (dealer_powerups + random.sample(ALL_POWERUPS, n))[:8]
        live_ct = chambers.count(SHELL_LIVE)
        blank_ct = chambers.count(SHELL_BLANK)
        await ctx.send(
            embed=discord.Embed(
                title="Cylinder reloaded",
                description=(
                    f"{live_ct} live, {blank_ct} blank — all unknown."
                ),
                color=discord.Color.dark_red(),
            ),
            delete_after=3.0,
        )

    # ----- Dealer AI ----------------------------------------------------
    async def dealer_ai_decide():
        """Decide which item (if any) the dealer uses this turn."""
        nonlocal dealer_powerups

        # Priority 1: critical HP -> cigar.
        if dealer_hp <= 1 and P_CIGAR in dealer_powerups:
            return P_CIGAR

        # Priority 2: peek current shell (magnifier).
        if P_MAG in dealer_powerups and chambers:
            return P_MAG

        # Priority 3: reveal a random shell (phone) — useful early.
        if P_PHONE in dealer_powerups and chambers:
            unrevealed_count = sum(1 for r in revealed if not r)
            if unrevealed_count >= 2:
                return P_PHONE

        # Priority 4: knife to amplify damage.
        if P_KNIFE in dealer_powerups and player_hp == 1:
            return P_KNIFE

        # Priority 5: handcuffs if player is low.
        if P_CUFFS in dealer_powerups and player_hp <= 2:
            return P_CUFFS

        return None

    async def dealer_pick_target():
        """Pick self/enemy target. Reads the actual shell type (AI always knows)."""
        if not chambers:
            return 'enemy'
        next_shell = chambers[-1]
        if next_shell == SHELL_BLANK:
            has_saved_advantage = (
                P_KNIFE in dealer_powerups
                or P_CUFFS in dealer_powerups
                or P_SAWED in dealer_powerups
            )
            return 'self' if has_saved_advantage else 'enemy'
        else:
            return 'enemy'

    # ----- Intro ------------------------------------------------------------
    await ctx.send(
        embed=discord.Embed(
            title="BUCKSHOT ROULETTE",
            description=(
                "**You vs The Dealer.** 3 rounds. Survive.\n\n"
                "The cylinder is **anonymous** — you can't see which shells are live or blank.\n"
                "Use 🔍 **magnifier** to peek the current shell, or 📱 **phone** to reveal a random one.\n\n"
                "🔴 **Live** shells deal damage and pass the turn.\n"
                "🔵 **Blank** shells deal no damage. Only shooting yourself "
                "with a blank gives you another turn.\n\n"
                "First to 0 HP at end of round loses."
            ),
            color=discord.Color.dark_red(),
        ),
        delete_after=INTRO_TTL,
    )
    await asyncio.sleep(1.0)

    # ----- Round loop -------------------------------------------------------
    current_player = 'player'
    round_over = False

    while round_num <= 3 and not round_over:
        max_hp = max_hp_for_round(round_num)
        player_hp = max_hp
        dealer_hp = max_hp
        player_knife_active = False
        dealer_knife_active = False
        player_cuffs_on_dealer = 0
        dealer_cuffs_on_player = 0

        chambers = refill_chambers()
        revealed = [False] * len(chambers)
        n = items_per_round(round_num)
        if n > 0:
            new_items = random.sample(ALL_POWERUPS, n)
            player_powerups = (player_powerups + list(new_items))[:8]
            new_items = random.sample(ALL_POWERUPS, n)
            dealer_powerups = (dealer_powerups + list(new_items))[:8]

        # Brief flash showing live/blank count (deleted quickly so players can't memorize)
        live_ct = chambers.count(SHELL_LIVE)
        blank_ct = chambers.count(SHELL_BLANK)
        await ctx.send(
            embed=discord.Embed(
                title=f"Round {round_num} starts",
                description=(
                    f"HP {max_hp}. "
                    f"{live_ct} live, {blank_ct} blank — {len(chambers)} shells total. "
                    f"You start."
                ),
                color=discord.Color.dark_red(),
            ),
            delete_after=3.0,
        )
        await safe_edit_status()

        # ----- Turn loop --------------------------------------------------
        while True:
            if player_hp <= 0 or dealer_hp <= 0:
                break

            # Cuffs: skip a player.
            if current_player == 'player' and dealer_cuffs_on_player > 0:
                dealer_cuffs_on_player -= 1
                await narrate(
                    ctx,
                    f"⛓️ You're cuffed — you skip a turn. ({dealer_cuffs_on_player} left)",
                    discord.Color.greyple(),
                )
                current_player = 'dealer'
                await safe_edit_status()
                continue
            if current_player == 'dealer' and player_cuffs_on_dealer > 0:
                player_cuffs_on_dealer -= 1
                await narrate(
                    ctx,
                    f"⛓️ Dealer is cuffed — skips a turn. ({player_cuffs_on_dealer} left)",
                    discord.Color.greyple(),
                )
                current_player = 'player'
                await safe_edit_status()
                continue

            if current_player == 'player':
                # ----- Player's turn: optional item, then target --------
                if round_num >= 2 and player_powerups:
                    view = ActionView(ctx.author, has_powerups=True)
                    view.message = await ctx.send(
                        embed=discord.Embed(
                            description="Your turn. Pick a target or use an item.",
                            color=discord.Color.blue(),
                        ),
                        view=view,
                    )
                    await view.wait()
                    if not view.choice:
                        await narrate(
                            ctx,
                            "⏱️ You hesitated. Dealer takes a free shot at you.",
                            discord.Color.greyple(),
                        )
                        if chambers:
                            shell = chambers.pop()
                            revealed.pop()
                            dmg_target, swap = resolve_shell(shell, 'enemy')
                            if dmg_target == 'enemy':
                                player_hp = max(0, player_hp - 1)
                                await narrate(ctx, "💥 Dealer fires — you take 1.", discord.Color.red())
                            else:
                                await narrate(ctx, "*click* blank.", discord.Color.greyple())
                        current_player = 'dealer'
                        await safe_edit_status()
                        continue

                    if view.choice == 'powerup':
                        pu_view = PowerupView(ctx.author, player_powerups)
                        pu_view.message = await ctx.send(
                            embed=discord.Embed(
                                description=(
                                    "Pick an item or Skip.\n"
                                    f"You have: {' '.join(POWERUP_EMOJI[i] for i in player_powerups)}"
                                ),
                                color=discord.Color.blue(),
                            ),
                            view=pu_view,
                        )
                        await pu_view.wait()

                        if pu_view.choice and pu_view.choice != 'skip':
                            item = pu_view.choice
                            await apply_item(item, shooter='player')
                            await safe_edit_status()

                # Target choice
                view = ActionView(ctx.author, has_powerups=bool(player_powerups) and round_num >= 2)
                view.message = await ctx.send(
                    embed=discord.Embed(
                        description="Pick a target.",
                        color=discord.Color.blue(),
                    ),
                    view=view,
                )
                await view.wait()
                if not view.choice:
                    await narrate(
                        ctx,
                        "⏱️ You hesitated. Dealer takes a free shot.",
                        discord.Color.greyple(),
                    )
                    current_player = 'dealer'
                    await safe_edit_status()
                    continue
                if view.choice == 'powerup':
                    await narrate(ctx, "You have no items.", discord.Color.greyple())
                    continue

                current_player = await fire_shell(view.choice, shooter='player')
                await safe_edit_status()
                if not chambers and player_hp > 0 and dealer_hp > 0:
                    await reload_mid_round()

            else:
                # ----- Dealer's turn ---------------------------------
                await asyncio.sleep(1.2)

                if round_num >= 2 and dealer_powerups:
                    choice = await dealer_ai_decide()
                    if choice is not None:
                        item = choice
                        await apply_item(item, shooter='dealer')
                        await safe_edit_status()

                target = await dealer_pick_target()
                if player_hp <= 0 or dealer_hp <= 0:
                    break
                current_player = await fire_shell(target, shooter='dealer')
                await safe_edit_status()
                if not chambers and player_hp > 0 and dealer_hp > 0:
                    await reload_mid_round()

        # ----- End of round ----------------------------------------------
        if player_hp <= 0:
            await ctx.send(
                embed=discord.Embed(
                    title=f"💀 You lost round {round_num}.",
                    description="Game over.",
                    color=discord.Color.dark_red(),
                ),
            )
            await safe_edit_status()
            round_over = True
            break
        if dealer_hp <= 0:
            round_num += 1
            if round_num > 3:
                break
            await ctx.send(
                embed=discord.Embed(
                    title=f"🏆 You won round {round_num - 1}.",
                    description=f"Round {round_num} coming up — HP goes to {max_hp_for_round(round_num)}.",
                    color=discord.Color.green(),
                ),
            )
            current_player = 'player'

    # ----- Finale ----------------------------------------------------------
    if not round_over:
        await ctx.send(
            embed=discord.Embed(
                title="🎉 YOU SURVIVED.",
                description="All three rounds cleared. The dealer falls.",
                color=discord.Color.gold(),
            ),
        )
        await safe_edit_status()
