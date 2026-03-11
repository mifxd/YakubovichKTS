from static import msgs
import app.store.bot.keyboards as kb

async def handle_update(data: dict, bot, app_url: str, app):
    user_obj = None
    if "message" in data:
        user_obj = data["message"]["from"]
    elif "callback_query" in data:
        user_obj = data["callback_query"]["from"]

    if user_obj:
        user_id = user_obj["id"]
        name = user_obj.get("first_name") or f"User_{user_id}"

        await app.store.quiz.check_and_register_user(user_id, name)


    if "callback_query" in data:
        return await handle_callback(data["callback_query"], bot, app)

    message = data.get("message")
    if not message:
        return

    if "text" in message:
        if message["text"].startswith("/start"):
            return await handle_start_command(message, bot, app_url)

    if "chat_shared" in message:
        return await handle_chat_shared(message, bot, app_url)


async def handle_start_command(message, bot, app_url):
    chat_id = message["chat"]["id"]
    return await bot.send_message(
        chat_id=chat_id,
        text=msgs.start_msg,
        reply_markup=kb.start_keyboard(app_url),
        parse_mode="HTML"
    )

async def handle_chat_shared(message, bot, app_url):
    chat_id = message["chat"]["id"]
    shared_id = message["chat_shared"]["chat_id"]

    target_id = shared_id if str(shared_id).startswith("-") else int(f"-100{shared_id}")

    await bot.send_message(
        chat_id=target_id,
        text=msgs.chat_sharing["to_chat"],
        reply_markup=kb.group_mini_app_inline_button(app_url),
        parse_mode="HTML"
    )
    return await bot.send_message(
        chat_id=chat_id,
        text=msgs.chat_sharing["to_author"],
        parse_mode="HTML"
    )


async def handle_callback(callback, bot, app):
    data = callback.get("data")

    if data == "play_in_chat":
        chat_id = callback["message"]["chat"]["id"]
        user_id = callback["from"]["id"]
        user_name = callback["from"].get("first_name", "Игрок")

        result = await app.store.quiz.start_game(chat_id, user_id)
        status = result.get("status")

        if status == "created":
            await bot.send_message(chat_id, f"🎮 <b>{user_name}</b>, Игра создана! Кто еще хочет участвовать? (1/3)", parse_mode="HTML")

        elif status == "waiting":
            await bot.send_message(chat_id, f"✅ <b>{user_name}</b>, вы в игре! Ожидаем игроков... ({result['count']}/3)", parse_mode="HTML")

        elif status == "already_active":
            await bot.send_message(chat_id, f"⚠️ <b>{user_name}</b>, игра уже в разгаре, дождитесь окончания раунда.", parse_mode="HTML")

        elif status == "started":
            q = result["question"]
            await bot.send_message(
                chat_id,
                f"🚀 Поехали! Все игроки в сборе.\n\n"
                f"❓ Вопрос: {q.text}\n"
                f"📦 Слово: {result['game'].current_mask}"
            )