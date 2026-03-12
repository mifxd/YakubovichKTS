import aiohttp

class TelegramClient:
    def __init__(self, token: str):
        self.token = token
        self.base_url = f"https://api.telegram.org/bot{token}"
        self.session = None

    async def init_session(self):
        self.session = aiohttp.ClientSession()

    async def stop_session(self):
        if self.session:
            await self.session.close()

    async def request(self, method: str, data: dict = None):
        if not self.session:
            await self.init_session()
        url = f"{self.base_url}/{method}"
        async with self.session.post(url, json=data) as resp:
            return await resp.json()

    async def delete_webhook(self):
        return await self.request("deleteWebhook", {"drop_pending_updates": True})

    async def get_updates(self, offset: int = None, timeout: int = 30):
        payload = {"timeout": timeout}
        if offset:
            payload["offset"] = offset
        return await self.request("getUpdates", payload)

    async def send_message(self, chat_id: int, text: str, parse_mode: str | None = None, reply_markup: dict | None = None):
        payload = {"chat_id": chat_id, "text": text}
        if parse_mode: payload["parse_mode"] = parse_mode
        if reply_markup: payload["reply_markup"] = reply_markup
        return await self.request("sendMessage", payload)

    async def delete_message(self, chat_id: int, message_id: int):
        payload = {"chat_id": chat_id, "message_id": message_id}
        return await self.request("deleteMessage", payload)
