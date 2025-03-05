
import discord
import os
import requests
import json
from commands import coin_flip,get_quote,get_meme,spam,new_meme,avatar,chamarify
intents=discord.Intents.default()
intents.message_content = True
intents.members = True

client = discord.Client(intents=intents)
@client.event

async def on_ready():
    print('We have logged in as {0.user}'.format(client))
@client.event
async def on_message(message):
    print(f' {message.author}: {message.content}')
    if message.author == client.user:
        return
    if message.content.startswith('!quote'):
        quote = get_quote()
        await message.channel.send(quote)    
    if message.content.startswith('hello'):
        await message.channel.send('Hello!')
    elif message.content.startswith('hm'):
        await message.channel.send(f'{message.content}m')
    if message.content.startswith('!flip'):
        await message.channel.send(coin_flip())
    if message.content.startswith('!spam'):
        if message.content.startswith('!spam'):
            try:
                amount, text = message.content.split(' ')[1:]
                amount = int(amount)
                text=str(text)
                for _ in range(amount):
                    await message.channel.send(text)
            except ValueError:
                await message.channel.send('Invalid command. Use !spam <amount> <message>')
        await message.channel.send(spam(message.content,5))
    if message.content.startswith('!meme'):
        meme_url = get_meme()
        embed = discord.Embed(title="Random Meme")
        embed.set_image(url=meme_url)
        await message.channel.send(embed=embed)
    if message.content.startswith('!newmeme'):
        try:
            link = message.content.split(' ')[1]
            await message.channel.send(new_meme(link))
        except IndexError:
            await message.channel.send('Invalid command. Use !newmeme <link>')
    if message.content.startswith('!av'):
        try:
            user = message.mentions[0]
        except IndexError:
            user = message.author
        embed = discord.Embed(title=f"{user.name}'s Avatar")
        embed.set_image(url=avatar(user))
        await message.channel.send(embed=embed)
        
    if message.content.startswith('!chamarify'):
        try:
            user = message.mentions[0]
            result = await chamarify(user, message.guild)
            await message.channel.send(result)
        except IndexError:
            await message.channel.send('Please mention a user to chamarify. Use !chamarify @username')

token= os.getenv('secret_key')
client.run(token)