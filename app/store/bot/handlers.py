import io
import os
import asyncio
import random

from static import msgs
from static.certificate import generate_certificate
import app.store.bot.keyboards as kb

from app.store.bot.better_emoji import letters, emoji
from app.store.bot.error_messages import error_msgs

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
TEMPLATE_PATH = os.path.join(CURRENT_DIR, 'certificate.jpg')

def return_better_letters(mask):
    return ''.join(letters.get(char, char) for char in mask)

def return_entire_mask(mask):
    return f'📦 Слово:\n{return_better_letters(mask)}'

async def return_error_msg(chat_id, user_name, res, bot):
    template_func = error_msgs.get(res.get("error"))
    payload = {
        "emoji": emoji["warning"],
        "name": user_name,
        "mask": return_entire_mask(res['current_mask']),
        "current": res.get('current_player')
    }
    text = template_func(payload)
    return await bot.send_message(chat_id, text, parse_mode="HTML", reply_markup=kb.game_controls(res["current_mask"]))

async def send_user_certificate(chat_id, user_name, bot):
    img = generate_certificate(user_name)

    bio = io.BytesIO()
    img.save(bio, 'PNG')
    bio.seek(0)

    bio.name = "certificate.png"

    return await bot.send_document(
        chat_id=chat_id,
        document=bio,
        caption=f"{emoji['star']} <b>Почётную грамоту победителю — в студию!</b>",
        parse_mode="HTML",
        reply_markup=kb.group_mini_app_inline_button(chat_id)
    )

async def handle_update(data: dict, bot, app_url: str, app):
    is_callback = "callback_query" in data
    update_type = "callback_query" if is_callback else "message"

    raw_obj = data.get(update_type)
    if not raw_obj:
        return

    user = raw_obj["from"]
    user_id = user["id"]
    user_name = user.get("first_name") or f"User_{user_id}"

    message = raw_obj.get("message") if is_callback else raw_obj
    await app.store.quiz.check_and_register_user(user_id, user_name)

    if is_callback:
        return await handle_callback(raw_obj, bot, app)

    if "users_shared" in message:
        return await handle_contact_shared(message, bot, app)

    if "chat_shared" in message:
        return await handle_chat_shared(message, bot, app_url)

    state, temp_data = await app.store.states.get_state(user_id)
    if state:
        return await handle_fsm_logic(message, bot, app, state, temp_data)

    if "text" in message:
        return await route_text_messages(message, bot, app, app_url)

async def route_text_messages(message, bot, app, app_url):
    text = message["text"].strip()

    if text.startswith("/"):
        command_part = text.split()[0].split("@")[0]
        if command_part == "/start":
            text = "/start"

    text_map = {
        "/start": handle_start_command,
        "⭐️ Админ-панель": handle_admin_panel,
        "Назад в панель": handle_admin_panel,
        "Выйти из панели": handle_start_command,
        "👤 Администраторы": handle_admin_list,
        "Вернуться к списку": handle_admin_list,
        "💭 Управлять вопросами": handle_questions_list,
        "Вернуться к словам": handle_questions_list,
        "➕ Добавить вопрос": start_add_question_flow,
    }

    if text in text_map:
        handler = text_map[text]
        return await handler(message, bot, app, app_url)\
            if handler == handle_start_command else await handler(message, bot, app)

    if any(text.startswith(p) for p in ["🛡", "🗑", "📚 ID:", "❓ Удалить"]):
        return await handle_admin_text_logic(message, bot, app, text)

    chat_id = message["chat"]["id"]
    user_id = message["from"]["id"]
    room = await app.store.quiz.get_active_room(chat_id, user_id)

    if room and room.status == "active":
        if room.step_status == "guessing_word":
            return await handle_game_text_logic(message, bot, app, text)

        if len(text) == 1 or text.isdigit():
            return await handle_game_text_logic(message, bot, app, text)


async def handle_start_command(message, bot, app, app_url):
    chat_id = message["chat"]["id"]
    if int(chat_id) > 0:
        admin = await app.store.quiz.is_admin(chat_id)
        return await bot.send_message(
            chat_id=chat_id,
            text=msgs.start_msg,
            reply_markup=kb.start_keyboard(app_url, admin),
            parse_mode="HTML"
        )
    else:
        return await bot.send_message(
            chat_id=chat_id,
            text=msgs.chat_sharing["to_chat"],
            reply_markup=kb.group_mini_app_inline_button(chat_id),
            parse_mode="HTML"
        )


