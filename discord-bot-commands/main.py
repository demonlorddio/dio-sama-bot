import sqlite3
import time,random,datetime
import discord
from discord.ext import commands
#from pokemon import game
import requests
from commands import coin_flip,solve, get_quote, get_meme, new_meme, avatar, chamarify
import asyncio
intents = discord.Intents.all()
intents.message_content = True
intents.members = True

bot = commands.Bot(command_prefix='!', intents=intents, help_command=None)

@bot.event
async def on_ready():
    await bot.change_presence(activity=discord.Game(name="with yo mooom(prefix is !)"))
    print(f'We have logged in as {bot.user}')
    channel = bot.get_channel(1334013350841159752)
    await channel.send('swagat nhi karoge hamara?')
    db = sqlite3.connect('warning.sqlite')
    cursor = db.cursor()
    cursor.execute('create table if not exists warning(user_id int, reason text, time int)')

@bot.event
async def on_member_join(member):
    channel = bot.get_channel(1334013350841159752)
    name = member.display_name
    pfp = member.display_avatar
    embed = discord.Embed(title=f'{member.name} just joined the server', description=f'Welcome to the server,{name} ', color=discord.Color.random())
    embed.set_author(name=f'{member.name}', icon_url=f'{pfp}')
    embed.set_image(url=f'https://cdn.discordapp.com/attachments/1346462723994685572/1350360214687187015/meme.gif?ex=67d67473&is=67d522f3&hm=4c1e6d5e080932b4bb0dd4ea5e8539ac0bf20704556f85a4b796baaaa574711a&')
    embed.set_thumbnail(url=f'{pfp}')
    embed.set_footer(text='hope u Enjoy your stay, and have fun exploring the channels!')
    await channel.send(embed=embed)

@bot.group(name='help', invoke_without_command=True)
async def help(ctx):
    commands_list = [command.name for command in bot.commands]
    commands_str = '\n'.join(commands_list)
    embed = discord.Embed(title="Available Commands", description=commands_str, color=discord.Color.blue())
    await ctx.send(embed=embed)


async def addwarn(ctx,user, reason):
    db = sqlite3.connect('warning.sqlite')
    cursor = db.cursor()
    cursor.execute('insert into warning(user_id, reason, time) values(?,?,?)', (user.id, reason, time.time()))
    db.commit()

@bot.command(name='FIR')
@commands.has_permissions(kick_members=True)
async def warn(ctx, member: discord.Member, *, reason: str = 'No reason provided'):
    await addwarn(ctx, member, reason)
    embed = discord.Embed(title="FIR Report", color=discord.Color.red())
    embed.set_thumbnail(url=f'{member.display_avatar}')
    embed.add_field(name="Offender", value=member.mention, inline=False)
    embed.add_field(name="Reason", value=reason, inline=False)
    embed.add_field(name="Reported by", value=ctx.author.mention, inline=False)
    embed.add_field(name="Date", value=datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), inline=False)
    embed.set_footer(text="This is an official FIR report.")
    await ctx.send(embed=embed)
    db = sqlite3.connect('warning.sqlite')
    cursor = db.cursor()
    cursor.execute('select * from warning where user_id = ?', (member.id,))
    data = cursor.fetchall()
@bot.command(name='quote')
async def quote(ctx):
    quote = get_quote()
    await ctx.send(quote)


@bot.command(name='flip')
async def flip(ctx):
    await ctx.send(coin_flip())

@bot.command(name='spam')
async def spam_message(ctx):
    message = ctx.message.content
    try:
        amount, text = message.split(' ')[1:]
        amount = int(amount)
        text= str(text)
        for _ in range(amount):
            await ctx.send(text)
    except ValueError:
        await ctx.send('Please provide a valid amount. Use !spam <amount> <message>')
        return
    
@bot.command(name='meme')
async def meme(ctx, amount: int = 1):
  amount = min(max(amount, 1), 10)  # Ensure amount is between 1 and 10
  memes = get_meme(amount)
  for meme in memes:
    await ctx.send(meme)

@bot.command(name='newmeme')
async def newmeme_command(ctx):
    link = ctx.message.content.split(' ')[1:]
    await ctx.send(new_meme(link))

@bot.command(name='av')
async def av(ctx):
    try:
        user = ctx.message.mentions[0]
    except IndexError:
        user = ctx.author
    embed = discord.Embed(title=f"{user.name}'s Avatar")
    embed.set_image(url=avatar(user))
    await ctx.send(embed=embed)

