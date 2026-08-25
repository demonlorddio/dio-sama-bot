import random
import discord
from discord.ext import commands
import asyncio

# Imported for the GAMES registry below.
import buckshot
import buckshot_online

# How long narration/intro embeds linger before auto-deleting (seconds).
NARRATION_TTL = 4.0
INTRO_TTL = 4.0


async def narrate(ctx, text, color=discord.Color.default()):
    """Send a short one-line embed that auto-deletes after NARRATION_TTL seconds."""
    embed = discord.Embed(description=text, color=color)
    await ctx.send(embed=embed, delete_after=NARRATION_TTL)


# ---------------------------------------------------------------------------
# Views
#
# Every button callback MUST:
#   1. await interaction.response.defer() first (Discord 3s ack window)
#   2. delete its own message on click/timeout so the channel stays clean
# Views track self.message; the call site assigns it after sending.
# ---------------------------------------------------------------------------

class ActionView(discord.ui.View):
    def __init__(self, author):
        super().__init__(timeout=30.0)
        self.author = author
        self.action = None

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        return interaction.user == self.author

    async def _cleanup(self):
        """Delete this View's message if it exists, swallowing expected errors."""
        if self.message is not None:
            try:
                await self.message.delete()
            except (discord.NotFound, discord.HTTPException):
                pass

    async def on_timeout(self):
        for item in self.children:
            item.disabled = True
        await self._cleanup()

    async def _respond(self, interaction: discord.Interaction, action: str):
        await interaction.response.defer()
        await self._cleanup()
        self.action = action
        self.stop()

    @discord.ui.button(label="Fight", style=discord.ButtonStyle.green)
    async def fight_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self._respond(interaction, "fight")

    @discord.ui.button(label="Run", style=discord.ButtonStyle.red)
    async def run_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self._respond(interaction, "run")

    @discord.ui.button(label="Switch", style=discord.ButtonStyle.blurple)
    async def switch_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self._respond(interaction, "switch")

    @discord.ui.button(label="Bag", style=discord.ButtonStyle.grey)
    async def bag_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self._respond(interaction, "bag")


class MoveView(discord.ui.View):
    def __init__(self, author, moves):
        super().__init__(timeout=30.0)
        self.author = author
        self.move = None
        for move in moves:
            if move['pp'] > 0:  # Only add moves with PP
                self.add_item(MoveButton(move))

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


class MoveButton(discord.ui.Button):
    def __init__(self, move):
        super().__init__(label=move['name'].capitalize(), style=discord.ButtonStyle.blurple)
        self.move = move['name']

    async def callback(self, interaction: discord.Interaction):
        await interaction.response.defer()
        if self.view.message is not None:
            try:
                await self.view.message.delete()
            except (discord.NotFound, discord.HTTPException):
                pass
        self.view.move = self.move
        self.view.stop()


class SwitchView(discord.ui.View):
    def __init__(self, author, team):
        super().__init__(timeout=30.0)
        self.author = author
        self.pokemon = None
        for pokemon in team:
            self.add_item(SwitchButton(pokemon))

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


class SwitchButton(discord.ui.Button):
    def __init__(self, pokemon):
        super().__init__(label=pokemon.capitalize(), style=discord.ButtonStyle.blurple)
        self.pokemon = pokemon

    async def callback(self, interaction: discord.Interaction):
        await interaction.response.defer()
        if self.view.message is not None:
            try:
                await self.view.message.delete()
            except (discord.NotFound, discord.HTTPException):
                pass
        self.view.pokemon = self.pokemon
        self.view.stop()


class BagView(discord.ui.View):
    def __init__(self, author):
        super().__init__(timeout=30.0)
        self.author = author
        self.item = None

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

    async def _respond(self, interaction: discord.Interaction, item: str):
        await interaction.response.defer()
        await self._cleanup()
        self.item = item
        self.stop()

    @discord.ui.button(label="Potion", style=discord.ButtonStyle.green)
    async def potion_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self._respond(interaction, "potion")

    @discord.ui.button(label="Super Potion", style=discord.ButtonStyle.green)
    async def super_potion_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self._respond(interaction, "super potion")

    @discord.ui.button(label="Pokéball", style=discord.ButtonStyle.red)
    async def pokeball_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self._respond(interaction, "pokeball")


class ContinueView(discord.ui.View):
    def __init__(self, author):
        super().__init__(timeout=30.0)
        self.author = author
        self.choice = None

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

    async def _respond(self, interaction: discord.Interaction, choice: str):
        await interaction.response.defer()
        await self._cleanup()
        self.choice = choice
        self.stop()

    @discord.ui.button(label="Yes", style=discord.ButtonStyle.green)
    async def yes_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self._respond(interaction, "y")

    @discord.ui.button(label="No", style=discord.ButtonStyle.red)
    async def no_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self._respond(interaction, "n")