async def handle_game_text_logic(message, bot, app, text):
    chat_id = int(message["chat"]["id"])
    user_id = message["from"]["id"]
    user_name = message["from"].get("first_name", "Игрок")

    room = await app.store.quiz.get_active_room(chat_id, user_id)
    if not room or room.status != "active":
        return

    if room.step_status == "guessing" and len(text) == 1:
        await app.store.states.delete_last_message(chat_id, bot)
        res = await app.store.quiz.guess_the_letter(user_id, room.id, text.upper())
        return await process_game_result(chat_id, res, bot, user_name, user_id, app, step="guess")

    if room.step_status == "choosing_letter":
        await app.store.states.delete_last_message(chat_id, bot)
        if not text.isdigit():
            msg = f"{emoji['warning']} <b>{user_name}</b>, нужно назвать <u>номер</u> буквы!"
            return await bot.send_message(chat_id, msg, parse_mode="HTML")

        res = await app.store.quiz.choose_the_letter(user_id, room.id, int(text))
        return await process_game_result(chat_id, res, bot, user_name, user_id, app, step="choose")

    if room.step_status == "guessing_word":
        await app.store.states.delete_last_message(chat_id, bot)
        res = await app.store.quiz.guess_the_word(user_id, room.id, text)
        return await process_game_result(chat_id, res, bot, user_name, user_id, app, step="word")

async def process_game_result(chat_id, res, bot, user_name, user_id, app, step):
    if "error" in res:
        sent_msg = await return_error_msg(chat_id, user_name, res, bot)
    else:
        score = res.get('score', 0)
        score_info = f"\n💰 Ваш счет: <b>{score}</b>"
        mask_text = return_entire_mask(res['new_mask'])

        if res.get("winner"):
            msg = f"{emoji["cup"]} <b>ПОБЕДА!</b> <a href='tg://user?id={user_id}'>{user_name}</a> угадал слово!\n{mask_text}{score_info}"
            await bot.send_message(chat_id, msg, parse_mode="HTML")
            await bot.send_chat_action(chat_id, "upload_document")
            return await send_user_certificate(chat_id, user_name, bot)

        if step == "word" and not res["success"]:
            if res.get("game_over"):
                msg = (f"{emoji['wrong']} Неверно! Слово <i>'{res['guess']}'</i> не подходит. "
                       f"<b>{user_name}</b> покидает игру.\n\n"
                       f"⚠️ Участников не осталось, партия завершена.")
                return await bot.send_message(chat_id, msg, parse_mode="HTML", reply_markup=kb.group_mini_app_inline_button(chat_id))
            else:
                msg = (f"{emoji['wrong']} Слово <b>'{res['guess']}'</b> не подходит!\n"
                       f"<b>{res['exited_user_name']}</b> выбывает из игры! 🚪\n\n"
                       f"🌟 Ход переходит к <b>{res['current_player']}</b>.\n"
                       f"Слово: {mask_text}")
        else:
            if step == "choose":
                header = f"{emoji['star']} Открыть букву по номеру!"
            else:
                header = f"{emoji['correct']} Есть такая буква!" if res["success"] else f"{emoji['wrong']} Буквы нет."

            if res["success"]:
                msg = f"{header}\n{mask_text}{score_info}\n\n🌟 Ход остается у <b>{res['next_player_name']}</b>!"
            else:
                msg = f"{header} {score_info}\n\n⏭ Ход переходит к <b>{res['next_player_name']}</b>"

        keyboard_mask = res.get('current_mask') or res.get('new_mask')
        sent_msg = await bot.send_message(
            chat_id, msg,
            reply_markup=kb.game_controls(keyboard_mask),
            parse_mode="HTML"
        )

    if sent_msg.get("ok"):
        await app.store.states.save_last_message(chat_id, sent_msg["result"]["message_id"])


