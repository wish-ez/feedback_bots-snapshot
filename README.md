# feedback_bots

Multi-bot feedback relay for Telegram. Users message a bot; the message is
forwarded to the configured admins; admins reply with Telegram's native
*Reply* on the forwarded message, and the reply is delivered back to the
original user. One process can run several bots in parallel from a single
YAML file — each with its own token, admins, and localized message set.

Typical use case: giving a Telegram channel a private feedback inbox for
its readers without exposing the owners' personal accounts and without
routing the conversation through a third-party support or helpdesk
service. The bot, its logs, and the SQLite dialogue database all run on
your own infrastructure — correspondence is not cached on some external
vendor's side.

## Features

- Several bots in one event loop, configured from a single `config.yaml`.
- User-to-admin relay: a user message is forwarded to every admin listed
  for the bot.
- Admin reply routing: replying to the forwarded message sends the answer
  back to the original user, quoting the original message.
- Per-dialogue mapping persisted in SQLite, so replies survive restarts.
- Per-user throttling middleware backed by a TTL cache.
- Per-bot localized phrases (admin instructions, user confirmations, error
  strings). The included example ships copy for English, Russian, French,
  German, and Chinese.

## Screenshots

| User side | Admin side |
| --- | --- |
| ![user view](docs/screenshots/user-view.png) | ![admin view](docs/screenshots/admin-view.png) |

The user writes to the bot and gets a confirmation; the admin sees the
forwarded message, replies to it, and the response is delivered back to
the original user, quoting their message.

## Stack

- Python 3.10+
- [aiogram 3.x](https://docs.aiogram.dev/)
- PyYAML
- SQLite (standard library)
- cachetools

## Layout

```
main.py              entry point; loads config, sets up logging, launches bots
handlers.py          router factory and message handlers
database.py          SQLite dialogue mapping
middlewares.py       throttling middleware
config.example.yaml  config template with placeholders
requirements.txt
docs/ARCHITECTURE.md
```

## Running

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp config.example.yaml config.yaml
# edit config.yaml: set bot tokens and admin IDs
python main.py
```

`config.yaml` is not tracked. Each entry under `bots:` becomes an
independent polling bot running in the same event loop; remove the ones
you don't need before the first run.

See [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) for the message flow
and design notes.

## Status

Historical personal project. Sensitive runtime configuration (bot tokens,
admin IDs) has been replaced with example files and placeholders. Original
project period: 2025. Repository status: sanitized source snapshot.
