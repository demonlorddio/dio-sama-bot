"""Buckshot Roulette Online — 2-player PvP Discord port.

Same rules as buckshot.py but both players are real humans.
Usage: !game buckshot_online @player2

Turn logic:
  - Live shell at opponent  -> opponent -1 HP, turn passes to opponent
  - Live shell at self      -> you -1 HP,      turn passes to opponent
  - Blank shell at opponent -> no damage,      turn passes to opponent
  - Blank shell at self     -> no damage,      you GO AGAIN (extra turn)

Cylinder is anonymous — use magnifier/phone to reveal shells.
"""

import random
import discord
from discord.ext import commands
import asyncio
from game_renderer import GameState, render_to_bytes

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

SHELL_LIVE = 1
SHELL_BLANK = 0


async def narrate(ctx, text, color=discord.Color.default()):
    embed = discord.Embed(description=text, color=color)
    await ctx.send(embed=embed, delete_after=NARRATION_TTL)


def hp_bar(hp, max_hp):
    return "⚡" * max(0, hp) + "·" * max(0, max_hp - hp)


def chamber_visual(chambers, revealed):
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
    n = random.randint(2, 8)
    chambers = [SHELL_LIVE, SHELL_BLANK]
    chambers += [random.choice([SHELL_LIVE, SHELL_BLANK]) for _ in range(n - 2)]
    random.shuffle(chambers)
    return chambers


def max_hp_for_round(round_num):
    return [0, 2, 4, 5][round_num]


def items_per_round(round_num):
    return [0, 0, 2, 4][round_num]


def resolve_shell(shell, target):
    if shell == SHELL_LIVE:
        return target, True
    else:
        if target == 'self':
            return None, False
        else:
            return None, True


# ---------------------------------------------------------------------------
# Views (restricted to the current player only)
# ---------------------------------------------------------------------------

class ActionView(discord.ui.View):
    def __init__(self, author, has_powerups):
        super().__init__(timeout=30.0)
        self.author = author
        self.choice = None
        if not has_powerups:
            for item in self.children:
                if getattr(item, 'custom_id', None) == 'powerup':
                    item.disabled = True

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user != self.author:
            await interaction.response.send_message("Not your turn!", ephemeral=True)
            return False
        return True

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

    @discord.ui.button(label="Shoot Opponent", style=discord.ButtonStyle.red, custom_id="enemy")
    async def enemy_button(self, interaction, button):
        await self._respond(interaction, "enemy")

    @discord.ui.button(label="Use Item", style=discord.ButtonStyle.blurple, custom_id="powerup")
    async def powerup_button(self, interaction, button):
        await self._respond(interaction, "powerup")


class PowerupView(discord.ui.View):
    def __init__(self, author, inventory):
        super().__init__(timeout=30.0)
        self.author = author
        self.choice = None
        for item in inventory:
            self.add_item(PowerupButton(item))
        self.add_item(SkipButton())

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user != self.author:
            await interaction.response.send_message("Not your turn!", ephemeral=True)
            return False
        return True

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

