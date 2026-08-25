import random
import requests
import json
import discord
from discord.ext import commands
import asyncio
import time
from datetime import datetime

# In-memory warning storage (replacing SQLite)
warnings = {}  # Structure: {user_id: [(reason, timestamp), ...]}

# In-memory storage for jailed users' previous roles
jailed_users = {}  # Structure: {user_id: [role_ids]}

def coin_flip():
    coin = ['heads', 'tails']
    return random.choice(coin)

def get_quote():
    try:
        response = requests.get("https://zenquotes.io/api/random")
        response.raise_for_status()
        json_data = json.loads(response.text)
        quote = json_data[0]['q'] + " -" + json_data[0]['a']
        return quote
    except Exception as e:
        return f"Error fetching quote: {e}"

def get_meme(amount=1):
    try:
        response = requests.get("https://api.imgflip.com/get_memes")
        response.raise_for_status()
        meme_data = response.json()
        memes = meme_data['data']['memes']
        meme_urls = random.sample([meme['url'] for meme in memes], min(amount, len(memes)))
        return meme_urls
    except Exception as e:
        return [f"Error fetching meme: {e}"]

def avatar(user):
    return user.display_avatar.url

async def chamarify(user, guild):
    role = discord.utils.get(guild.roles, id=1484989710202834954)
    if role:
        # Store the user's current roles (excluding @everyone)
        previous_roles = [r.id for r in user.roles if r != guild.default_role]
        jailed_users[user.id] = previous_roles
        
        await user.remove_roles(*[r for r in user.roles if r != guild.default_role])
        await user.add_roles(role)
        return f" {user.name}, You've been niggafied."
    else:
        return f"Role 'nigga' not found"

async def unjail(user, guild):
    jail_role = discord.utils.get(guild.roles, id=1484989710202834954)
    print(jail_role)
    print(jailed_users)
    if user.id not in jailed_users:
        return f"{user.name} is not jailed."
    
    # Get the previous roles
    previous_role_ids = jailed_users[user.id]
    previous_roles = [guild.get_role(role_id) for role_id in previous_role_ids if guild.get_role(role_id)]
    
    # Remove jail role and add back previous roles
    if jail_role and jail_role in user.roles:
        await user.remove_roles(jail_role)
    await user.add_roles(*previous_roles)
    
    # Remove from jailed_users
    del jailed_users[user.id]
    
    return f"{user.name} has been deniggafied."

def solve():
    operator = random.choice(['+', '-', '*', '/'])
    num1 = random.randint(1, 100)
    num2 = random.randint(1, 100)
    if operator == '+':
        result = num1 + num2
    elif operator == '-':
        result = num1 - num2
    elif operator == '*':
        result = num1 * num2
    elif operator == '/':
        result = num1 / num2
    return (f'{num1} {operator} {num2} = ?'), result

async def addwarn(user, reason):
    """Add a warning to the in-memory warnings dictionary"""
    user_id = user.id
    if user_id not in warnings:
        warnings[user_id] = []
    warnings[user_id].append((reason, time.time()))

async def help_command(ctx):
    commands_list = [command.name for command in ctx.bot.commands]
    commands_str = '\n'.join(commands_list)
    embed = discord.Embed(title="Available Commands", description=commands_str, color=discord.Color.blue())
    await ctx.send(embed=embed)

async def fir_command(ctx, member: discord.Member, *, reason: str = 'No reason provided'):
    await addwarn(member, reason)
    embed = discord.Embed(title="FIR Report", color=discord.Color.red())
    embed.set_thumbnail(url=f'{member.display_avatar}')
    embed.add_field(name="Offender", value=member.mention, inline=False)
    embed.add_field(name="Reason", value=reason, inline=False)
    embed.add_field(name="Reported by", value=ctx.author.mention, inline=False)
    embed.add_field(name="Date", value=time.strftime("%Y-%m-%d %H:%M:%S"), inline=False)
    embed.set_footer(text="This is an official FIR report.")
    await ctx.send(embed=embed)

async def quote_command(ctx):
    quote = get_quote()
    await ctx.send(quote)

async def flip_command(ctx):
    await ctx.send(coin_flip())

async def spam_command(ctx, amount: int, *, text: str):
    if not 1 <= amount <= 10:
        await ctx.send("Please provide a number between 1 and 10.")
        return
    for _ in range(amount):
        await ctx.send(text)

async def meme_command(ctx, amount: int = 1):
    if not 1 <= amount <= 10:
        await ctx.send("Please provide a number between 1 and 10.")
        return
    memes = get_meme(amount)
    for meme in memes:
        await ctx.send(meme)

async def crime_command(ctx, member: discord.Member):
    user_id = member.id
    if user_id not in warnings or not warnings[user_id]:
        await ctx.send(f"{member.mention} has no crime records.")
        return
    embed = discord.Embed(title=f"Crime Records for {member.name}", color=discord.Color.red())
    embed.set_thumbnail(url=member.display_avatar.url)
    for i, (reason, timestamp) in enumerate(warnings[user_id], 1):
        date_str = datetime.fromtimestamp(timestamp).strftime("%Y-%m-%d %H:%M:%S")
        embed.add_field(
            name=f"Warning {i}",
            value=f"**Reason**: {reason}\n**Date**: {date_str}",
            inline=False
        )
    embed.set_footer(text="Official Crime Records")
    await ctx.send(embed=embed)

async def av_command(ctx, user: discord.Member = None):
    user = user or ctx.author
    embed = discord.Embed(title=f"{user.name}'s Avatar")
    embed.set_image(url=avatar(user))
    await ctx.send(embed=embed)

