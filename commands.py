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
    "https://i.imgur.com/A7yBSGc.jpeg",
    "https://i.imgur.com/YbGSbJB.jpeg",
    "https://i.imgur.com/QxZ76wA.jpeg",
    "https://i.imgur.com/oUAVTc2.jpeg",
    "https://i.imgur.com/OKaRIBS.jpeg"
  ]
  
  try:
    # First try the Reddit meme API
    response = requests.get("https://meme-api.herokuapp.com/gimme")
    json_data = json.loads(response.text)
    if 'url' in json_data:
      return json_data['url']
    
    # If that fails, try another API
    response = requests.get("https://api.imgflip.com/get_memes")
    json_data = json.loads(response.text)
    if 'data' in json_data and 'memes' in json_data['data'] and len(json_data['data']['memes']) > 0:
      random_meme = random.choice(json_data['data']['memes'])
      if 'url' in random_meme:
        return random_meme['url']
    
    # If all APIs fail, return a fallback meme
    return random.choice(fallback_memes)
  except Exception as e:
    # On any error, return a fallback meme
    return random.choice(fallback_memes)