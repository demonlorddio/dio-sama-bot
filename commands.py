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
  response=requests.get("https://meme-api.com/gimme")
  json_data=json.loads(response.text)
  meme=json_data['url']
  return meme