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

    async def edit_message_text(
            self,
            chat_id: int,
            message_id: int,
            text: str,
            parse_mode: str | None = None,
            reply_markup: dict | None = None
    ):
        payload = {
            "chat_id": chat_id,
            "message_id": message_id,
            "text": text
        }
        if parse_mode: payload["parse_mode"] = parse_mode
        if reply_markup: payload["reply_markup"] = reply_markup

        return await self.request("editMessageText", payload)

    async def send_document(
            self,
            chat_id: int,
            document: str | bytes | object,
            caption: str | None = None,
            parse_mode: str | None = None,
            reply_markup: dict | None = None
    ):
        import json
        from aiohttp import FormData

        data = FormData()
        data.add_field("chat_id", str(chat_id))
        data.add_field("document", document)

        if caption:
            data.add_field("caption", caption)
        if parse_mode:
            data.add_field("parse_mode", parse_mode)
        if reply_markup:
            data.add_field("reply_markup", json.dumps(reply_markup))

        if not self.session:
            await self.init_session()

        url = f"{self.base_url}/sendDocument"
        async with self.session.post(url, data=data) as resp:
            return await resp.json()

    async def send_chat_action(self, chat_id: int, action: str):
        payload = {
            "chat_id": chat_id,
            "action": action
        }
        return await self.request("sendChatAction", payload)

    async def delete_message(self, chat_id: int, message_id: int):
        payload = {"chat_id": chat_id, "message_id": message_id}
        return await self.request("deleteMessage", payload)
