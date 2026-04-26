# Architecture

## Message flow

1. A user sends a message (text, photo, document, voice, ...) to the bot.
2. `user_message_handler` forwards the message to every admin listed for
   the bot.
3. For each successful forward, a row is inserted into `dialogues`:

   ```
   (user_id, chat_id, bot_token_hash,
    forwarded_message_id, original_message_id)
   ```

4. An admin replies to the forwarded message using Telegram's native
   *Reply*.
5. `admin_reply_handler` looks up the dialogue by
   `(bot_token_hash, forwarded_message_id)` and retrieves
   `(user_id, original_message_id)`.
6. The response is delivered to the user, quoting their original message.
7. Every row sharing the same `original_message_id` is removed, so all
   admins' copies of that dialogue are closed at once.

The bot token is hashed with SHA-256 before being stored as
`bot_token_hash`; the raw token never reaches the database.

## Why SQLite

The mapping between a forwarded admin message and the original user
message must survive restarts — an admin may reply hours after the
message arrived. An in-memory dictionary would lose that state on any
redeploy or crash.

SQLite gives persistence, a single file per instance, zero external
services, and enough concurrency for a feedback bot. The
`UNIQUE(bot_token_hash, forwarded_message_id)` constraint keeps the
mapping consistent across retries and multiple admins.

## Multi-bot configuration

`config.yaml` has a top-level `bots:` list. `main.py` iterates over it,
wraps each logger with a `LoggerAdapter` tagged by bot name, and schedules
`start_bot(bot_conf, adapter)` with `asyncio.create_task`. All bots run
in one event loop under `asyncio.gather`.

Each bot has:

- its own `Bot` instance and token;
- its own `Dispatcher` with `ThrottlingMiddleware` and a router produced
  by `get_handlers_router(admins)`;
- its own admins list and phrase dictionary, injected into the
  dispatcher's workflow data and consumed by the handlers.

The router factory closes over the admin list, so the admin-vs-user
filter is decided per bot. There is no cross-bot shared state other than
the SQLite file, where rows are scoped by `bot_token_hash`.