async def handle_admin_text_logic(message, bot, app, text):
    parts = text.split()

    if text.startswith("🛡") and parts[1].isdigit():
        return await handle_admin_manage(message, bot, app, parts[1])

    if text.startswith("🗑") and "Удалить" in text and parts[2].isdigit():
        return await delete_admin_from_list(message, bot, app, int(parts[2]))

    if "📚 ID:" in text:
        question_id = text.split(";")[0].split(":")[1].strip()
        return await handle_question_manage(message, bot, app, question_id)

    if text.startswith("❓ Удалить") and parts[-1].isdigit():
        return await delete_question_from_list(message, bot, app, int(parts[-1]))

async def handle_admin_panel(message, bot, app):
    chat_id = message["chat"]["id"]
    admin = await app.store.quiz.is_admin(chat_id)
    if admin:
        return await bot.send_message(chat_id, "Выберите действие", reply_markup=kb.admin_keyboard())

async def handle_admin_list(message, bot, app):
    chat_id = message["chat"]["id"]
    admin = await app.store.quiz.is_admin(chat_id)
    if admin:
        admins = await app.store.quiz.get_list_of_admins()
        return await bot.send_message(chat_id, "Вы можете добавить админа или управлять текущим списком",
                                      reply_markup=kb.admins_list_keyboard(admins))

async def handle_admin_manage(message, bot, app, admin_id):
    chat_id = message["chat"]["id"]
    admin = await app.store.quiz.is_admin(chat_id)
    if admin:
        return await bot.send_message(chat_id, "Хотите удалить этого администратора?",
                                      reply_markup=kb.actions_with_admin_keyboard(admin_id))

async def delete_admin_from_list(message, bot, app, admin_id):
    chat_id = message["chat"]["id"]
    admin = await app.store.quiz.is_admin(chat_id)
    if admin:
        try:
            if admin_id != chat_id:
                await app.store.quiz.delete_admin(admin_id)
                admins = await app.store.quiz.get_list_of_admins()
                return await bot.send_message(chat_id, "✅ Администратор удалён из базы",
                                              reply_markup=kb.admins_list_keyboard(admins))
            else:
                return await bot.send_message(chat_id, "Вы не можете удалить самого себя ☝️")
        except Exception as e:
            print(f"💥 Ошибка при удалении админа {admin_id}: {e}")
            return await bot.send_message(chat_id, "🚑 Произошла внутренняя ошибка при попытке удаления.")


async def handle_questions_list(message, bot, app):
    chat_id = message["chat"]["id"]
    admin = await app.store.quiz.is_admin(chat_id)
    if admin:
        questions = await app.store.quiz.get_list_of_questions()
        return await bot.send_message(chat_id, "Вы можете добавить новый вопрос либо управлять текущими",
                                      reply_markup=kb.question_list_keyboard(questions))

async def handle_question_manage(message, bot, app, question_id):
    chat_id = message["chat"]["id"]
    admin = await app.store.quiz.is_admin(chat_id)
    if admin:
        return await bot.send_message(chat_id, "Хотите удалить этот вопрос?",
                                      reply_markup=kb.actions_with_question_keyboard(question_id))

async def delete_question_from_list(message, bot, app, question_id):
    chat_id = message["chat"]["id"]
    admin = await app.store.quiz.is_admin(chat_id)
    if admin:
        try:
            await app.store.quiz.delete_question(question_id)
            questions = await app.store.quiz.get_list_of_questions()
            return await bot.send_message(chat_id, "✅ Вопрос удалён из списка", reply_markup=kb.question_list_keyboard(questions))
        except Exception as e:
            print(f"💥 Ошибка при удалении вопроса: {e}")
            return await bot.send_message(chat_id, "🚑 Произошла внутренняя ошибка при попытке удаления. Возможно, это слово используется сейчас в игре.")

async def start_add_question_flow(message, bot, app):
    chat_id = message["chat"]["id"]

    await app.store.states.set_state(chat_id, "WAITING_QUESTION_TEXT")
    return await bot.send_message(chat_id, "📝 Введите текст вопроса:", reply_markup=kb.question_cancel())


