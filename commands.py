import random ,requests,json
def coin_flip():
  coin=['heads','tails']
  return random.choice(coin)
def spam(message,amount):
  return (f'{message}/n'*amount)
def get_quote():
  response = requests.get("https://zenquotes.io/api/random")
  json_data = json.loads(response.text)
  quote = json_data[0]['q'] + " -" + json_data[0]['a']
  return (quote)
def get_meme():
  # List of fallback meme URLs in case APIs fail
  fallback_memes = [
    "https://i.imgur.com/fdweMbO.mp4",
    "https://i.imgur.com/zo8IKJd.mp4",
    "https://i.imgur.com/G7Bm13Z.png",
    "https://i.imgur.com/sra2cOC.mp4",
    "https://i.imgur.com/PCiQSbl.jpeg"
  ]
  return random_meme['url']



def new_meme(link):
  return (f'New meme added: {link}')
  fallback_memes.append(link)
def avatar(user):
  return user.avatar.url

async def chamarify(user, guild):
  # Gives a role to the mentioned user
  import discord
  role = discord.utils.get(guild.roles, name="dalit(sc/st)")
  if role:
    await user.add_roles(role)
    return f"Added role 'dalit(sc/st)' to {user.name}"
  else:
    return f"Role 'dalit(sc/st)' not found"
