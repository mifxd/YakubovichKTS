from app.store.bot.better_emoji import emoji_ids

def build_reply_keyboard(buttons: list, resize: bool = True):
    return {
        "keyboard": buttons,
        "resize_keyboard": resize,
        "one_time_keyboard": False
    }

def start_keyboard(app_url, admin):
    buttons = [
        [{"text": "Играть в MiniApp 🎡", "web_app": {"url": app_url}, "style": "primary"}],
        [
            {
            "text": "Добавить Якубовича в чат 🎩",
                "request_chat": {
                    "request_id": 1,
                    "chat_is_channel": False,
                    "bot_is_member": True
                }
             }
        ],
        [{"text": "Рейтинг 🏆"}]
    ]
    if admin:
        buttons.insert(1, [{"text": "⭐️ Админ-панель", "style": "success"}])

    keyboard = build_reply_keyboard(buttons, resize=True)
    return keyboard

def admin_keyboard():
    buttons = [
        [{"text": "👤 Администраторы", "style": "primary"}],
        [{"text": "💭 Управлять вопросами", "style": "success"}],
        [{"text": "Выйти из панели"}]
    ]
    keyboard = build_reply_keyboard(buttons, resize=True)
    return keyboard

def admins_list_keyboard(admins):
    buttons = []
    for admin in admins:
        buttons.append([{"text": f"🛡 {admin.id}"}])

    buttons.append([{"text": "➕ Добавить админа", "style": "success",
                     "request_users": {
                        "request_id": 1,
                        "user_is_bot": False,
                        "max_quantity": 1
                     }}])
    buttons.append([{"text": "Назад в панель", "style": "primary"}])
    keyboard = build_reply_keyboard(buttons, resize=True)
    return keyboard

def actions_with_admin_keyboard(admin_id):
    buttons = [
        [{"text": f"🗑 Удалить {admin_id}", "style": "danger"}],
        [{"text": "Вернуться к списку", "style": "primary"}]
    ]
    keyboard = build_reply_keyboard(buttons, resize=True)
    return keyboard

def question_list_keyboard(questions):
    buttons = []
    for question in questions:
        buttons.append([{"text": f"📚 ID: {question.id}; {question.answer.upper()}"}])

    buttons.append([{"text": "➕ Добавить вопрос", "style": "success"}])
    buttons.append([{"text": "Назад в панель", "style": "primary"}])
    keyboard = build_reply_keyboard(buttons, resize=True)
    return keyboard

def question_cancel():
    buttons = [
        [{"text": "⏸️ Отмена", "style": "danger"}]
    ]
    keyboard = build_reply_keyboard(buttons, resize=True)
    return keyboard

def actions_with_question_keyboard(question_id):
    buttons = [
        [{"text": f"❓ Удалить {question_id}", "style": "danger"}],
        [{"text": "Вернуться к словам", "style": "primary"}]
    ]
    keyboard = build_reply_keyboard(buttons, resize=True)
    return keyboard

def group_mini_app_inline_button(app_url):
    return {
        "inline_keyboard": [
            [
                {
                    "text": "Играть 🎡",
                    "url": "https://t.me/PoleChudesKTS_Bot/YakubovichApp",
                    "style": "primary"
                }
            ],
            [
                {
                    "text": "Играть в чате",
                    "callback_data": "play_in_chat"
                }
            ]
        ]
    }

def join_game():
    buttons = [
        [{"text": "Присоединиться!", "callback_data": "play_in_chat"}]
    ]
    return {"inline_keyboard": buttons}

def lobby_keyboard(current_count: int):
    buttons = [
        [{"text": "Присоединиться! 🙋‍♂️", "callback_data": "play_in_chat"}],
        [{"text": "Покинуть лобби 🏃‍♂️", "callback_data": "leave_lobby"}]
    ]
    if current_count >= 2:
        buttons.insert(0, [{"text": "Запустить сейчас (от 2-х чел) 🚀", "callback_data": "force_start"}])
    return {"inline_keyboard": buttons}

def game_controls(current_mask):
    keyboard = [
        [
            {"text": "Завершить", "callback_data": "stop_game",
             "icon_custom_emoji_id": str(emoji_ids['stop'])}
        ],
        [
            {"text": "Я знаю слово!", "callback_data": "guess_word",
             "icon_custom_emoji_id": str(emoji_ids['question'])}
        ],
        [
            {"text": "Крутить барабан", "callback_data": "spin_wheel",
             "icon_custom_emoji_id": str(emoji_ids['spin'])}
        ]
    ]

    return {
        "inline_keyboard": keyboard
    }