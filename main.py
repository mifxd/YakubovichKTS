import os
import asyncio
from dotenv import load_dotenv
from aiohttp import web
from app.store.bot.bot import TelegramClient
from app.store.bot.handlers import handle_update
from app.store import Store
from app.base.config import setup_config

load_dotenv()

token = os.getenv("BOT_TOKEN")
bot = TelegramClient(token=token)

app_url = os.getenv("APP_URL", "http://localhost:8080")

async def handle_index(request):
    return web.FileResponse("static/frontend/index.html")


async def polling_task(app):
    offset = 0
    print("🤖 Бот начал опрос обновлений (Long Polling)...")

    await bot.delete_webhook()

    try:
        while True:
            updates = await bot.get_updates(offset=offset)

            if updates.get("ok"):
                for update in updates.get("result", []):
                    await handle_update(update, bot, app_url, app)
                    offset = update["update_id"] + 1

            await asyncio.sleep(0.1)

    except asyncio.CancelledError:
        print("⏸ Опрос обновлений остановлен.")
    except Exception as e:
        print(f"💥 Ошибка в цикле пуллинга: {e}")


async def on_startup(app: web.Application):
    await app.store.database.connect()
    await app.store.states.connect()
    await bot.init_session()

    app['bot_polling'] = asyncio.create_task(polling_task(app))
    print("🚀 База подключена. Сервер и бот запущены.")


async def on_cleanup(app: web.Application):
    app['bot_polling'].cancel()
    await app['bot_polling']

    await app.store.database.disconnect()
    await app.store.states.disconnect()
    await bot.stop_session()
    print("👋 Все системы остановлены.")

def setup_app():
    app = web.Application()
    app.config = setup_config()
    app.store = Store(app)
    app.database = app.store.database

    app.on_startup.append(on_startup)
    app.on_cleanup.append(on_cleanup)

    app.router.add_get("/", handle_index)
    app.router.add_static('/static/', path='static', name='static')

    return app


if __name__ == "__main__":
    app = setup_app()
    web.run_app(app, port=8080)