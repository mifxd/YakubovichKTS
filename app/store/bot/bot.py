import aiohttp

class TelegramClient:
    def __init__(self, token: str, webhook_url: str):
        self.token = token
        self.base_url = f"https://api.telegram.org/bot{token}"
        self.webhook_url = webhook_url
        self.session = None

    async def init_session(self):
        self.session = aiohttp.ClientSession()

    async def stop_session(self):
        if self.session:
            await self.session.close()

    async def request(self, method: str, data: dict = None):
        url = f"{self.base_url}/{method}"
        async with self.session.post(url, json=data) as resp:
            return await resp.json()

    async def setup_webhook(self):
        return await self.request("setWebhook", {"url": self.webhook_url})

    async def send_message(self, chat_id: int, text: str, parse_mode: str | None = None):
        payload = {
            "chat_id": chat_id,
            "text": text
        }
        if parse_mode:
            payload["parse_mode"] = parse_mode

        return await self.request("sendMessage", payload)

    async def send_app_button(self, chat_id: int, text: str, button_text: str, url: str, parse_mode: str = "HTML"):
        payload = {
            "chat_id": chat_id,
            "text": text,
            "reply_markup": {
                "inline_keyboard": [
                    [
                        {
                            "text": button_text,
                            "web_app": {"url": url}
                        }
                    ]
                ]
            }
        }

        if parse_mode:
            payload["parse_mode"] = parse_mode

        return await self.request("sendMessage", payload)