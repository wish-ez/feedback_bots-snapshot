import asyncio
import logging
import yaml
from aiogram import Bot, Dispatcher
from logging import LoggerAdapter

from handlers import get_handlers_router
from middlewares import ThrottlingMiddleware
import database


class CustomFormatter(logging.Formatter):
    default_format = "%(asctime)s - %(levelname)s - %(name)s - %(message)s"
    bot_specific_format = "%(asctime)s - %(levelname)s - %(name)s - Bot: %(bot_name)s - %(message)s"

    def __init__(self):
        super().__init__(fmt=self.default_format, datefmt=None, style='%')

    def format(self, record):
        if hasattr(record, 'bot_name'):
            self._style._fmt = self.bot_specific_format
        else:
            self._style._fmt = self.default_format
        return super().format(record)


async def start_bot(bot_config: dict, logger: LoggerAdapter):
    """Start a single bot from its config block."""
    bot_name = bot_config['name']
    token = bot_config['token']
    admins = bot_config['admins']

    start_msg_user = bot_config['start_message_user']
    start_msg_admin = bot_config['start_message_admin']
    phrases = bot_config['phrases']

    logger.info(f"Starting bot: {bot_name}")

    bot = Bot(token=token)
    dp = Dispatcher()

    dp.update.middleware(ThrottlingMiddleware())

    bot_router = get_handlers_router(admins)
    dp.include_router(bot_router)

    dp["admins"] = admins
    dp["start_message_user"] = start_msg_user
    dp["start_message_admin"] = start_msg_admin
    dp["phrases"] = phrases
    dp["logger"] = logger

    try:
        await dp.start_polling(bot)
    except Exception:
        logger.exception(f"Bot {bot_name} crashed")
    finally:
        await bot.session.close()


async def main():
    with open('config.yaml', 'r', encoding='utf-8') as f:
        config = yaml.safe_load(f)
    log_level = config.get('logging', {}).get('level', 'INFO')
    log_file = config.get('logging', {}).get('file', 'bots.log')
    stream_handler = logging.StreamHandler()
    file_handler = logging.FileHandler(log_file, encoding='utf-8')
    stream_handler.setFormatter(CustomFormatter())
    file_handler.setFormatter(CustomFormatter())
    logging.basicConfig(
        level=log_level,
        handlers=[stream_handler, file_handler]
    )
    logging.info("System logger initialized.")
    database.setup_database()
    logging.info("Database initialized.")
    tasks = []
    for bot_conf in config.get('bots', []):
        base_logger = logging.getLogger(__name__)
        adapter = LoggerAdapter(base_logger, {'bot_name': bot_conf.get('name', 'Unknown')})
        task = asyncio.create_task(start_bot(bot_conf, adapter))
        tasks.append(task)
    if tasks:
        logging.info(f"Found and starting {len(tasks)} bot(s).")
        await asyncio.gather(*tasks)
    else:
        logging.warning("No bots configured in config.yaml. Exiting.")


if __name__ == '__main__':
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Bots stopped by user.")