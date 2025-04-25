import discord
from discord.ext import commands

# Set up the bot with default intents
intents = discord.Intents.all()
intents.message_content = True
intents.members = True
bot = commands.Bot(command_prefix="!", intents=intents)

# Define a custom view with a button
class MyView(discord.ui.View):
    @discord.ui.button(label="Click Me!", style=discord.ButtonStyle.primary)
    async def button_callback(self, button: discord.ui.Button, interaction: discord.Interaction):
        # Respond to the button click
        await interaction.response.send_message("Button clicked!")

# Event triggered when the bot is ready
@bot.event
async def on_ready():
    print(f'Logged in as {bot.user}')

# Define a command that sends a message with a button
@bot.command()
async def button(ctx):
    # Ensure the bot is ready before sending the message
    if bot.is_ready():
        view = MyView()
        await ctx.send("Here is a button for you!", view=view)
    else:
        await ctx.send("Bot is not ready yet. Please try again later.")

# Run the bot with the provided token
token = 'MTM0NjM5NzY0ODExODM0OTkxNg.GF5BSW.fcQN4zmRSKZsyylgWod2u9BcE6WMUEbERbd86o'  # os.getenv('secret_key')
bot.run(token)