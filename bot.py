import os
import time
import requests
from bs4 import BeautifulSoup
from telegram import Bot
from telegram.error import TelegramError

# Environment variables (hosting e set korbe)
BOT_TOKEN = os.getenv('BOT_TOKEN')
CHANNEL_ID = os.getenv('CHANNEL_ID')
AMAZON_AFFILIATE_TAG = os.getenv('AMAZON_AFFILIATE_TAG', 'yourtag-21')  # tomar tag dao

if not BOT_TOKEN or not CHANNEL_ID:
    print("Error: BOT_TOKEN or CHANNEL_ID missing!")
    exit(1)

bot = Bot(token=BOT_TOKEN)
posted_deals = set()  # duplicate avoid korte

def scrape_amazon_deals():
    url = "https://www.amazon.in/gp/goldbox"
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
    
    try:
        response = requests.get(url, headers=headers, timeout=15)
        soup = BeautifulSoup(response.text, 'html.parser')
        
        deals = []
        items = soup.find_all('div', class_=lambda x: x and 'deal' in x.lower())[:8]
        
        for item in items:
            title = item.find('span', class_='a-truncate-full') or item.find('div', {'class': 'deal-title'})
            price = item.find('span', class_='a-price-whole') or item.find('span', class_='a-offscreen')
            link_tag = item.find('a', href=True)
            
            if title and price and link_tag:
                title_text = title.get_text(strip=True)[:120]
                price_text = price.get_text(strip=True)
                link = "https://www.amazon.in" + link_tag['href']
                
                if '?' in link:
                    link += f"&tag={AMAZON_AFFILIATE_TAG}"
                else:
                    link += f"?tag={AMAZON_AFFILIATE_TAG}"
                
                deal_key = title_text + price_text
                if deal_key not in posted_deals:
                    deals.append({'title': title_text, 'price': price_text, 'link': link})
                    posted_deals.add(deal_key)
        
        return deals[:4]  # max 4 ta post per cycle
    
    except Exception as e:
        print(f"Scrape error: {e}")
        return []

print("✅ Bot started! Checking Amazon deals every 15 minutes...")

while True:
    print("🔍 Checking new deals...")
    new_deals = scrape_amazon_deals()
    
    if new_deals:
        print(f"Found {len(new_deals)} new deals - Posting...")
        for deal in new_deals:
            message = f"🔥 **Amazon Loot Deal!**\n\n" \
                      f"**{deal['title']}**\n" \
                      f"💰 Price: ₹{deal['price']}\n\n" \
                      f"👉 [Buy Now]({deal['link']})\n\n" \
                      f"#AmazonDeals #Loot"
            
            try:
                bot.send_message(chat_id=CHANNEL_ID, text=message, parse_mode='Markdown', disable_web_page_preview=False)
                print(f"✅ Posted: {deal['title'][:60]}...")
                time.sleep(5)  # flood avoid
            except Exception as e:
                print(f"Post error: {e}")
    else:
        print("No new deals right now.")
    
    time.sleep(900)  # 15 minute por por check (900 seconds)
