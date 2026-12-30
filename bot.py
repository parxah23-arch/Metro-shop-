import asyncio
import json
import os
from aiogram import Bot, Dispatcher, F
from aiogram.enums import ChatMemberStatus
from aiogram.filters import CommandStart
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
    WebAppInfo,
)

BOT_TOKEN = os.environ["BOT_TOKEN"]
ADMIN_ID = int(os.environ["ADMIN_ID"])
CHANNEL_USERNAME = os.environ.get("CHANNEL_USERNAME", "@defolt_metro_channel")
CHANNEL_URL = os.environ.get("CHANNEL_URL", "https://t.me")
WEBAPP_URL = os.environ.get(
    "WEBAPP_URL",
    "https://github.io",
)

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

ALLOWED_STATUSES = {
    ChatMemberStatus.CREATOR,
    ChatMemberStatus.ADMINISTRATOR,
    ChatMemberStatus.MEMBER,
}


async def is_subscribed(user_id: int) -> bool:
    try:
        member = await bot.get_chat_member(chat_id=CHANNEL_USERNAME, user_id=user_id)
        return member.status in ALLOWED_STATUSES
    except Exception:
        return False


def subscribe_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Подписаться на канал", url=CHANNEL_URL)],
            [InlineKeyboardButton(text="Проверить подписку", callback_data="check_sub")],
        ]
    )


def shop_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="Открыть DEFOLT STORE",
                    web_app=WebAppInfo(url=WEBAPP_URL),
                )
            ],
            [InlineKeyboardButton(text="Наш канал", url=CHANNEL_URL)],
        ]
    )


@dp.message(CommandStart())
async def cmd_start(message: Message) -> None:
    if not await is_subscribed(message.from_user.id):
        await message.answer(
            "Добро пожаловать в DEFOLT STORE.\n\n"
            "Чтобы открыть магазин, сопроводы и продажу вещей, "
            "сначала подпишись на наш канал и нажми «Проверить подписку».",
            reply_markup=subscribe_keyboard(),
        )
        return

    await message.answer(
        "Подписка подтверждена. Открывай витрину DEFOLT STORE кнопкой ниже.",
        reply_markup=shop_keyboard(),
    )


@dp.callback_query(F.data == "check_sub")
async def on_check_sub(callback: CallbackQuery) -> None:
    if not await is_subscribed(callback.from_user.id):
        await callback.answer(
            "Подписка пока не найдена. Подпишись на канал и попробуй снова.",
            show_alert=True,
        )
        return

    await callback.answer("Подписка подтверждена")
    await callback.message.edit_text(
        "Подписка подтверждена. Открывай витрину DEFOLT STORE кнопкой ниже.",
        reply_markup=shop_keyboard(),
    )


@dp.message(F.web_app_data)
async def on_webapp_data(message: Message) -> None:
    if not await is_subscribed(message.from_user.id):
        await message.answer(
            "Для отправки заявки нужна активная подписка на канал.",
            reply_markup=subscribe_keyboard(),
        )
        return

    try:
        data = json.loads(message.web_app_data.data)
    except json.JSONDecodeError:
        data = {"raw": message.web_app_data.data}

    user = message.from_user
    tag = f"@{user.username}" if user.username else f"ID {user.id}"
    pretty = json.dumps(data, ensure_ascii=False, indent=2)

    await bot.send_message(
        ADMIN_ID,
        f"Новая заявка из DEFOLT STORE\nОт: {tag} (ID: {user.id})\n\n{pretty}",
    )
    await message.answer(
        "Заявка принята и передана оператору. Ответим в рабочее время (до 22:00 МСК).",
        reply_markup=shop_keyboard(),
    )


async def main() -> None:
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
