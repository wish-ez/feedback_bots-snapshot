from logging import LoggerAdapter
from aiogram import Router, Bot, F
from aiogram.types import Message, ReplyParameters
from aiogram.filters import CommandStart

import database

USER_CONTENT_FILTER = (
    F.text | F.photo | F.video | F.document | F.audio
    | F.voice | F.sticker | F.animation | F.video_note
)


def get_handlers_router(admins: list[int]) -> Router:
    """Build a router with all handlers bound to the given admins list."""
    router = Router()

    @router.message(CommandStart())
    async def command_start_handler(
            message: Message,
            admins: list[int],
            start_message_user: str,
            start_message_admin: str
    ) -> None:
        if message.from_user.id in admins:
            await message.answer(start_message_admin)
        else:
            await message.answer(start_message_user)

    @router.message(USER_CONTENT_FILTER, F.from_user.id.in_(admins))
    async def admin_reply_handler(message: Message, bot: Bot, phrases: dict, logger: LoggerAdapter) -> None:
        if not message.reply_to_message:
            await message.reply(phrases["admin_reply_instruction"])
            return

        logger.info(f"Admin {message.from_user.id} is replying with content type: {message.content_type}")

        dialogue = database.find_dialogue(
            bot_token=bot.token,
            forwarded_message_id=message.reply_to_message.message_id
        )

        if not dialogue:
            await message.reply(phrases["admin_dialogue_not_found"])
            return

        user_id, original_message_id = dialogue
        reply_to_user = ReplyParameters(message_id=original_message_id)

        try:
            prefix = phrases["user_reply_prefix"]
            if message.text:
                await bot.send_message(
                    chat_id=user_id,
                    text=prefix + message.text,
                    reply_parameters=reply_to_user,
                )
            else:
                final_caption = prefix + (message.caption or "")
                await bot.copy_message(
                    chat_id=user_id,
                    from_chat_id=message.chat.id,
                    message_id=message.message_id,
                    caption=final_caption,
                    reply_parameters=reply_to_user,
                )

            await message.reply(phrases["admin_reply_sent_successfully"])

            database.close_dialogue_by_original_message(
                bot_token=bot.token,
                original_message_id=original_message_id
            )

        except Exception:
            logger.exception(f"Failed to send reply to user {user_id}")
            await message.reply(phrases["admin_reply_sending_failed"])

    @router.message(USER_CONTENT_FILTER, ~F.from_user.id.in_(admins))
    async def user_message_handler(message: Message, bot: Bot, admins: list[int], phrases: dict,
                                   logger: LoggerAdapter) -> None:
        logger.info(f"Received message from user {message.from_user.id}. Forwarding to admins.")

        successful_forwards = 0
        for admin_id in admins:
            try:
                forwarded_message = await bot.forward_message(
                    chat_id=admin_id,
                    from_chat_id=message.chat.id,
                    message_id=message.message_id
                )

                database.add_dialogue(
                    user_id=message.from_user.id,
                    chat_id=message.chat.id,
                    bot_token=bot.token,
                    forwarded_message_id=forwarded_message.message_id,
                    original_message_id=message.message_id
                )
                successful_forwards += 1

            except Exception:
                logger.exception(f"Failed to forward message to admin {admin_id}")

        if successful_forwards > 0:
            await message.answer(phrases["user_message_sent"])
        else:
            logger.error(f"Message from user {message.from_user.id} could not be forwarded to any admin.")
            await message.answer(phrases["user_message_failed"])

    return router