# ---------------------------------------------------------------------------
# Main game coroutine
# ---------------------------------------------------------------------------

async def pokemon_game(ctx):
    # Type effectiveness chart: {attacking_type: {defending_type: multiplier}}
    type_chart = {
        'fire': {'grass': 2, 'water': 0.5, 'fire': 0.5, 'electric': 1, 'normal': 1},
        'water': {'fire': 2, 'grass': 0.5, 'water': 0.5, 'electric': 1, 'normal': 1},
        'grass': {'water': 2, 'fire': 0.5, 'grass': 0.5, 'electric': 1, 'normal': 1},
        'electric': {'water': 2, 'grass': 0.5, 'electric': 0.5, 'fire': 1, 'normal': 1},
        'normal': {'fire': 1, 'water': 1, 'grass': 1, 'electric': 1, 'normal': 1}
    }

    # Pokémon data: {name: {hp, max_hp, speed, type, moves: [{name, type, power, pp, max_pp}]}}
    party = {
        'charmander': {
            'hp': 188, 'max_hp': 188, 'speed': 65, 'type': 'fire',
            'moves': [
                {'name': 'scratch', 'type': 'normal', 'power': 15, 'pp': 35, 'max_pp': 35},
                {'name': 'ember', 'type': 'fire', 'power': 20, 'pp': 25, 'max_pp': 25},
                {'name': 'metal claw', 'type': 'normal', 'power': 15, 'pp': 35, 'max_pp': 35},
                {'name': 'flamethrower', 'type': 'fire', 'power': 30, 'pp': 15, 'max_pp': 15}
            ]
        },
        'squirtle': {
            'hp': 198, 'max_hp': 198, 'speed': 43, 'type': 'water',
            'moves': [
                {'name': 'tackle', 'type': 'normal', 'power': 15, 'pp': 35, 'max_pp': 35},
                {'name': 'bubble', 'type': 'water', 'power': 20, 'pp': 30, 'max_pp': 30},
                {'name': 'water gun', 'type': 'water', 'power': 20, 'pp': 25, 'max_pp': 25},
                {'name': 'bite', 'type': 'normal', 'power': 20, 'pp': 25, 'max_pp': 25}
            ]
        },
        'bulbasaur': {
            'hp': 200, 'max_hp': 200, 'speed': 45, 'type': 'grass',
            'moves': [
                {'name': 'tackle', 'type': 'normal', 'power': 15, 'pp': 35, 'max_pp': 35},
                {'name': 'vine whip', 'type': 'grass', 'power': 20, 'pp': 25, 'max_pp': 25},
                {'name': 'razor leaf', 'type': 'grass', 'power': 25, 'pp': 25, 'max_pp': 25},
                {'name': 'solar beam', 'type': 'grass', 'power': 35, 'pp': 10, 'max_pp': 10}
            ]
        }
    }

    pikachu = {
        'hp': 180, 'max_hp': 180, 'speed': 90, 'type': 'electric',
        'moves': [
            {'name': 'thunderbolt', 'type': 'electric', 'power': 30, 'pp': 15, 'max_pp': 15},
            {'name': 'quick attack', 'type': 'normal', 'power': 15, 'pp': 30, 'max_pp': 30},
            {'name': 'electro ball', 'type': 'electric', 'power': 20, 'pp': 20, 'max_pp': 20}
        ]
    }

    team = ['charmander', 'squirtle', 'bulbasaur']
    slot = random.choice(team)
    current_pokemon = party[slot]

    def hp_bar(hp, max_hp):
        return '█' * max(0, (hp // 10)) + '░' * max(0, ((max_hp - hp) // 10))

    def build_status_embed():
        embed = discord.Embed(title="Battle Status", color=discord.Color.green())
        embed.add_field(
            name=f"{slot.capitalize()} (HP: {current_pokemon['hp']}/{current_pokemon['max_hp']})",
            value=f"{hp_bar(current_pokemon['hp'], current_pokemon['max_hp'])}\n" +
                  "\n".join(f"{m['name'].capitalize()}: {m['pp']}/{m['max_pp']} PP (Type: {m['type'].capitalize()})"
                            for m in current_pokemon['moves']),
            inline=False
        )
        embed.add_field(
            name=f"Pikachu (HP: {pikachu['hp']}/{pikachu['hp']})".replace(
                f"{pikachu['hp']}/{pikachu['hp']}", f"{pikachu['hp']}/{pikachu['max_hp']}"
            ),
            value=hp_bar(pikachu['hp'], pikachu['max_hp']),
            inline=False
        )
        return embed

    status_msg = None  # bound by the first safe_edit_status call

    async def safe_edit_status():
        """Edit the persistent status embed in place, resending if Discord deleted it."""
        nonlocal status_msg
        new_embed = build_status_embed()
        if status_msg is None:
            status_msg = await ctx.send(embed=new_embed)
            return
        try:
            await status_msg.edit(embed=new_embed)
        except discord.NotFound:
            # A mod or Discord deleted the original; resend.
            status_msg = await ctx.send(embed=new_embed)
        except discord.HTTPException:
            # Rate-limit (editing same msg >5x/5s). Back off and retry once.
            await asyncio.sleep(1.2)
            try:
                await status_msg.edit(embed=new_embed)
            except discord.NotFound:
                status_msg = await ctx.send(embed=new_embed)

    # Intro: 3 short set-dressing embeds that auto-delete.
    intro1 = await ctx.send(embed=discord.Embed(
        title="Pokémon Battle!", description="A wild Pikachu appeared!", color=discord.Color.red()
    ), delete_after=INTRO_TTL)
    await asyncio.sleep(0.5)
    await ctx.send(embed=discord.Embed(
        description=f"Go, {slot.capitalize()}!", color=discord.Color.blue()
    ), delete_after=INTRO_TTL)
    await asyncio.sleep(0.5)
    await ctx.send(embed=discord.Embed(
        description="The battle begins!", color=discord.Color.blue()
    ), delete_after=INTRO_TTL)
    await asyncio.sleep(0.5)

    def calculate_damage(move, attacker, defender):
        multiplier = type_chart[move['type']][defender['type']]
        damage = move['power'] * multiplier
        if multiplier > 1:
            return int(damage), "It's super effective!"
        elif multiplier < 1 and multiplier > 0:
            return int(damage), "It's not very effective..."
        elif multiplier == 0:
            return 0, "It had no effect!"
        return int(damage), ""

    async def pikachu_attack():
        available_moves = [m for m in pikachu['moves'] if m['pp'] > 0]
        if not available_moves:
            await narrate(ctx, "Pikachu struggles!", discord.Color.red())
            pikachu['hp'] = max(0, pikachu['hp'] - 5)  # Struggle damage to self
            return
        move = random.choice(available_moves)
        move['pp'] -= 1
        await narrate(ctx, f"Pikachu used {move['name'].capitalize()}!", discord.Color.yellow())
        await asyncio.sleep(1)
        if random.randint(1, 100) <= 90:  # 90% accuracy
            damage, message = calculate_damage(move, pikachu, current_pokemon)
            current_pokemon['hp'] = max(0, current_pokemon['hp'] - damage)
            await narrate(
                ctx,
                f"{slot.capitalize()} took {damage} damage! {message}",
                discord.Color.red(),
            )
        else:
            await narrate(ctx, "Pikachu's attack missed!", discord.Color.red())

    while True:
        await safe_edit_status()
        view = ActionView(ctx.author)
        view.message = await ctx.send(
            embed=discord.Embed(
                description=f"What will {slot.capitalize()} do?", color=discord.Color.blue()
            ),
            view=view,
        )
        await view.wait()

        if not view.action:
            await narrate(ctx, "Battle timed out. Pikachu ran away!", discord.Color.red())
            break

        # Pikachu attacks after player unless battle ends
        battle_ended = False
        if view.action == 'fight':
            available_moves = [m for m in current_pokemon['moves'] if m['pp'] > 0]
            if not available_moves:
                await narrate(
                    ctx,
                    f"{slot.capitalize()} has no moves left and struggles!",
                    discord.Color.red(),
                )
                current_pokemon['hp'] = max(0, current_pokemon['hp'] - 5)  # Struggle damage
                await asyncio.sleep(1)
            else:
                move_view = MoveView(ctx.author, available_moves)
                move_view.message = await ctx.send(
                    embed=discord.Embed(
                        title="Choose a Move",
                        description="\n".join(
                            f"{m['name'].capitalize()} (Type: {m['type'].capitalize()}, PP: {m['pp']}/{m['max_pp']})"
                            for m in available_moves
                        ),
                        color=discord.Color.blue(),
                    ),
                    view=move_view,
                )
                await move_view.wait()

                if not move_view.move:
                    await narrate(ctx, "Move selection timed out.", discord.Color.red())
                else:
                    move = next(m for m in current_pokemon['moves'] if m['name'] == move_view.move)
                    move['pp'] -= 1
                    await narrate(
                        ctx,
                        f"{slot.capitalize()} used {move['name'].capitalize()}!",
                        discord.Color.blue(),
                    )
                    await asyncio.sleep(1)
                    if random.randint(1, 100) <= 90:  # 90% accuracy
                        damage, message = calculate_damage(move, current_pokemon, pikachu)
                        pikachu['hp'] = max(0, pikachu['hp'] - damage)
                        await narrate(
                            ctx,
                            f"Pikachu took {damage} damage! {message}",
                            discord.Color.red(),
                        )
                        if move['name'] in ['ember', 'flamethrower'] and random.randint(1, 100) <= 10:
                            pikachu['hp'] = max(0, pikachu['hp'] - 5)
                            await narrate(
                                ctx,
                                "Pikachu is burned and takes 5 damage!",
                                discord.Color.red(),
                            )
                    else:
                        await narrate(
                            ctx,
                            f"{slot.capitalize()}'s attack missed!",
                            discord.Color.red(),
                        )

        elif view.action == 'run':
            await narrate(ctx, "You ran away from the battle!", discord.Color.red())
            battle_ended = True

        elif view.action == 'switch':
            other_alive = [p for p in team if p != slot and party[p]['hp'] > 0]
            if not other_alive:
                # Don't try to open a SwitchView with zero buttons; the action
                # menu has already self-deleted via the button callback.
                await narrate(
                    ctx,
                    "No other Pokémon are available to switch!",
                    discord.Color.red(),
                )
                continue
            switch_view = SwitchView(ctx.author, other_alive)
            switch_view.message = await ctx.send(
                embed=discord.Embed(
                    description="Choose a Pokémon:", color=discord.Color.blue()
                ),
                view=switch_view,
            )
            await switch_view.wait()

            if not switch_view.pokemon:
                await narrate(ctx, "Switch timed out.", discord.Color.red())
            else:
                slot = switch_view.pokemon
                current_pokemon = party[slot]
                await narrate(ctx, f"Switched to {slot.capitalize()}!", discord.Color.green())

        elif view.action == 'bag':
            bag = {'potion': 5, 'super potion': 2, 'pokeball': 5}
            bag_view = BagView(ctx.author)
            bag_view.message = await ctx.send(
                embed=discord.Embed(
                    description="Choose an item:", color=discord.Color.blue()
                ),
                view=bag_view,
            )
            await bag_view.wait()

            if not bag_view.item:
                await narrate(ctx, "Item selection timed out.", discord.Color.red())
            else:
                item = bag_view.item
                await narrate(ctx, f"Used {item.capitalize()}!", discord.Color.green())
                await asyncio.sleep(1)
                if item == 'potion':
                    if current_pokemon['hp'] == current_pokemon['max_hp']:
                        await narrate(
                            ctx,
                            f"{slot.capitalize()}'s HP is already full!",
                            discord.Color.yellow(),
                        )
                    else:
                        current_pokemon['hp'] = min(current_pokemon['hp'] + 30, current_pokemon['max_hp'])
                        bag['potion'] -= 1
                        await narrate(
                            ctx,
                            f"{slot.capitalize()} restored 30 HP!",
                            discord.Color.green(),
                        )
                elif item == 'super potion':
                    if current_pokemon['hp'] == current_pokemon['max_hp']:
                        await narrate(
                            ctx,
                            f"{slot.capitalize()}'s HP is already full!",
                            discord.Color.yellow(),
                        )
                    else:
                        current_pokemon['hp'] = min(current_pokemon['hp'] + 50, current_pokemon['max_hp'])
                        bag['super potion'] -= 1
                        await narrate(
                            ctx,
                            f"{slot.capitalize()} restored 50 HP!",
                            discord.Color.green(),
                        )
                elif item == 'pokeball':
                    if random.randint(1, 100) <= 30:  # 30% catch chance
                        await narrate(
                            ctx,
                            "Gotcha! Pikachu was caught!",
                            discord.Color.green(),
                        )
                        battle_ended = True
                    else:
                        await narrate(
                            ctx,
                            "Oh no! Pikachu broke free!",
                            discord.Color.red(),
                        )
                    bag['pokeball'] -= 1

        if battle_ended:
            break

        if pikachu['hp'] <= 0:
            await narrate(
                ctx,
                "Pikachu fainted! You won and earned 100 XP!",
                discord.Color.green(),
            )
            break

        # Pikachu's turn (no narration for "preparing to attack" — it was noise).
        await asyncio.sleep(0.5)
        await pikachu_attack()
        await safe_edit_status()  # reflect damage taken before checking faints

        if current_pokemon['hp'] <= 0:
            await narrate(ctx, f"{slot.capitalize()} fainted!", discord.Color.red())
            team.remove(slot)
            if not team:
                await narrate(
                    ctx,
                    "All your Pokémon fainted! You lost!",
                    discord.Color.red(),
                )
                break
            continue_view = ContinueView(ctx.author)
            continue_view.message = await ctx.send(
                embed=discord.Embed(description="Continue?", color=discord.Color.blue()),
                view=continue_view,
            )
            await continue_view.wait()

            if not continue_view.choice:
                await narrate(
                    ctx,
                    "Response timed out. Pikachu ran away!",
                    discord.Color.red(),
                )
                break
            if continue_view.choice == 'n':
                await narrate(ctx, "You fled the battle! You lost!", discord.Color.red())
                break
            # Pick the first alive Pokémon rather than team[0] — protects against
            # any future code that leaves fainted members in the team list.
            slot = next(p for p in team if party[p]['hp'] > 0)
            current_pokemon = party[slot]
            await narrate(ctx, f"Go, {slot.capitalize()}!", discord.Color.blue())

    # Final status update so the persistent embed shows the end state.
    await safe_edit_status()


# ---------------------------------------------------------------------------
# Command registration
#
# `!game <name>` dispatches to a registered game coroutine. Add new games by
# appending to GAMES below. Each entry maps the user-facing name to the
# coroutine that runs the game. The coroutine must take a `ctx` argument.
#
# To add a new game file (e.g. buckshot.py), put the entry in that file's own
# `setup(bot)` and have it call `bot.add_command(...)` for the game, OR add
# it to the GAMES dict here. Both are fine; the dict is the single source of
# truth if you'd rather have one place to see every game.
# ---------------------------------------------------------------------------

GAMES = {
    'pokemon': pokemon_game,
    'buckshot': buckshot.play_buckshot,
}

# Online (multiplayer) games: maps base name -> coroutine
ONLINE_GAMES = {
    'buckshot': buckshot_online.play_buckshot_online,
}


async def game_dispatch(ctx, game: str = None):
    """!game <name> [@player] — run a game. !game alone lists available games."""
    if game is None:
        solo = ', '.join(f'`!game {name}`' for name in sorted(GAMES.keys()))
        online = ', '.join(f'`!game {name}_online @player`' for name in sorted(ONLINE_GAMES.keys()))
        embed = discord.Embed(
            title="Available games",
            description=(
                f"**Single player:**\n{solo}\n\n"
                f"**Multiplayer:**\n{online}"
            ),
            color=discord.Color.blue(),
        )
        await ctx.send(embed=embed)
        return
    key = game.lower()
    # Check if it's an online variant (e.g. buckshot_online)
    if key.endswith('_online'):
        base = key[:-len('_online')]
        if base in ONLINE_GAMES:
            opponent = None
            if ctx.message.mentions:
                opponent = ctx.message.mentions[0]
            if opponent is None or opponent == ctx.author:
                await ctx.send(
                    f"Mention a player to challenge! Example: `!game {base}_online @friend`"
                )
                return
            if opponent.bot:
                await ctx.send("You can't play against a bot! Mention a real player.")
                return
            await ONLINE_GAMES[base](ctx, opponent)
            return
    if key in GAMES:
        await GAMES[key](ctx)
        return
    # Build helpful error message
    all_names = sorted(set(list(GAMES.keys()) + [f'{n}_online' for n in ONLINE_GAMES.keys()]))
    names = ', '.join(f'`!game {n}`' for n in all_names)
    await ctx.send(
        f"Unknown game: `{game}`. Try one of these: {names}"
    )


async def game_dispatch_online(ctx, game: str = None, opponent: discord.Member = None):
    """!game_online <name> @player — run a 2-player game."""
    if game is None or opponent is None:
        names = ', '.join(f'`!game_online {name}`' for name in sorted(ONLINE_GAMES.keys()))
        embed = discord.Embed(
            title="Online games",
            description=f"Usage: `!game_online <name> @opponent`\nAvailable:\n{names}",
            color=discord.Color.blue(),
        )
        await ctx.send(embed=embed)
        return
    key = game.lower()
    if key not in ONLINE_GAMES:
        names = ', '.join(f'`!game_online {name}`' for name in sorted(ONLINE_GAMES.keys()))
        await ctx.send(
            f"Unknown online game: `{game}`. Try: {names}"
        )
        return
    await ONLINE_GAMES[key](ctx, opponent)


def setup(bot):
    """Register the !game dispatcher command with the bot"""
    bot.add_command(commands.Command(game_dispatch, name='game'))
    bot.add_command(commands.Command(game_dispatch_online, name='game_online'))
