import discord
from discord.ext import commands
import os

client = commands.Bot(command_prefix='! ', intents=discord.Intents.all())
token = os.environ['secret_key']


@client.event
async def on_ready():
    print('We have logged in as {0.user}'.format(client))


@client.command()
async def hello(ctx):
    await ctx.send("Hello!")
client.run(token)