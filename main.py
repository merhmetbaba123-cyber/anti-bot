import discord
from discord.ext import commands
from flask import Flask
from threading import Thread
import os
import difflib
import datetime

# --- WEB SUNUCUSU ---
app = Flask('')
@app.route('/')
def home(): return "Anti-Spam Sistemi Aktif!"

def run(): app.run(host='0.0.0.0', port=8080)
def keep_alive(): Thread(target=run).start()

# --- BOT AYARLARI ---
intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix='!', intents=intents)

# Mesaj geçmişini tutan sözlük
user_messages = {}

@bot.event
async def on_ready():
    print(f'{bot.user} aktif! Korumalar devrede.')

@bot.event
async def on_message(message):
    if message.author.bot or message.author.guild_permissions.administrator:
        return

    content = message.content.strip().lower()
    user_id = message.author.id

    # 1. KURAL: 1000 Karakter Sınırı (Sadece Sil)
    if len(content) > 1000:
        await message.delete()
        return

    # 2. KURAL: Alt Alta Çok Fazla Yazma (Sadece Sil)
    if content.count('\n') >= 4:
        await message.delete()
        return

    # 3. KURAL: AYNI VEYA ÇOK BENZER MESAJ (SİL + TİMEOUT)
    if user_id not in user_messages:
        user_messages[user_id] = []

    user_messages[user_id].append(content)

    if len(user_messages[user_id]) > 2: # Sadece son 2 mesajı tutuyoruz
        user_messages[user_id].pop(0)

    if len(user_messages[user_id]) >= 2:
        su_anki_mesaj = user_messages[user_id][-1]
        onceki_mesaj = user_messages[user_id][-2]

        # Benzerlik oranı (Aynı mesajsa ratio() 1.0 olur, yani 100% benzerlik)
        benzerlik = difflib.SequenceMatcher(None, su_anki_mesaj, onceki_mesaj).ratio()

        # Eğer mesajlar TAMAMEN AYNIYSA (1.0) veya %85'ten fazlası benziyorsa
        if benzerlik > 0.85 and len(su_anki_mesaj) > 3:
            try:
                # 1. Önce mesajı siliyoruz
                await message.delete()

                # 2. 5 Dakika Susturma Uyguluyoruz
                sure = datetime.timedelta(minutes=5)
                await message.author.timeout(sure, reason="Sürekli aynı veya benzer mesajlarla spam yapıldı.")

                # 3. Kanala bilgilendirme mesajı atıp siliyoruz (kanal kirlenmesin)
                info = await message.channel.send(f"⚠️ {message.author.mention}, aynı şeyleri spamladığın için 5 dakika susturuldun!")
                await info.delete(delay=5)

                # Hafızayı sıfırla ki süre bitince ilk mesajında tekrar ceza almasın
                user_messages[user_id] = []
                return

            except discord.errors.Forbidden:
                print("Botun yetkisi yetmiyor (Rolü en üstte olmalı!)")
            except Exception as e:
                print(f"Bir hata oluştu: {e}")

    await bot.process_commands(message)

# --- BAŞLATMA ---
if __name__ == "__main__":
    keep_alive()
    token = os.getenv('DISCORD_TOKEN')
    bot.run(token)