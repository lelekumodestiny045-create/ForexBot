import requests
import pandas as pd
import matplotlib.pyplot as plt
from io import BytesIO
from telegram import Bot
from datetime import datetime
import time

# ------------------- CONFIG -------------------
TELEGRAM_TOKEN = "8355081145:AAEnxVSHgIFiFW5hefIKkl00EqHk06_9CKM"
CHAT_ID = "@DollarDeeFX_bot"  # your bot’s channel or group
ALPHA_VANTAGE_KEY = "A2RG0SF5DOPJTYCT"

# Pairs to analyze (majors + some minors)
PAIRS = ["EURUSD","GBPUSD","USDJPY","AUDUSD","USDCAD","USDCHF","NZDUSD",
         "EURGBP","EURJPY","GBPJPY","AUDJPY","CHFJPY","EURCHF"]

INTERVAL = "60min"

# ------------------- FUNCTIONS -------------------
def fetch_data(pair):
    url = f"https://www.alphavantage.co/query?function=FX_INTRADAY&from_symbol={pair[:3]}&to_symbol={pair[3:]}&interval={INTERVAL}&apikey={ALPHA_VANTAGE_KEY}&outputsize=compact"
    response = requests.get(url)
    data = response.json()
    if "Time Series FX (60min)" not in data:
        return None
    df = pd.DataFrame(data[f"Time Series FX ({INTERVAL})"]).T
    df = df.rename(columns={
        "1. open":"Open",
        "2. high":"High",
        "3. low":"Low",
        "4. close":"Close"
    })
    df = df.astype(float)
    df = df.sort_index()
    return df

def analyze_pair(df):
    last_close = df['Close'].iloc[-1]
    prev_high = df['High'].iloc[-2]
    prev_low = df['Low'].iloc[-2]
    
    if last_close > prev_high:
        signal = "BUY"
        entry = last_close
        sl = df['Low'].iloc[-2]
        tp = last_close + (last_close - sl) * 1.5
        confidence = 70
    elif last_close < prev_low:
        signal = "SELL"
        entry = last_close
        sl = df['High'].iloc[-2]
        tp = last_close - (sl - last_close) * 1.5
        confidence = 70
    else:
        signal = None
        entry = sl = tp = confidence = None
    return signal, entry, sl, tp, confidence

def plot_chart(df, pair, entry=None, sl=None, tp=None):
    plt.figure(figsize=(10,5))
    plt.plot(df['Close'], label='Close')
    if entry: plt.axhline(entry, color='green', linestyle='--', label='Entry')
    if sl: plt.axhline(sl, color='red', linestyle='--', label='SL')
    if tp: plt.axhline(tp, color='blue', linestyle='--', label='TP')
    plt.title(f"{pair} - {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    plt.legend()
    buf = BytesIO()
    plt.savefig(buf, format='png')
    buf.seek(0)
    plt.close()
    return buf

def send_signal(bot, chat_id, pair, signal, entry, sl, tp, confidence, chart):
    message = f"💹 {pair} - {signal}\nEntry: {entry:.5f}\nSL: {sl:.5f}\nTP: {tp:.5f}\nConfidence: {confidence}%\nTimeframe: 1H"
    bot.send_photo(chat_id=chat_id, photo=chart, caption=message)

# ------------------- MAIN LOOP -------------------
bot = Bot(token=TELEGRAM_TOKEN)

while True:
    for pair in PAIRS:
        df = fetch_data(pair)
        if df is None:
            print(f"Data not fetched for {pair}")
            continue
        signal, entry, sl, tp, confidence = analyze_pair(df)
        if signal:
            chart = plot_chart(df, pair, entry, sl, tp)
            send_signal(bot, CHAT_ID, pair, signal, entry, sl, tp, confidence, chart)
            print(f"Sent signal for {pair}: {signal}")
        else:
            print(f"No signal for {pair} at this time")
    print("Waiting 1 hour for next check...")
    time.sleep(3600)