async def handle_contact_shared(message, bot, app):
    chat_id = message["chat"]["id"]
    shared_id = message["users_shared"]["user_ids"][0]

    await app.store.quiz.create_admin(int(shared_id))
    admins = await app.store.quiz.get_list_of_admins()
    return await bot.send_message(chat_id, text="👥 Новый админ успешно добавлен в базу",
                                  reply_markup=kb.admins_list_keyboard(admins))

async def handle_chat_shared(message, bot, app_url):
    chat_id = message["chat"]["id"]
    shared_id = message["chat_shared"]["chat_id"]

    target_id = shared_id if str(shared_id).startswith("-") else int(f"-100{shared_id}")

    await bot.send_message(
        chat_id=target_id,
        text=msgs.chat_sharing["to_chat"],
        reply_markup=kb.group_mini_app_inline_button(chat_id),
        parse_mode="HTML"
    )
    return await bot.send_message(
        chat_id=chat_id,
        text=msgs.chat_sharing["to_author"],
        parse_mode="HTML"
    )


async def handle_fsm_logic(message, bot, app, state, temp_data):
    user_id = message["from"]["id"]
    chat_id = message["chat"]["id"]
    text = message.get("text", "")

    if text in ["⏸️ Отмена"]:
        await app.store.states.clear_state(user_id)
        questions = await app.store.quiz.get_list_of_questions()
        return await bot.send_message(chat_id, "❌ Создание вопроса отменено.", reply_markup=kb.question_list_keyboard(questions))

    if state == "WAITING_QUESTION_TEXT":
        await app.store.states.set_state(
            user_id,
            "WAITING_QUESTION_ANSWER",
            data={"question": text}
        )
        return await bot.send_message(chat_id, "✅ Вопрос записан! Теперь введите ответ (одно слово):", reply_markup=kb.question_cancel())

    if state == "WAITING_QUESTION_ANSWER":
        question = temp_data.get("question")
        answer = text.strip().upper()

        if len(answer.split()) > 1:
            return await bot.send_message(chat_id, "⚠️ Ответ должен состоять из одного слова. Попробуйте еще раз:", reply_markup=kb.question_cancel())

        success = await app.store.quiz.create_question(question, answer)

        questions = await app.store.quiz.get_list_of_questions()
        if success:
            await app.store.states.clear_state(user_id)
            return await bot.send_message(chat_id, "🎉 Вопрос успешно создан и сохранён в базу!", reply_markup=kb.question_list_keyboard(questions))
        else:
            return await bot.send_message(chat_id, "💥 Ошибка при сохранении на сервере!", reply_markup=kb.question_list_keyboard(questions))


