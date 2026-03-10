from typing import Any

class BaseAccessor:
    def __init__(self, app):
        self.app = app

    async def connect(self, *args: Any, **kwargs: Any) -> None:
        pass

    async def disconnect(self, *args: Any, **kwargs: Any) -> None:
        pass