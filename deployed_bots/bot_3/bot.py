
import asyncio
import os
from telethon import TelegramClient, events
from telethon.sessions import StringSession

API_ID = int(os.getenv("BOT_API_ID"))
API_HASH = os.getenv("BOT_API_HASH")
SESSION = os.getenv("BOT_SESSION")

client = TelegramClient(StringSession(SESSION), API_ID, API_HASH)

@client.on(events.NewMessage(pattern=r'\.ping'))
async def ping_handler(event):
    await event.reply("🏓 Pong! البوت يعمل بنجاح!")

@client.on(events.NewMessage(pattern=r'\.الاوامر'))
async def commands_handler(event):
    bot_id = os.getenv("BOT_ID", "Unknown")
    await event.reply(f"✅ البوت منصب بنجاح من منصة التنصيب!\n\nمعرف البوت: #{bot_id}\n\nالأوامر المتاحة:\n• .ping - اختبار البوت")

async def main():
    await client.start()
    bot_id = os.getenv("BOT_ID", "Unknown")
    print(f"✅ البوت {bot_id} يعمل الآن!")
    await client.run_until_disconnected()

if __name__ == "__main__":
    asyncio.run(main())
