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
  try:
    response = requests.get("https://api.memegen.link/images/buzz/memes/memes_everywhere.webp")
    json_data = json.loads(response.text)
    if 'url' in json_data:
      return json_data['url']
    elif 'message' in json_data:
      return f"Error: {json_data['message']}"
    else:
      return "Could not retrieve meme. API response format changed."
  except Exception as e:
    return f"Error retrieving meme: {str(e)}"