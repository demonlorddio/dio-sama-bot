
import discord
from discord.ext import commands
import os
import traceback

# Set up intents properly
intents = discord.Intents.default()
intents.message_content = True
intents.members = True

# Create bot with proper intents
client = commands.Bot(command_prefix='!', intents=intents)

# Get token from environment variables
token = os.environ.get('secret_key')
if not token:
    print("WARNING: 'secret_key' environment variable not found!")
    print("Please set your Discord bot token as a secret named 'secret_key'")
else:
    print("Token found in environment variables")

@client.event
async def on_ready():
    print(f'We have logged in as {client.user}')
    print(f'Bot is in {len(client.guilds)} servers')
    
@client.event
async def on_error(event, *args, **kwargs):
    print(f'Error in {event}:')
    traceback.print_exc()
    
@client.event
async def on_message(message):
    if message.author == client.user:
        return
        
    print(f"Message received: {message.content} from {message.author}")
    
    # This is needed to make commands work
    await client.process_commands(message)

@client.command()
async def hello(ctx):
    await ctx.send("Hello!")
    print(f"Sent hello message to {ctx.author}")

# Run the bot with error handling
try:
    if not token:
        print("ERROR: Discord token not found. Make sure 'secret_key' is set in your environment variables.")
    else:
        client.run(token)
except discord.errors.LoginFailure:
    print("ERROR: Invalid Discord token. Please check your token and try again.")
except Exception as e:
    print(f"ERROR: An unexpected error occurred: {e}")
    traceback.print_exc()