@bot.command(name='chamarify')
@commands.has_permissions(manage_roles=True)
async def chamarify_command(ctx):
    try:
        user = ctx.message.mentions[0]
        if user == ctx.author:
            await ctx.send("You can't chamarify yourself")
            return
        if user.id == 1212223784845574208:
            await ctx.send('chall be lavde , baap ko chamar banayega?')
            time.sleep(2)
            await ctx.send('teri maa ki chut')
            time.sleep(1)
            await ctx.send('ab chamar bann ja')
            user = ctx.author

        result = await chamarify(user, ctx.guild)
        embed = discord.Embed(title=result)
        embed.set_image(url='https://cdn.discordapp.com/attachments/1242515522353103003/1346720720180477952/Untitled_video_-_Made_with_Clipchamp.gif?ex=67c936e8&is=67c7e568&hm=a00e21f723777f6a78841b150c9b05e043a5bc1b1385469d5af7895a451ae550&')
        await ctx.send(embed=embed)

    except IndexError:
        await ctx.send('Please mention a user to chamarify. Use !chamarify @username')
@bot.command(name='cat')
async def cat(ctx):
    url = 'https://api.thecatapi.com/v1/images/search'
    response = requests.get(url)
    img = response.json()
    embed = discord.Embed(title='Here is a cat image', color=discord.Color.pink())
    
    embed.set_image(url=img[0]['url'])
    await ctx.send(embed=embed)

@bot.command(name='kick')
@commands.has_permissions(kick_members=True)
async def kick(ctx, member: discord.Member, *, reason=None):
    if member.id == 1212223784845574208:
        await ctx.send('You cannot kick my lord')
        return
    if reason==None:
        reason = 'No reason provided'
    await ctx.guild.kick(member)
    embed = discord.Embed(title=f'chal be {member.name}, nikal ja yaha se', description=f'Reason: {reason}', color=discord.Color.dark_orange())
    embed.set_image(url='https://cdn.discordapp.com/attachments/1346462723994685572/1350390916128440421/meme.gif?ex=67d6910b&is=67d53f8b&hm=9106e8c39ee6c417951a0fd7dc4882b68301415a03c9e964e520ac36737ceeec&')
    await ctx.send(embed=embed)
@bot.command(name='kick.')
@commands.has_permissions(kick_members=True)
async def kick(ctx, member: discord.Member, *, reason=None):
    if member.id == 1212223784845574208:
        await ctx.send('You cannot kick my lord')
        return
    if reason==None:
        reason = 'No reason provided'
    embed = discord.Embed(title=f'chal be {member.name}, nikal ja yaha se', description=f'Reason: {reason}', color=discord.Color.dark_orange())
    embed.set_image(url='https://cdn.discordapp.com/attachments/1346462723994685572/1350390916128440421/meme.gif?ex=67d6910b&is=67d53f8b&hm=9106e8c39ee6c417951a0fd7dc4882b68301415a03c9e964e520ac36737ceeec&')
    await ctx.send(embed=embed)
    time.sleep(10)
    await ctx.send(f'{member.mention} ullu banaya bada maja aaya 🤣🤣')

@bot.command(name='8ball')
async def eight_ball(ctx, *, question):
    responses = ['It is certain.',
                 'It is decidedly so.',
                 'Without a doubt.',
                 'Yes - definitely.',
                 'You may rely on it.',
                 'As I see it, yes.',
                 'Most likely.',
                 'Outlook good.',
                 'Yes.',
                 'Signs point to yes.',
                 'Reply hazy, try again.',
                 'Ask again later.',
                 'Better not tell you now.',
                 'Cannot predict now.',
                 'Concentrate and ask again.',
                 "Don't count on it.",
                 'My reply is no.',
                 'My sources say no.',
                 'Outlook not so good.',
                 'Very doubtful.']
    await ctx.send(f'Question: {question}\nAnswer: {random.choice(responses)}')
@bot.command(name='quiz')
async def quiz(ctx):
    question,result = solve()
    await ctx.send(question)
    def check(m):
        return m.author == ctx.author
    try:
        answer = await bot.wait_for('message', check=check, timeout=10)
    except asyncio.TimeoutError:
        return await ctx.send('Sorry, you took too long to answer!')
    @bot.command(name='quiz')
    async def quiz(ctx, time_limit: int = 20):
        question, result = solve()
        await ctx.send(question)
        
        def check(m):
            return m.author == ctx.author
        
        try:
            answer = await bot.wait_for('message', check=check, timeout=time_limit)
        except asyncio.TimeoutError:
            return await ctx.send('Sorry, you took too long to answer!')
        
        if float(answer.content) == result:
            await ctx.send('Correct!')
        else:
            await ctx.send('Incorrect! The correct answer was ' + str(result))
@bot.event
async def on_message(message):
    print(f'{message.author}({message.channel}) : {message.content}')
    if message.author == bot.user:
        return
    if message.content.startswith('hello') or  message.content.startswith( 'hi'):
        if message.author.id == 1212223784845574208:
            await message.channel.send('Hello, my lord')
        else:
            await message.channel.send('Hello!')
    if message.content.startswith('hm') and ' ' not in message.content:
        await message.channel.send(f'{message.content}m')
    await bot.process_commands(message)
token = 'MTM0NjM5NzY0ODExODM0OTkxNg.GF5BSW.fcQN4zmRSKZsyylgWod2u9BcE6WMUEbERbd86o'  # os.getenv('secret_key')
bot.run(token)