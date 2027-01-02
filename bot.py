import asyncio
import json
import os
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from aiogram import Bot, Dispatcher, F
from aiogram.enums import ChatMemberStatus
from aiogram.filters import CommandStart
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    Message,
    ReplyKeyboardMarkup,
    User,
    WebAppInfo,
)

from avatar_webapp import webapp_url

BOT_TOKEN = os.environ["BOT_TOKEN"]
ADMIN_ID = int(os.environ["ADMIN_ID"])
CHANNEL_ID = os.environ["CHANNEL_ID"]
CHANNEL_URL = os.environ["CHANNEL_URL"]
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

LOCK_TEXT = (
    "🔒 <b>Доступ закрыт</b>\n\n"
    "Чтобы пользоваться ботом, сначала подпишитесь на наш канал, "
    "а затем нажмите кнопку «Я подписался»."
)

OPEN_TEXT = "Доступ открыт. Нажмите кнопку внизу, чтобы открыть магазин."


async def is_subscribed(user_id: int) -> bool:
    try:
        member = await bot.get_chat_member(chat_id=CHANNEL_ID, user_id=user_id)
        return member.status in ALLOWED_STATUSES
    except Exception:
        return False


def subscribe_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="📢 Подписаться на канал", url=CHANNEL_URL)],
            [InlineKeyboardButton(text="✅ Я подписался", callback_data="check_sub")],
        ]
    )


def add_user_params(url: str, user: User) -> str:
    """Добавляет к ссылке данные пользователя, сохраняя остальные параметры."""
    extra = {
        "id": str(user.id),
        "uid": str(user.id),
        "name": user.full_name,
        "username": user.username or "",
    }
    parts = urlsplit(url)
    query = [
        (key, value)
        for key, value in parse_qsl(parts.query, keep_blank_values=True)
        if key not in extra
    ]
    query.extend(extra.items())
    return urlunsplit(parts._replace(query=urlencode(query)))


async def shop_keyboard(user: User) -> ReplyKeyboardMarkup:
    # Фото скачивается в отдельном потоке, чтобы не останавливать бота
    url = await asyncio.to_thread(
        webapp_url, add_user_params(WEBAPP_URL, user), user.id, BOT_TOKEN
    )
    # sendData работает только из кнопки обычной (нижней) клавиатуры
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="Открыть DEFOLT STORE", web_app=WebAppInfo(url=url))]
        ],
        resize_keyboard=True,
        is_persistent=True,
    )


@dp.message(CommandStart())
async def cmd_start(message: Message) -> None:
    if not await is_subscribed(message.from_user.id):
        await message.answer(
            LOCK_TEXT,
            parse_mode="HTML",
            reply_markup=subscribe_keyboard(),
        )
        return

    await message.answer(
        OPEN_TEXT,
        reply_markup=await shop_keyboard(message.from_user),
    )


@dp.callback_query(F.data == "check_sub")
async def on_check_sub(callback: CallbackQuery) -> None:
    if not await is_subscribed(callback.from_user.id):
        await callback.answer(
            "Подписка пока не найдена. Подпишитесь на канал и нажмите «Я подписался» ещё раз.",
            show_alert=True,
        )
        return

    await callback.answer("Доступ открыт")
    # Нижнюю клавиатуру нельзя добавить редактированием, нужно новое сообщение
    await callback.message.edit_text("Подписка подтверждена ✅")
    await callback.message.answer(
        OPEN_TEXT,
        reply_markup=await shop_keyboard(callback.from_user),
    )


@dp.message(F.web_app_data)
async def on_webapp_data(message: Message) -> None:
    if not await is_subscribed(message.from_user.id):
        await message.answer(
            LOCK_TEXT,
            parse_mode="HTML",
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
        "Заявка принята и передана оператору. Ответим до 22:00 МСК.",
        reply_markup=await shop_keyboard(user),
    )


async def main() -> None:
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
