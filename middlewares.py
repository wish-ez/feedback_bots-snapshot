from typing import Callable, Dict, Any, Awaitable
from aiogram import BaseMiddleware
from aiogram.types import Update, User
from cachetools import TTLCache


class ThrottlingMiddleware(BaseMiddleware):
    """A middleware to protect against message flooding."""

    def __init__(self, rate_limit: int = 3, ttl: int = 5, maxsize: int = 10_000):
        self.rate_limit = rate_limit
        self.cache: TTLCache[int, int] = TTLCache(maxsize=maxsize, ttl=ttl)

    async def __call__(
            self,
            handler: Callable[[Update, Dict[str, Any]], Awaitable[Any]],
            event: Update,
            data: Dict[str, Any]
    ) -> Any:
        user: User | None = data.get("event_from_user")

        # Skip non-user updates (channel posts etc.)
        if user is None:
            return await handler(event, data)

        user_id = user.id

        if user_id in self.cache:
            self.cache[user_id] += 1
            if self.cache[user_id] > self.rate_limit:
                return
        else:
            self.cache[user_id] = 1

        return await handler(event, data)