async def play_buckshot_online(ctx, opponent: discord.Member):
    """2-player PvP buckshot roulette."""
    # ----- Validate ---------------------------------------------------------
    if opponent == ctx.author:
        await ctx.send("You can't play against yourself!")
        return
    if opponent.bot:
        await ctx.send("You can't play against a bot!")
        return

    # ----- State ------------------------------------------------------------
    round_num = 1
    p1_hp = max_hp_for_round(1)
    p2_hp = max_hp_for_round(1)
    p1_powerups = []
    p2_powerups = []
    chambers = []
    revealed = []

    p1_knife_active = False
    p2_knife_active = False
    p1_cuffs_on_p2 = 0
    p2_cuffs_on_p1 = 0

    status_msg = None

    # Map player key -> member and state accessors
    players = {
        'p1': ctx.author,
        'p2': opponent,
    }

    def hp_of(key):
        return p1_hp if key == 'p1' else p2_hp

    def set_hp(key, val):
        nonlocal p1_hp, p2_hp
        if key == 'p1':
            p1_hp = val
        else:
            p2_hp = val

    def powerups_of(key):
        return p1_powerups if key == 'p1' else p2_powerups

    def knife_of(key):
        return p1_knife_active if key == 'p1' else p2_knife_active

    def set_knife(key, val):
        nonlocal p1_knife_active, p2_knife_active
        if key == 'p1':
            p1_knife_active = val
        else:
            p2_knife_active = val

    def cuffs_on(key):
        """How many turns `key` must skip."""
        return p2_cuffs_on_p1 if key == 'p1' else p1_cuffs_on_p2

    def add_cuffs_on(target_key, amt):
        nonlocal p1_cuffs_on_p2, p2_cuffs_on_p1
        if target_key == 'p1':
            p2_cuffs_on_p1 += amt
        else:
            p1_cuffs_on_p2 += amt

    def opponent_of(key):
        return 'p2' if key == 'p1' else 'p1'

    def build_game_state(current_key):
        """Build a GameState object for the image renderer."""
        gs = GameState()
        gs.round_num = round_num
        gs.max_rounds = 3
        gs.current_turn = players[current_key].display_name
        gs.p1_name = players['p1'].display_name
        gs.p1_hp = p1_hp
        gs.p1_max_hp = max_hp_for_round(round_num)
        gs.p1_powerups = list(p1_powerups)
        gs.p1_knife_active = p1_knife_active
        gs.p2_name = players['p2'].display_name
        gs.p2_hp = p2_hp
        gs.p2_max_hp = max_hp_for_round(round_num)
        gs.p2_powerups = list(p2_powerups)
        gs.p2_knife_active = p2_knife_active
        gs.chambers = list(chambers)
        gs.revealed = list(revealed)
        gs.p1_cuffs_on_p2 = p1_cuffs_on_p2
        gs.p2_cuffs_on_p1 = p2_cuffs_on_p1
        return gs

    async def safe_edit_status(current_key):
        nonlocal status_msg
        gs = build_game_state(current_key)
        buf = render_to_bytes(gs)
        file = discord.File(buf, filename="board.png")
        embed = discord.Embed(
            color=discord.Color.dark_red(),
            title=f"Round {round_num}/3 — {players[current_key].display_name}'s turn",
        )
        embed.set_image(url="attachment://board.png")
        if status_msg is None:
            status_msg = await ctx.send(embed=embed, file=file)
            return
        try:
            await status_msg.edit(embed=embed, attachments=[file])
        except discord.NotFound:
            status_msg = await ctx.send(embed=embed, file=file)
        except discord.HTTPException:
            await asyncio.sleep(1.2)
            try:
                await status_msg.edit(embed=embed, attachments=[file])
            except discord.NotFound:
                status_msg = await ctx.send(embed=embed, file=file)

    # =======================================================================
    # Inner helpers
    # =======================================================================

    async def apply_item(item, shooter_key):
        nonlocal \
            p1_hp, p2_hp, \
            p1_powerups, p2_powerups, \
            p1_knife_active, p2_knife_active, \
            p1_cuffs_on_p2, p2_cuffs_on_p1, \
            chambers, revealed
        inventory = powerups_of(shooter_key)
        if item not in inventory:
            return
        inventory.remove(item)

        shooter_name = players[shooter_key].display_name
        verb = f"{shooter_name} uses"

        if item == P_MAG:
            if chambers:
                idx = len(chambers) - 1
                revealed[idx] = True
                shell_type = "LIVE" if chambers[idx] == SHELL_LIVE else "BLANK"
                color = discord.Color.orange() if chambers[idx] == SHELL_LIVE else discord.Color.green()
                await narrate(ctx, f"{verb} 🔍 — next shell is **{shell_type}**.", color)
            else:
                await narrate(ctx, f"{verb} 🔍 — cylinder empty.", discord.Color.greyple())

        elif item == P_PHONE:
            unrevealed = [i for i, r in enumerate(revealed) if not r]
            if unrevealed:
                idx = random.choice(unrevealed)
                revealed[idx] = True
                shell_type = "LIVE" if chambers[idx] == SHELL_LIVE else "BLANK"
                pos = len(chambers) - idx
                color = discord.Color.orange() if chambers[idx] == SHELL_LIVE else discord.Color.green()
                if pos == 1:
                    await narrate(ctx, f"{verb} 📱 — the **current** shell is **{shell_type}**!", color)
                else:
                    await narrate(ctx, f"{verb} 📱 — shell #{pos} from firing is **{shell_type}**.", color)
            else:
                await narrate(ctx, f"{verb} 📱 — all shells already revealed!", discord.Color.greyple())

        elif item == P_CIGAR:
            target_hp = hp_of(shooter_key)
            cap = max_hp_for_round(round_num)
            if target_hp < cap:
                set_hp(shooter_key, target_hp + 1)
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
            set_knife(shooter_key, True)
            await narrate(ctx, f"{verb} 🔪 — next live shot deals 2.", discord.Color.red())

        elif item == P_CUFFS:
            target_key = opponent_of(shooter_key)
            add_cuffs_on(target_key, 1)
            target_name = players[target_key].display_name
            await narrate(ctx, f"{verb} ⛓️ — {target_name} skips next turn.", discord.Color.blurple())

        elif item == P_SAWED:
            combined = list(zip(chambers, revealed))
            random.shuffle(combined)
            chambers = [c for c, _ in combined]
            revealed = [r for _, r in combined]
            await narrate(ctx, f"{verb} 🪚 — cylinder shuffled.", discord.Color.greyple())

    async def fire_shell(target, shooter_key):
        nonlocal \
            p1_hp, p2_hp, \
            p1_knife_active, p2_knife_active, \
            revealed

        if not chambers:
            await reload_mid_round()
            if not chambers:
                return opponent_of(shooter_key)

        shell = chambers.pop()
        revealed.pop()
        damage_to, swap = resolve_shell(shell, target)
        shooter_name = players[shooter_key].display_name
        target_word = "themselves" if target == 'self' else players[opponent_of(shooter_key)].display_name

        if shell == SHELL_LIVE:
            knife_active = knife_of(shooter_key)
            damage = 2 if knife_active else 1
            set_knife(shooter_key, False)

            if damage_to == 'self':
                set_hp(shooter_key, max(0, hp_of(shooter_key) - damage))
                await narrate(
                    ctx,
                    f"💥 {shooter_name} fires at {target_word} — LIVE. -{damage} HP.",
                    discord.Color.red(),
                )
            else:
                opp = opponent_of(shooter_key)
                set_hp(opp, max(0, hp_of(opp) - damage))
                await narrate(
                    ctx,
                    f"💥 {shooter_name} fires at {target_word} — LIVE. -{damage} HP.",
                    discord.Color.red(),
                )
        else:
            if target == 'self':
                await narrate(
                    ctx,
                    f"*click* {shooter_name} fires at {target_word} — BLANK. Extra turn.",
                    discord.Color.green(),
                )
            else:
                await narrate(
                    ctx,
                    f"*click* {shooter_name} fires at {target_word} — BLANK.",
                    discord.Color.greyple(),
                )

        next_player = opponent_of(shooter_key) if swap else shooter_key
        return next_player

    async def reload_mid_round():
        nonlocal chambers, revealed, p1_powerups, p2_powerups
        chambers = refill_chambers()
        revealed = [False] * len(chambers)
        n = items_per_round(round_num)
        if n > 0:
            p1_powerups = (p1_powerups + random.sample(ALL_POWERUPS, n))[:8]
            p2_powerups = (p2_powerups + random.sample(ALL_POWERUPS, n))[:8]
        live_ct = chambers.count(SHELL_LIVE)
        blank_ct = chambers.count(SHELL_BLANK)
        await ctx.send(
            embed=discord.Embed(
                title="Cylinder reloaded",
                description=f"{live_ct} live, {blank_ct} blank — all unknown.",
                color=discord.Color.dark_red(),
            ),
            delete_after=3.0,
        )

    # ----- Intro ------------------------------------------------------------
    await ctx.send(
        embed=discord.Embed(
            title="BUCKSHOT ROULETTE — ONLINE",
            description=(
                f"**{ctx.author.mention}** vs **{opponent.mention}**\n"
                "Best of 3 rounds. First to win 2 takes the match.\n\n"
                "The cylinder is **anonymous** — use 🔍 magnifier or 📱 phone to reveal shells.\n\n"
                "First to 0 HP at end of round loses that round."
            ),
            color=discord.Color.dark_red(),
        ),
        delete_after=INTRO_TTL,
    )
    await asyncio.sleep(1.0)

    # ----- Round loop -------------------------------------------------------
    current_key = 'p1'  # player 1 always starts
    p1_round_wins = 0
    p2_round_wins = 0

    while round_num <= 3:
        max_hp = max_hp_for_round(round_num)
        p1_hp = max_hp
        p2_hp = max_hp
        p1_knife_active = False
        p2_knife_active = False
        p1_cuffs_on_p2 = 0
        p2_cuffs_on_p1 = 0

        chambers = refill_chambers()
        revealed = [False] * len(chambers)
        n = items_per_round(round_num)
        if n > 0:
            p1_powerups = (p1_powerups + list(random.sample(ALL_POWERUPS, n)))[:8]
            p2_powerups = (p2_powerups + list(random.sample(ALL_POWERUPS, n)))[:8]

        live_ct = chambers.count(SHELL_LIVE)
        blank_ct = chambers.count(SHELL_BLANK)
        await ctx.send(
            embed=discord.Embed(
                title=f"Round {round_num} starts",
                description=(
                    f"HP {max_hp}. "
                    f"{live_ct} live, {blank_ct} blank — {len(chambers)} shells total. "
                    f"{players['p1'].display_name} starts."
                ),
                color=discord.Color.dark_red(),
            ),
            delete_after=3.0,
        )
        await safe_edit_status(current_key)

        # ----- Turn loop --------------------------------------------------
        while True:
            if p1_hp <= 0 or p2_hp <= 0:
                break

            other_key = opponent_of(current_key)

            # Cuffs: skip a player.
            if cuffs_on(current_key) > 0:
                skipper_name = players[current_key].display_name
                add_cuffs_on(current_key, -1)
                remaining = cuffs_on(current_key)
                await narrate(
                    ctx,
                    f"⛓️ {skipper_name} is cuffed — skips a turn. ({remaining} left)",
                    discord.Color.greyple(),
                )
                current_key = other_key
                await safe_edit_status(current_key)
                continue

            current_member = players[current_key]
            cur_powerups = powerups_of(current_key)
            has_items = bool(cur_powerups) and round_num >= 2

            # ----- Item + target choice -----
            if has_items:
                view = ActionView(current_member, has_powerups=True)
                view.message = await ctx.send(
                    embed=discord.Embed(
                        description=f"{current_member.mention} — Pick a target or use an item.",
                        color=discord.Color.blue(),
                    ),
                    view=view,
                )
                await view.wait()
                if not view.choice:
                    await narrate(
                        ctx,
                        f"⏱️ {current_member.display_name} hesitated — loses turn.",
                        discord.Color.greyple(),
                    )
                    current_key = other_key
                    await safe_edit_status(current_key)
                    continue

                if view.choice == 'powerup':
                    pu_view = PowerupView(current_member, cur_powerups)
                    pu_view.message = await ctx.send(
                        embed=discord.Embed(
                            description=(
                                f"{current_member.mention} — Pick an item or Skip.\n"
                                f"You have: {' '.join(POWERUP_EMOJI[i] for i in cur_powerups)}"
                            ),
                            color=discord.Color.blue(),
                        ),
                        view=pu_view,
                    )
                    await pu_view.wait()
                    if pu_view.choice and pu_view.choice != 'skip':
                        await apply_item(pu_view.choice, shooter_key=current_key)
                        await safe_edit_status(current_key)

            # Target choice
            view = ActionView(current_member, has_powerups=has_items)
            view.message = await ctx.send(
                embed=discord.Embed(
                    description=f"{current_member.mention} — Pick a target.",
                    color=discord.Color.blue(),
                ),
                view=view,
            )
            await view.wait()
            if not view.choice:
                await narrate(
                    ctx,
                    f"⏱️ {current_member.display_name} hesitated — loses turn.",
                    discord.Color.greyple(),
                )
                current_key = other_key
                await safe_edit_status(current_key)
                continue
            if view.choice == 'powerup':
                await narrate(ctx, "You have no items.", discord.Color.greyple())
                continue

            current_key = await fire_shell(view.choice, shooter_key=current_key)
            await safe_edit_status(current_key)
            if not chambers and p1_hp > 0 and p2_hp > 0:
                await reload_mid_round()

        # ----- End of round ----------------------------------------------
        if p1_hp <= 0:
            round_winner_key = 'p2'
            p2_round_wins += 1
        elif p2_hp <= 0:
            round_winner_key = 'p1'
            p1_round_wins += 1
        else:
            # Timed out / drew — no round win awarded
            await ctx.send(
                embed=discord.Embed(
                    title=f"Round {round_num} — Draw!",
                    description="Both players survived — no round win.",
                    color=discord.Color.greyple(),
                ),
            )
            await safe_edit_status(current_key)
            round_num += 1
            if round_num > 3:
                break
            continue

        winner_name = players[round_winner_key].display_name
        loser_name = players[opponent_of(round_winner_key)].display_name
        await ctx.send(
            embed=discord.Embed(
                title=f"💀 {loser_name} lost round {round_num}.",
                description=(
                    f"{winner_name} wins the round!\n"
                    f"**Score:** {players['p1'].display_name} {p1_round_wins} — {p2_round_wins} {players['p2'].display_name}"
                ),
                color=discord.Color.dark_red(),
            ),
        )
        await safe_edit_status(current_key)

        # Check if someone won the match (best of 3)
        if p1_round_wins >= 2 or p2_round_wins >= 2:
            match_winner = players['p1'].display_name if p1_round_wins >= 2 else players['p2'].display_name
            await ctx.send(
                embed=discord.Embed(
                    title=f"🏆 {match_winner} wins the match!",
                    description=f"Final score: {players['p1'].display_name} {p1_round_wins} — {p2_round_wins} {players['p2'].display_name}",
                    color=discord.Color.gold(),
                ),
            )
            break

        round_num += 1
        if round_num > 3:
            break
        await ctx.send(
            embed=discord.Embed(
                title=f"Round {round_num} coming up!",
                description=(
                    f"**Score:** {players['p1'].display_name} {p1_round_wins} — {p2_round_wins} {players['p2'].display_name}\n"
                    f"HP goes to {max_hp_for_round(round_num)}."
                ),
                color=discord.Color.green(),
            ),
        )

    # ----- Finale ----------------------------------------------------------
    if p1_round_wins == p2_round_wins:
        await ctx.send(
            embed=discord.Embed(
                title="🤝 It's a tie!",
                description=f"Final score: {players['p1'].display_name} {p1_round_wins} — {p2_round_wins} {players['p2'].display_name}",
                color=discord.Color.gold(),
            ),
        )
    elif p1_round_wins != p2_round_wins and p1_round_wins < 2 and p2_round_wins < 2:
        match_winner = players['p1'].display_name if p1_round_wins > p2_round_wins else players['p2'].display_name
        await ctx.send(
            embed=discord.Embed(
                title=f"🏆 {match_winner} wins by score!",
                description=f"Final score: {players['p1'].display_name} {p1_round_wins} — {p2_round_wins} {players['p2'].display_name}",
                color=discord.Color.gold(),
            ),
        )
        await safe_edit_status(current_key)
