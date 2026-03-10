from static import msgs

async def handle_update(data: dict, bot, webhook_url: str):
    message = data.get("message")
    if not message:
        return

    text = message.get("text")
    chat_id = message.get("chat", {}).get("id")

    if not text or not chat_id:
        return

    if text == "/start":
        print("start")
        app_url = webhook_url.replace("/webhook", "")

        await bot.send_app_button(
            chat_id=chat_id,
            text=msgs.start_msg,
            button_text=msgs.app_button,
            url=app_url,
            parse_mode="HTML"
        )