async def handle_callback(callback, bot, app):
    data = callback.get("data")
    chat_id = callback["message"]["chat"]["id"]
    user_id = callback["from"]["id"]
    user_name = callback["from"].get("first_name", "Игрок")
    message_id = callback["message"]["message_id"]

    if data not in ["ignore"]:
        await bot.delete_message(chat_id, message_id)

    if data == "leave_lobby":
        room = await app.store.quiz.get_active_room(chat_id, user_id)
        if room and room.status == "waiting":
            await app.store.quiz.leave_lobby(user_id, room.id)
            count = await app.store.quiz.count_players_in_room(room.id)
            await bot.send_message(chat_id, f"🏃 <b>{user_name}</b> покинул лобби. Участников: {count}/3",
                                   parse_mode="HTML", reply_markup=kb.lobby_keyboard(count))
        return

    if data == "force_start":
        room = await app.store.quiz.get_active_room(chat_id, user_id)
        count = await app.store.quiz.count_players_in_room(room.id)
        if room and room.host_id == user_id:
            if count >= 2:
                game, question = await app.store.quiz.activate_game(room.id)

                first_player = await app.store.quiz.get_player_info_by_index(game_id=game.id, index=0)
                sent_msg = await bot.send_message(chat_id,
                                       f"{emoji['rocket']} Хозяин запустил игру! Первый ход у <b>{first_player["name"]}</b>!\n\n❓ Вопрос: {question.text}\n\n{return_entire_mask(game.current_mask)}",
                                       reply_markup=kb.game_controls(game.current_mask), parse_mode="HTML")
                await app.store.states.save_last_message(chat_id, sent_msg["result"]["message_id"])
        else:
            await bot.send_message(chat_id, f"<b>{user_name}</b>, этой кнопкой может пользоваться только инициатор игры.\nУчастников: {count}/3",
                                   reply_markup=kb.lobby_keyboard(current_count=count), parse_mode="HTML")

    if data == "spin_wheel":
        await app.store.states.delete_last_message(chat_id, bot)

        room = await app.store.quiz.get_active_room(chat_id, user_id)
        if room:
            res = await app.store.quiz.spin_process(user_id, chat_id, room.id)

            if "error" in res:
                sent_msg = await return_error_msg(chat_id, user_name, res, bot)

                await app.store.states.save_last_message(chat_id, sent_msg["result"]["message_id"])
                return

            score_info = f"\n💰 Ваш счет: <b>{res.get('player_score', 0)}</b>"
            msg = f"🎡 Сектор: <b>{res['value']}</b>\n{res['description']}{score_info}\n\nВопрос: {(await app.store.quiz.get_question_by_question_id(room.question_id)).text}\n\n{return_entire_mask(room.current_mask)}"
            current_kb = kb.game_controls(room.current_mask)

            sent_msg = await bot.send_message(chat_id, f"{emoji['load']}", parse_mode="HTML")
            await bot.send_chat_action(chat_id, "typing")

            loader_id = sent_msg["result"]["message_id"]
            await app.store.states.save_last_message(chat_id, loader_id)

            await asyncio.sleep(random.randint(1, 3))

            if res["can_guess"]:
                final_text = f"{msg}\n\n⌨️ <b>{user_name}</b>, пишите букву!"
            else:
                next_name = res.get('next_player_name', 'Следующий игрок')
                final_text = f"{msg}\n\n⏭ Ход переходит к <b>{next_name}</b>"

            res_edit = await bot.edit_message_text(
                chat_id=chat_id,
                message_id=loader_id,
                text=final_text,
                parse_mode="HTML",
                reply_markup=current_kb
            )

        return

    if data == "play_in_chat":
        result = await app.store.quiz.start_game(chat_id, user_id)
        status = result.get("status")
        count = result.get("count", 0)

        if status == "already_active":
            return await bot.send_message(chat_id, f"{emoji['warning']} <b>{user_name}</b>, в этом чате уже идёт игра, ждём завершения.", parse_mode="HTML")

        if status in ["created", "waiting", "already_joined"]:
            msg = {
                "created": f"{emoji['play']} <b>{user_name}</b> создал игру!",
                "waiting": f"{emoji['correct']} <b>{user_name}</b> вступил в игру!",
                "already_joined": f"🎯 <b>{user_name}</b>, вы уже в списке."
            }[status]
            await bot.send_message(chat_id, f"{msg}\nОжидаем участников: {count}/3", parse_mode="HTML",
                                   reply_markup=kb.lobby_keyboard(count))

        elif status == "started":
            game = result["game"]
            q = result["question"]

            first_player = await app.store.quiz.get_player_info_by_index(game_id=game.id, index=0)
            sent_msg = await bot.send_message(chat_id,
                                   f"🚀 Все в сборе!\n\n❓ Вопрос: {q.text}\n\n{return_entire_mask(game.current_mask)}\n\n"
                                   f"🌟 Первый ход у <b>{first_player['name']}</b>!",
                                   reply_markup=kb.game_controls(game.current_mask),
                                   parse_mode="HTML")
            await app.store.states.save_last_message(chat_id, sent_msg["result"]["message_id"])

    if data == "guess_entire_word":
        await app.store.states.delete_last_message(chat_id, bot)

        room = await app.store.quiz.get_active_room(chat_id, user_id)
        if room and room.status == 'active':
            res = await app.store.quiz.decision_to_guess_word(user_id, room.id)

            if "error" in res:
                sent_msg = await return_error_msg(chat_id, user_name, res, bot)
            else:
                sent_msg = await bot.send_message(
                    chat_id=chat_id,
                    text=f"🎯 <b>{user_name}</b>, вы выбрали риск! Введите слово целиком.\n\n"
                         f"⚠️ <i>Ошибка приведет к выбыванию из игры!</i>",
                    parse_mode="HTML"
                )

            await app.store.states.save_last_message(chat_id, sent_msg["result"]["message_id"])
            return