async def chamarify_command(ctx, user: discord.Member):
    if user == ctx.author:
        await ctx.send("You can't niggafy yourself")
        return
    if user.id == 1212223784845574208:
        await ctx.send('are ya trying to niggafy my master?')
        await asyncio.sleep(2)
        await ctx.send('fuck ya')
        await asyncio.sleep(1)
        await ctx.send('lemme niggafy ya')
        user = ctx.author
    result = await chamarify(user, ctx.guild)
    embed = discord.Embed(title=result)
    embed.set_image(url='https://cdn.discordapp.com/attachments/1242515522353103003/1346720720180477952/Untitled_video_-_Made_with_Clipchamp.gif?ex=67c936e8&is=67c7e568&hm=a00e21f723777f6a78841b150c9b05e043a5bc1b1385469d5af7895a451ae550&')
    await ctx.send(embed=embed)

async def unjail_command(ctx, user: discord.Member):
    result = await unjail(user, ctx.guild)
    embed = discord.Embed(title=result)
    embed.set_image(url='https://cdn.discordapp.com/attachments/1242515522353103003/1346720720180477952/Untitled_video_-_Made_with_Clipchamp.gif?ex=67c936e8&is=67c7e568&hm=a00e21f723777f6a78841b150c9b05e043a5bc1b1385469d5af7895a451ae550&')
    await ctx.send(embed=embed)

async def cat_command(ctx):
    try:
        url = 'https://api.thecatapi.com/v1/images/search'
        response = requests.get(url)
        response.raise_for_status()
        img = response.json()
        embed = discord.Embed(title='Here is a cat image', color=discord.Color.pink())
        embed.set_image(url=img[0]['url'])
        await ctx.send(embed=embed)
    except Exception as e:
        await ctx.send(f"Error fetching cat image: {e}")

async def kick_command(ctx, member: discord.Member, *, reason: str = None):
    if member.id == 1212223784845574208:
        await ctx.send('You cannot kick my lord')
        return
    reason = reason or 'No reason provided'
    await ctx.guild.kick(member, reason=reason)
    embed = discord.Embed(
        title=f'chal be {member.name}, nikal ja yaha se',
        description=f'Reason: {reason}',
        color=discord.Color.dark_orange()
    )
    embed.set_image(url='https://tenor.com/view/kick-yeet-gtfo-kick-cliff-push-cliff-gif-9944415665032080774')
    await ctx.send(embed=embed)

async def kick_troll_command(ctx, member: discord.Member, *, reason: str = None):
    if member.id == 1212223784845574208:
        await ctx.send('You cannot kick my lord')
        return
    reason = reason or 'No reason provided'
    embed = discord.Embed(
        title=f'chal be {member.name}, nikal ja yaha se',
        description=f'Reason: {reason}',
        color=discord.Color.dark_orange()
    )
    embed.set_image(url='https://tenor.com/view/kick-yeet-gtfo-kick-cliff-push-cliff-gif-9944415665032080774')
    await ctx.send(embed=embed)
    await asyncio.sleep(10)
    await ctx.send(f'{member.mention} ullu banaya bada maja aaya 🤣🤣')

async def eight_ball_command(ctx, *, question: str):
    responses = [
        'It is certain.', 'It is decidedly so.', 'Without a doubt.', 'Yes - definitely.',
        'You may rely on it.', 'As I see it, yes.', 'Most likely.', 'Outlook good.', 'Yes.',
        'Signs point to yes.', 'Reply hazy, try again.', 'Ask again later.',
        'Better not tell you now.', 'Cannot predict now.', 'Concentrate and ask again.',
        "Don't count on it.", 'My reply is no.', 'My sources say no.', 'Outlook not so good.',
        'Very doubtful.'
    ]
    await ctx.send(f'Question: {question}\nAnswer: {random.choice(responses)}')

async def quiz_command(ctx, time_limit: int = 20):
    question, result = solve()
    await ctx.send(question)
    def check(m):
        return m.author == ctx.author and m.channel == ctx.channel
    try:
        answer = await ctx.bot.wait_for('message', check=check, timeout=time_limit)
        if float(answer.content) == result:
            await ctx.send('Correct!')
        else:
            await ctx.send(f'Incorrect! The correct answer was {result}')
    except asyncio.TimeoutError:
        await ctx.send('Sorry, you took too long to answer!')
    except ValueError:
        await ctx.send('Please enter a valid number!')

def setup(bot):
    """Register all commands with the bot"""
    bot.add_command(commands.Command(fir_command, name='FIR', checks=[commands.has_permissions(kick_members=True)]))
    bot.add_command(commands.Command(quote_command, name='quote'))
    bot.add_command(commands.Command(flip_command, name='flip'))
    bot.add_command(commands.Command(spam_command, name='spam'))
    bot.add_command(commands.Command(meme_command, name='meme'))
    bot.add_command(commands.Command(crime_command, name='crime'))
    bot.add_command(commands.Command(av_command, name='av'))
    bot.add_command(commands.Command(chamarify_command, name='niggafy', checks=[commands.has_permissions(manage_roles=True)]))
    bot.add_command(commands.Command(unjail_command, name='deniggafy', checks=[commands.has_permissions(manage_roles=True)]))
    bot.add_command(commands.Command(cat_command, name='cat'))
    bot.add_command(commands.Command(kick_command, name='kick', checks=[commands.has_permissions(kick_members=True)]))
    bot.add_command(commands.Command(kick_troll_command, name='kick.', checks=[commands.has_permissions(kick_members=True)]))
    bot.add_command(commands.Command(eight_ball_command, name='8ball'))
    bot.add_command(commands.Command(quiz_command, name='quiz'))
    bot.add_command(commands.Command(help_command, name='help'))