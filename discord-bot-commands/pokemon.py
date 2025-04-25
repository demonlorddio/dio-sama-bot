import discord
from discord.ext import commands
import random
import asyncio

intents = discord.Intents.default()
intents.message_content = True
intents.reactions = True
intents.members = True
bot = commands.Bot(command_prefix='!', intents=intents)

@bot.command(name='game')
async def game(ctx):
    message = ctx.message
    await message.channel.send('A wild Pikachu appeared!')
    await asyncio.sleep(2)
    await message.channel.send(random.choice(["Charmander, I choose you!", "Go, Charmander!", 'Charmander, you are next!']))
    await asyncio.sleep(2)
    await message.channel.send('---The battle begins---')

    party = {
        'charmander': {'hp': 188, 'moves': {'scratch': 15, 'ember': 10, 'metal claw': 10, 'flamethrower': 5}},
        'squirtle': {'hp': 198, 'moves': {'tackle': 15, 'bubble': 10, 'water gun': 8, 'bite': 8}},
        'bulbasaur': {'hp': 200, 'moves': {'tackle': 15, 'vine whip': 12, 'razor leaf': 8, 'solar beam': 5}}
    }
    team = ['charmander', 'squirtle', 'bulbasaur']
    slot = 'charmander'
    pokemon = party[slot]
    pk_hp = 180
    hp_bar = lambda hp, max_hp: '█' * (hp // 10)

    async def display_status():
        await message.channel.send(f"{slot}: {hp_bar(pokemon['hp'], party[slot]['hp'])} {pokemon['hp']}")
        await message.channel.send(f"Pikachu: {hp_bar(pk_hp, 180)} {pk_hp}")

    await display_status()

    while True:
        await message.channel.send(f'What will {slot} do?')
        await asyncio.sleep(1)
        await message.channel.send('Type "fight" to fight, "run" to run, "switch" to switch Pokémon, or "bag" to use bag')

        def check(m):
            return m.author == message.author and m.content.lower() in ['fight', 'run', 'switch', 'bag']

        reply = await bot.wait_for('message', check=check)

        if reply.content.lower() == 'fight':
            await message.channel.send(pokemon['moves'])
            await asyncio.sleep(1)
            await message.channel.send('Type 1, 2, 3, or 4 for a move')

            def move_check(m):
                return m.author == message.author and m.content in ['1', '2', '3', '4']

            move_reply = await bot.wait_for('message', check=move_check)
            move = list(pokemon['moves'].keys())[int(move_reply.content) - 1]
            await message.channel.send(f'{slot} used {move}')
            await asyncio.sleep(1)
            if random.randint(1, 10) > 1:
                pk_hp -= pokemon['moves'][move]
                pokemon['moves'][move] -= 1
                if move in ['ember', 'flamethrower'] and random.randint(1, 10) < 4:
                    await message.channel.send('Pikachu is burned and hurts itself')
                    pk_hp -= 5
            else:
                await message.channel.send(f'{slot} missed')

        elif reply.content.lower() == 'run':
            await message.channel.send('You choose to run away')
            break

        elif reply.content.lower() == 'switch':
            await message.channel.send('Type 1 for Charmander, 2 for Bulbasaur, 3 for Squirtle')

            def switch_check(m):
                return m.author == message.author and m.content in ['1', '2', '3']

            switch_reply = await bot.wait_for('message', check=switch_check)
            slot = team[int(switch_reply.content) - 1]
            pokemon = party[slot]

        elif reply.content.lower() == 'bag':
            bag = {'potion': 5, 'super potion': 2, 'pokeball': 5}
            await message.channel.send('Type 1 for potion, 2 for super potion, 3 for pokeball')

            def bag_check(m):
                return m.author == message.author and m.content in ['1', '2', '3']

            bag_reply = await bot.wait_for('message', check=bag_check)
            item = list(bag.keys())[int(bag_reply.content) - 1]
            await message.channel.send(f'{slot} used {item}')
            await asyncio.sleep(1)
            if item == 'potion':
                pokemon['hp'] += 30
                bag['potion'] -= 1
            elif item == 'super potion':
                pokemon['hp'] += 50
                bag['super potion'] -= 1
            elif item == 'pokeball':
                if random.randint(1, 10) < 3:
                    await message.channel.send('Gotcha, Pikachu was caught!')
                    break
                else:
                    await message.channel.send('Oh no! It broke free!')
                bag['pokeball'] -= 1

        if pk_hp <= 0:
            await message.channel.send('Pikachu fainted. You earned 69 XP')
            await message.channel.send('---You won---')
            break

        if pokemon['hp'] <= 0:
            await message.channel.send(f'{slot} fainted')
            team.remove(slot)
            if not team:
                await message.channel.send('---You Lost---')
                break
            await message.channel.send('Continue? [y/n]:')
            retry = await bot.wait_for('message', check=lambda m: m.author == message.author)
            if retry.content.lower() == 'n':
                await message.channel.send('---You Lost---')
                break
            slot = team[0]
            pokemon = party[slot]

        await display_status()

if __name__ == "__main__":
    bot.run('MTM0NjM5NzY0ODExODM0OTkxNg.GF5BSW.fcQN4zmRSKZsyylgWod2u9BcE6WMUEbERbd86o')

