import random, requests, json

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

def get_meme(amount=1):
  # Fetch memes from a real meme API
  response = requests.get("https://meme-api.herokuapp.com/gimme")
  if response.status_code == 200:
    meme_data = response.json()
    meme_urls = [meme_data['url']]

    # Fetch additional memes if amount > 1
    for _ in range(amount - 1):
      response = requests.get("https://api.imgflip.com/get_memes")
      if response.status_code == 200:
        meme_data = response.json()
        meme_urls.append(meme_data['url'])

    return meme_urls
  else:
    # Fallback to local JSON file if API fails
    with open('memes.json', 'r') as f:
      meme_urls = json.load(f)
    return random.sample(meme_urls, min(amount, len(meme_urls)))

def new_meme(link):
  # Add a new meme URL to the JSON file
  with open('memes.json', 'r') as f:
    meme_urls = json.load(f)
  meme_urls.append(link)
  with open('memes.json', 'w') as f:
    json.dump(meme_urls, f)
  return f'New meme added: {link}'

def avatar(user):
  return user.avatar.url

async def chamarify(user, guild):
  # Gives a role to the mentioned user
  import discord
  role = discord.utils.get(guild.roles, id=1335690787949776937)

  if role:
    # Remove all roles from the user
    await user.remove_roles(*user.roles[1:])
    
    # Add the specified role
    await user.add_roles(role)
    
    return f"chal be {user.name}, chamar bann ja."
  else:
    return f"Role 'dalit(sc/st)' not found"

def solve():
  operator = random.choice(['+','-','*','/'])
  num1 = random.randint(1,100)
  num2 = random.randint(1,100)
  if operator == '+':
    result = num1 + num2
  elif operator == '-':
    result = num1 - num2  
  elif operator == '*':
    result = num1 * num2
  elif operator == '/':
    result = num1 / num2
  return (f'{num1} {operator} {num2} = ?'),result