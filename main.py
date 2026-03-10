import os
from dotenv import load_dotenv
from aiohttp import web

from app.store.bot.bot import TelegramClient
from app.store.bot.handlers import handle_update
from app.core.game import engine

from app.store import Store
from app.base.config import setup_config

load_dotenv()

token = os.getenv("BOT_TOKEN")
webhook_url = os.getenv("WEBHOOK_URL")
bot = TelegramClient(token=token, webhook_url=webhook_url)


async def handle_index(request):
    return web.FileResponse("static/frontend/index.html")

async def api_spin(request):
    try:
        data = await request.json()
    except:
        data = {}

    user_id = data.get("user_id", 0)

    game_result = engine.spin(user_id)
    return web.json_response(game_result)

async def handle_webhook(request):
    data = await request.json()
    await handle_update(data, bot, webhook_url)
    return web.Response(text="ok")

async def on_startup(app: web.Application):
    await app.store.database.connect()

    await bot.init_session()
    status = await bot.setup_webhook()
    print(f"🚀 Бот запущен. База подключена. Webhook: {status}")

async def on_cleanup(app: web.Application):
    await app.store.database.disconnect()
    await bot.stop_session()
    print("👋 Сервер остановлен.")

def setup_app():
    app = web.Application()

    app.config = setup_config()
    app.store = Store(app)

    app.on_startup.append(on_startup)
    app.on_cleanup.append(on_cleanup)

    app.router.add_get("/", handle_index)
    app.router.add_post("/webhook", handle_webhook)
    app.router.add_post("/api/spin", api_spin)
    app.router.add_static('/static/', path='static', name='static')

    return app

if __name__ == "__main__":
    app = setup_app()
    web.run_app(app, port=8080)