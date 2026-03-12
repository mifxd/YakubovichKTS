import json
import redis.asyncio as redis


class StateAccessor:
    def __init__(self, app):
        self.app = app
        self.redis: redis.Redis | None = None

    async def connect(self):
        self.redis = redis.Redis(
            host='localhost',
            port=6379,
            db=0,
            decode_responses=True
        )
        print("🚀 Redis connected")

    async def disconnect(self):
        if self.redis:
            await self.redis.close()
            print("💤 Redis disconnected")

    async def set_state(self, user_id: int, state: str, data: dict = None):
        key = f"fsm:{user_id}"
        mapping = {"state": state}
        if data:
            mapping["data"] = json.dumps(data)

        await self.redis.hset(key, mapping=mapping)
        await self.redis.expire(key, 3600)

    async def get_state(self, user_id: int):
        key = f"fsm:{user_id}"
        raw = await self.redis.hgetall(key)
        if not raw:
            return None, {}

        state = raw.get("state")
        data = json.loads(raw.get("data", "{}"))
        return state, data

    async def clear_state(self, user_id: int):
        await self.redis.delete(f"fsm:{user_id}")