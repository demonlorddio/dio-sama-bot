import discord
from discord.ext import commands
import logging
import asyncio
import os
import threading
from http.server import HTTPServer, BaseHTTPRequestHandler
from dotenv import load_dotenv

# Load .env file (DISCORD_BOT_TOKEN lives there now — see .env.template)
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[logging.StreamHandler()]
)

# Initialize bot with intents
intents = discord.Intents.all()
intents.message_content = True
intents.members = True
bot = commands.Bot(command_prefix='!', intents=intents, help_command=None)

# Token is read from .env (DISCORD_BOT_TOKEN=...). .env is gitignored.
token = os.getenv('DISCORD_BOT_TOKEN')
if not token:
    raise RuntimeError(
        "DISCORD_BOT_TOKEN is not set. Add it to a .env file in this folder, "
        "or set the DISCORD_BOT_TOKEN environment variable."
    )

# Register command cogs once at import time. on_ready fires on every
# reconnect, so doing it there would re-register commands and trip
# CommandRegistrationError, silently breaking the bot.
import cmds
import pokemon
cmds.setup(bot)
pokemon.setup(bot)

@bot.event
async def on_ready():
    await bot.change_presence(activity=discord.Game(name="with yo mooom(prefix is !)"))
    logging.info(f'We have logged in as {bot.user}')


@bot.event
async def on_member_join(member):
    channel = bot.get_channel(1479478583360618648)
    if channel is None:
        logging.warning(f"Welcome channel not in cache; skipping welcome for {member.name}.")
        return
    name = member.display_name
    pfp = member.display_avatar
    embed = discord.Embed(
        title=f'{member.name} just joined the server',
        description=f'Welcome to the server, {name}',
        color=discord.Color.random()
    )
    embed.set_author(name=f'{member.name}', icon_url=f'{pfp}')
    embed.set_image(url='https://cdn.discordapp.com/attachments/1346462723994685572/1350360214687187015/meme.gif?ex=67d67473&is=67d522f3&hm=4c1e6d5e080932b4bb0dd4ea5e8539ac0bf20704556f85a4b796baaaa574711a&')
    embed.set_thumbnail(url=f'{pfp}')
    embed.set_footer(text='hope u Enjoy your stay, and have fun exploring the channels!')
    await channel.send(embed=embed)

@bot.event
async def on_message(message):
    if message.channel.id !=1479478583360618648:
        logging.info(f'{message.author}({message.channel}) : {message.content}')
    if message.author == bot.user:
        return
    if message.content.lower().startswith(('hello', 'hi')):
        if message.author.id == 1212223784845574208:
            await message.channel.send('Hello, my lord')
        else:
            await message.channel.send('Hello!')
    if message.content.lower().startswith('hm'):
        await message.channel.send(f'{message.content}m')
    await bot.process_commands(message)

async def close_bot():
    """Properly close the bot connection"""
    try:
        logging.info("Shutting down bot...")
        await bot.close()
        logging.info("Bot shutdown complete")
    except Exception as e:
        logging.error(f"Error during bot shutdown: {e}")

class HealthHandler(BaseHTTPRequestHandler):
    """Tiny HTTP server to keep Render free tier alive."""
    def do_GET(self):
        self.send_response(200)
        self.send_header('Content-Type', 'text/plain')
        self.end_headers()
        self.wfile.write(b'OK')
    def log_message(self, format, *args):
        pass  # suppress request logs

def start_health_server():
    port = int(os.getenv('PORT', 8080))
    server = HTTPServer(('0.0.0.0', port), HealthHandler)
    logging.info(f'Health check server running on port {port}')
    server.serve_forever()

def run_bot():
    """Run the Discord bot with reconnect enabled"""
    # Start health check server in background thread (keeps Render alive)
    threading.Thread(target=start_health_server, daemon=True).start()
    try:
        logging.info("Starting bot...")
        bot.run(token, reconnect=True)
    except discord.LoginFailure:
        logging.error("Invalid token provided. Please check your token.")
    except Exception as e:
        logging.error(f"Error running bot: {e}")

if __name__ == "__main__":
    run_bot()
