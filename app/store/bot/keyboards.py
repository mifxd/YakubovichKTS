
def build_reply_keyboard(buttons: list, resize: bool = True):
    return {
        "keyboard": buttons,
        "resize_keyboard": resize,
        "one_time_keyboard": False
    }

def start_keyboard(app_url):
    buttons = [
        [
            {"text": "Играть в MiniApp 🎡", "web_app": {"url": app_url}, "style": "primary"}
        ],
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
        [
            {"text": "Играть в чате 💬"}
        ],
        [
            {"text": "Рейтинг 🏆"}
        ]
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

def group_start_game_with_two_players():
    return {
        "inline_keyboard": [
            [
                {"text": "Начать!", "callback_data": "start_game_"}
            ]
        ]
    }