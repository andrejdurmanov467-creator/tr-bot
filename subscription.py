# subscription.py
import logging
from telegram import Update, InlineKeyboardMarkup, InlineKeyboardButton
from telegram.ext import ContextTypes
from config import CHANNEL_USERNAME, CHANNEL_ID

logger = logging.getLogger(__name__)


async def check_subscription(user_id: int, context: ContextTypes.DEFAULT_TYPE) -> bool:
    """Проверяет, подписан ли пользователь на канал"""
    try:
        member = await context.bot.get_chat_member(chat_id=CHANNEL_ID, user_id=user_id)
        status = member.status

        # Статусы, которые считаются подпиской
        if status in ['member', 'administrator', 'creator']:
            return True
        return False

    except Exception as e:
        logger.error(f"Ошибка проверки подписки для {user_id}: {e}")
        return False


async def require_subscription(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Показывает сообщение с требованием подписки"""
    user_id = update.effective_user.id

    # Проверяем подписку
    if await check_subscription(user_id, context):
        return True

    # Если не подписан - показываем сообщение
    keyboard = [
        [InlineKeyboardButton("📢 Подписаться на канал", url=f"https://t.me/{CHANNEL_USERNAME[1:]}")],
        [InlineKeyboardButton("✅ Я подписался", callback_data="check_subscription")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    text = (
        "⚠️ Для использования бота необходимо подписаться на наш канал!\n\n"
        "После подписки нажмите кнопку '✅ Я подписался'"
    )

    if update.message:
        await update.message.reply_text(text, reply_markup=reply_markup)
    elif update.callback_query:
        await update.callback_query.message.reply_text(text, reply_markup=reply_markup)

    return False


def check_subscription_decorator(handler):
    """Декоратор для проверки подписки перед выполнением handler"""

    async def wrapper(update: Update, context: ContextTypes.DEFAULT_TYPE, *args, **kwargs):
        user_id = update.effective_user.id

        # Проверяем подписку
        if not await check_subscription(user_id, context):
            await require_subscription(update, context)
            return

        # Если подписан - выполняем оригинальный handler
        return await handler(update, context, *args, **kwargs)

    return wrapper


async def subscription_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик кнопки 'Я подписался'"""
    query = update.callback_query
    await query.answer()

    user_id = query.from_user.id

    if await check_subscription(user_id, context):
        # Удаляем сообщение с требованием подписки
        await query.message.delete()

        # Вместо импорта main_menu, просто вызываем start функцию
        try:
            # Импортируем handlers здесь, чтобы избежать циклических импортов
            import handlers
            await handlers.start(update, context)
        except Exception as e:
            logger.error(f"Ошибка при вызове start: {e}")
            # Если не получилось, просто показываем главное меню
            from ui import get_main_menu_keyboard
            user = update.effective_user
            text = f"👋 Привет, {user.mention_html()}!\n\nДобро пожаловать в наш игровой бот! Выбери действие:"
            reply_markup = get_main_menu_keyboard()
            await query.message.reply_html(text, reply_markup=reply_markup)
    else:
        await query.message.edit_text(
            "❌ Вы еще не подписались на канал!\n\n"
            "Пожалуйста, подпишитесь и нажмите кнопку снова.",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("📢 Подписаться на канал", url=f"https://t.me/{CHANNEL_USERNAME[1:]}")],
                [InlineKeyboardButton("✅ Я подписался", callback_data="check_subscription")]
            ])
        )