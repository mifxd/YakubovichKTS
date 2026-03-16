import json
import hmac
import hashlib
import urllib.parse
from aiohttp import web

def verify_telegram_data(token: str, init_data: str) -> dict | bool:
    try:
        vals = {k: v for k, v in urllib.parse.parse_qsl(init_data)}
        hash_value = vals.pop("hash", "")

        data_check_string = "\n".join([f"{k}={v}" for k, v in sorted(vals.items())])

        secret_key = hmac.new(b"WebAppData", token.encode(), hashlib.sha256).digest()
        calculated_hash = hmac.new(secret_key, data_check_string.encode(), hashlib.sha256).hexdigest()

        if calculated_hash == hash_value:
            return vals
        return False
    except Exception:
        return False


async def handle_miniapp_data(request):
    init_data_raw = request.query.get("initData")
    bot_token = request.app.config.bot_token
    validated_data = verify_telegram_data(bot_token, init_data_raw)

    if validated_data is False:
        return web.json_response({"error": "Invalid signature"}, status=403)

    quiz_accessor = request.app.store.quiz

    chat_raw = validated_data.get("chat")

    start_param = validated_data.get("start_param")

    if chat_raw:
        chat_data = json.loads(chat_raw)
        target_chat_id = chat_data.get("id")
    elif start_param:
        try:
            target_chat_id = int(start_param)
        except ValueError:
            target_chat_id = None
    else:
        target_chat_id = None

    if target_chat_id:
        stats = await quiz_accessor.get_chat_statistics(target_chat_id)
        return web.json_response(stats)

    return web.json_response({"type": "private"})