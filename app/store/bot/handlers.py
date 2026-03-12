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
    if not message: return

    user_id = message["from"]["id"]
    chat_id = int(message["chat"]["id"])

    if "text" in message:
        text = message["text"].strip()
        if chat_id > 0:
            state, temp_data = await app.store.states.get_state(user_id)

            if state:
                return await handle_fsm_logic(message, bot, app, state, temp_data)

            if text.startswith("/start") or text in ["Выйти из панели"]:
                return await handle_start_command(message, bot, app_url, app)

            if text in ["⭐️ Админ-панель", "Назад в панель"]:
                return await handle_admin_panel(message, bot, app)

            if text in ["👤 Администраторы", "Вернуться к списку"]:
                return await handle_admin_list(message, bot, app)

            if text in ["💭 Управлять вопросами", "Вернуться к словам"]:
                return await handle_questions_list(message, bot, app)

            if text in ["➕ Добавить вопрос"]:
                await app.store.states.set_state(user_id, "WAITING_QUESTION_TEXT")
                return await bot.send_message(chat_id, "📝 Введите текст вопроса:", reply_markup=kb.question_cancel())

            if text.split()[0] == "🛡" and text.split()[1].isdigit():
                return await handle_admin_manage(message, bot, app, text.split()[1])

            if text.split()[0] == "🗑" and text.split()[1] == "Удалить" and text.split()[2].isdigit():
                return await delete_admin_from_list(message, bot, app, int(text.split()[2]))

            find_word_id = text.split(";")
            if "📚 ID:" in find_word_id[0]:
                return await handle_question_manage(message, bot, app, find_word_id[0].split(":")[1].strip())

            if text.startswith("❓ Удалить"):
                parts = text.split()

                if len(parts) >= 3:
                    question_id_raw = parts[-1]

                    if question_id_raw.isdigit():
                        return await delete_question_from_list(message, bot, app, int(question_id_raw))

                print(f"⚠️ Странный формат команды удаления: {text}")

        if len(text.upper()) == 1 and not text.startswith("/"):
            room = await app.store.quiz.get_active_room(chat_id, user_id)
            if room and room.status == "active" and room.step_status == "guessing":
                res = await app.store.quiz.guess_the_letter(user_id, room.id, text.upper())

                if "error" in res:
                    return await bot.send_message(chat_id, f"⚠️ Сейчас не ваш ход!")

                if res["success"]:
                    msg = f"✅ Есть такая буква!\n📦 Слово: <b>{res['new_mask']}</b>"
                    if res.get("winner"):
                        msg += f"\n\n🏆 <b>ПОБЕДА!</b> <a href='tg://user?id={user_id}'>{name}</a> угадал слово!"
                        return await bot.send_message(chat_id, msg, parse_mode="HTML")

                    msg += f"\n\n🌟 Ход остается у <b>{res['next_player_name']}</b>!"
                    await bot.send_message(chat_id, msg,
                                           reply_markup=kb.game_controls(res["new_mask"]),
                                           parse_mode="HTML")
                else:
                    msg = f"❌ Буквы нет. Ход переходит к <b>{res['next_player_name']}</b>"
                    await bot.send_message(chat_id, msg,
                                           reply_markup=kb.game_controls(res["new_mask"]),
                                           parse_mode="HTML")
            return

    if "users_shared" in message:
        return await handle_contact_shared(message, bot, app)

    if "chat_shared" in message:
        return await handle_chat_shared(message, bot, app_url)

async def handle_start_command(message, bot, app_url, app):
    chat_id = message["chat"]["id"]
    admin = await app.store.quiz.is_admin(chat_id)
    return await bot.send_message(
        chat_id=chat_id,
        text=msgs.start_msg,
        reply_markup=kb.start_keyboard(app_url, admin),
        parse_mode="HTML"
    )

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
        reply_markup=kb.group_mini_app_inline_button(app_url),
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
                await bot.send_message(chat_id,
                                       f"🚀 Хозяин запустил игру!\n❓ Вопрос: {question.text}\n📦 Слово: {game.current_mask}",
                                       reply_markup=kb.game_controls())

        else:
            await bot.send_message(chat_id, f"<b>{user_name}</b>, этой кнопкой может пользоваться только инициатор игры.\nУчастников: {count}/3",
                                   reply_markup=kb.lobby_keyboard(current_count=count), parse_mode="HTML")

    if data == "spin_wheel":
        room = await app.store.quiz.get_active_room(chat_id, user_id)
        if room:
            result = await app.store.quiz.spin_process(user_id, chat_id, room.id)

            msg = f"🎡 Сектор: <b>{result['value']}</b>\n{result['description']}"
            current_kb = kb.game_controls(room.current_mask)

            if result["can_guess"]:
                await bot.send_message(chat_id, f"{msg}\n\n⌨️ <b>{user_name}</b>, пишите букву!",
                                       parse_mode="HTML", reply_markup=current_kb)
            else:
                next_name = result.get('next_player_name', 'Следующий игрок')
                await bot.send_message(chat_id, f"{msg}\n\n⏭ Ход переходит к <b>{next_name}</b>",
                                       parse_mode="HTML", reply_markup=current_kb)
        return

    if data == "play_in_chat":
        result = await app.store.quiz.start_game(chat_id, user_id)
        status = result.get("status")
        count = result.get("count", 0)

        if status in ["created", "waiting", "already_joined"]:
            msg = {
                "created": f"🎮 <b>{user_name}</b> создал игру!",
                "waiting": f"✅ <b>{user_name}</b> вступил в игру!",
                "already_joined": f"🎯 <b>{user_name}</b>, вы уже в списке."
            }[status]
            await bot.send_message(chat_id, f"{msg}\nОжидаем участников: {count}/3", parse_mode="HTML",
                                   reply_markup=kb.lobby_keyboard(count))

        elif status == "started":
            q = result["question"]
            await bot.send_message(chat_id,
                                   f"🚀 Все в сборе!\n❓ Вопрос: {q.text}\n📦 Слово: {result['game'].current_mask}",
                                   reply_markup=kb.game_controls())