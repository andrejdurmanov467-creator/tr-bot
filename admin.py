# admin.py
import logging
from telegram import Update
from telegram.ext import ContextTypes
from config import ADMIN_CHAT_ID
import database

logger = logging.getLogger(__name__)


async def admin_panel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user_id = update.effective_user.id
    if user_id != ADMIN_CHAT_ID:
        await update.message.reply_text("❌ У вас нет прав администратора.")
        return

    text = (
        "👨‍💼 Панель администратора\n\n"
        "Доступные команды:\n"
        "/check_balance <user_id> - Проверить баланс\n"
        "/add_balance <user_id> <amount> - Добавить баланс\n"
        "/sub_balance <user_id> <amount> - Убрать баланс\n"
        "/set_balance <user_id> <amount> - Установить баланс\n"
        "/create_promo <код> <сумма> <использований> - Создать промокод\n"
        "/list_promos - Список промокодов\n"
        "/debug_ref <user_id> - Отладка реферальной системы\n"
        "/broadcast - Сделать рассылку\n"
        "/server_stats - Статистика сервера"
    )
    await update.message.reply_text(text)


async def check_user_balance(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user_id = update.effective_user.id
    if user_id != ADMIN_CHAT_ID:
        await update.message.reply_text("❌ У вас нет прав администратора.")
        return

    if not context.args:
        await update.message.reply_text("Используйте: /check_balance <user_id>")
        return

    try:
        target_user_id = int(context.args[0])
        balance = await database.get_user_balance(target_user_id)
        await update.message.reply_text(f"💰 Баланс пользователя {target_user_id}: {balance} ⭐")
    except (ValueError, TypeError):
        await update.message.reply_text("❌ Неверный ID пользователя.")
    except Exception as e:
        logger.error(f"Ошибка при проверке баланса: {e}")
        await update.message.reply_text("❌ Ошибка при проверке баланса.")


async def add_balance(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user_id = update.effective_user.id
    if user_id != ADMIN_CHAT_ID:
        await update.message.reply_text("❌ У вас нет прав администратора.")
        return

    if len(context.args) != 2:
        await update.message.reply_text("Используйте: /add_balance <user_id> <amount>")
        return

    try:
        target_user_id = int(context.args[0])
        amount = float(context.args[1])

        if amount <= 0:
            await update.message.reply_text("❌ Сумма должна быть положительной.")
            return

        current_balance = await database.get_user_balance(target_user_id)
        new_balance = await database.update_user_balance(target_user_id, amount)

        await update.message.reply_text(
            f"✅ Баланс пользователя {target_user_id} пополнен на {amount} ⭐\n"
            f"💫 Было: {current_balance} ⭐\n"
            f"💫 Стало: {new_balance} ⭐"
        )

        # Логируем действие
        logger.info(f"Админ {user_id} добавил {amount} ⭐ пользователю {target_user_id}")

    except (ValueError, TypeError):
        await update.message.reply_text("❌ Неверные аргументы. Используйте: /add_balance <user_id> <amount>")
    except Exception as e:
        logger.error(f"Ошибка при добавлении баланса: {e}")
        await update.message.reply_text("❌ Ошибка при добавлении баланса.")


async def sub_balance(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user_id = update.effective_user.id
    if user_id != ADMIN_CHAT_ID:
        await update.message.reply_text("❌ У вас нет прав администратора.")
        return

    if len(context.args) != 2:
        await update.message.reply_text("Используйте: /sub_balance <user_id> <amount>")
        return

    try:
        target_user_id = int(context.args[0])
        amount = float(context.args[1])

        if amount <= 0:
            await update.message.reply_text("❌ Сумма должна быть положительной.")
            return

        current_balance = await database.get_user_balance(target_user_id)

        if current_balance < amount:
            await update.message.reply_text(
                f"❌ Недостаточно средств у пользователя.\n"
                f"💫 Текущий баланс: {current_balance} ⭐\n"
                f"💫 Попытка списать: {amount} ⭐"
            )
            return

        new_balance = await database.update_user_balance(target_user_id, -amount)

        await update.message.reply_text(
            f"✅ С пользователя {target_user_id} списано {amount} ⭐\n"
            f"💫 Было: {current_balance} ⭐\n"
            f"💫 Стало: {new_balance} ⭐"
        )

        # Логируем действие
        logger.info(f"Админ {user_id} списал {amount} ⭐ у пользователя {target_user_id}")

    except (ValueError, TypeError):
        await update.message.reply_text("❌ Неверные аргументы. Используйте: /sub_balance <user_id> <amount>")
    except Exception as e:
        logger.error(f"Ошибка при списании баланса: {e}")
        await update.message.reply_text("❌ Ошибка при списании баланса.")


async def set_balance(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user_id = update.effective_user.id
    if user_id != ADMIN_CHAT_ID:
        await update.message.reply_text("❌ У вас нет прав администратора.")
        return

    if len(context.args) != 2:
        await update.message.reply_text("Используйте: /set_balance <user_id> <amount>")
        return

    try:
        target_user_id = int(context.args[0])
        amount = float(context.args[1])

        if amount < 0:
            await update.message.reply_text("❌ Баланс не может быть отрицательным.")
            return

        old_balance = await database.get_user_balance(target_user_id)
        await database.set_user_balance(target_user_id, amount)
        new_balance = await database.get_user_balance(target_user_id)

        await update.message.reply_text(
            f"✅ Баланс пользователя {target_user_id} установлен\n"
            f"💫 Было: {old_balance} ⭐\n"
            f"💫 Стало: {new_balance} ⭐"
        )

        # Логируем действие
        logger.info(f"Админ {user_id} установил баланс {amount} ⭐ пользователю {target_user_id}")

    except (ValueError, TypeError):
        await update.message.reply_text("❌ Неверные аргументы. Используйте: /set_balance <user_id> <amount>")
    except Exception as e:
        logger.error(f"Ошибка при установке баланса: {e}")
        await update.message.reply_text("❌ Ошибка при установке баланса.")


async def server_stats(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user_id = update.effective_user.id
    if user_id != ADMIN_CHAT_ID:
        await update.message.reply_text("❌ У вас нет прав администратора.")
        return

    try:
        stats = await database.get_server_stats()

        text = (
            "📊 Статистика сервера:\n\n"
            f"👥 Всего пользователей: {stats['total_users']}\n"
            f"💰 Общий баланс: {stats['total_balance']} ⭐\n"
            f"🎰 Всего игр сыграно: {stats['total_games']}\n"
            f"🏆 Максимальный баланс: {stats['max_balance']} ⭐"
        )

        await update.message.reply_text(text)

    except Exception as e:
        logger.error(f"Ошибка при получении статистики: {e}")
        await update.message.reply_text("❌ Ошибка при получении статистики.")


# Функция для рассылки (заготовка)
async def broadcast(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user_id = update.effective_user.id
    if user_id != ADMIN_CHAT_ID:
        await update.message.reply_text("❌ У вас нет прав администратора.")
        return

    if not context.args:
        await update.message.reply_text("Используйте: /broadcast <сообщение>")
        return

    message = " ".join(context.args)
    await update.message.reply_text("📢 Функция рассылки в разработке...")


# Функции для промокодов
async def create_promo(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user_id = update.effective_user.id
    if user_id != ADMIN_CHAT_ID:
        await update.message.reply_text("❌ У вас нет прав администратора.")
        return

    if len(context.args) != 3:
        await update.message.reply_text(
            "Используйте: /create_promo <код> <сумма> <количество_использований>\n\n"
            "Пример: /create_promo WELCOME100 100 50"
        )
        return

    try:
        code = context.args[0].upper()
        amount = float(context.args[1])
        uses = int(context.args[2])

        await database.create_promo_code(code, amount, uses)
        await update.message.reply_text(
            f"✅ Промокод создан!\n"
            f"🎁 Код: {code}\n"
            f"💰 Сумма: {amount} ⭐\n"
            f"📊 Использований: {uses}"
        )

    except Exception as e:
        logger.error(f"Ошибка создания промокода: {e}")
        await update.message.reply_text("❌ Ошибка при создании промокода.")


async def list_promos(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user_id = update.effective_user.id
    if user_id != ADMIN_CHAT_ID:
        await update.message.reply_text("❌ У вас нет прав администратора.")
        return

    try:
        promos = await database.get_promo_codes()

        if not promos:
            await update.message.reply_text("📝 Нет активных промокодов.")
            return

        text = "📝 Активные промокоды:\n\n"
        for promo in promos:
            code, amount, uses_left = promo
            text += f"🎁 {code} - {amount} ⭐ (осталось: {uses_left})\n"

        await update.message.reply_text(text)

    except Exception as e:
        logger.error(f"Ошибка получения промокодов: {e}")
        await update.message.reply_text("❌ Ошибка при получении промокодов.")


# Функция для отладки реферальной системы
async def debug_referral(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Отладочная команда для проверки реферальной системы"""
    user_id = update.effective_user.id
    if user_id != ADMIN_CHAT_ID:
        await update.message.reply_text("❌ У вас нет прав администратора.")
        return

    if not context.args:
        await update.message.reply_text("Используйте: /debug_ref <user_id>")
        return

    try:
        target_user_id = int(context.args[0])

        # Получаем информацию о пользователе
        profile = await database.get_user_profile(target_user_id)
        if not profile:
            await update.message.reply_text("❌ Пользователь не найден")
            return

        # Получаем рефералов этого пользователя
        async with aiosqlite.connect(database.DB_NAME) as db:
            cursor = await db.execute(
                "SELECT user_id, username FROM users WHERE referrer_id = ?",
                (target_user_id,)
            )
            referrals = await cursor.fetchall()

        text = (
            f"🔧 Отладочная информация пользователя {target_user_id}:\n\n"
            f"👤 Username: @{profile['username'] or 'N/A'}\n"
            f"💰 Баланс: {profile['balance']} ⭐\n"
            f"📊 Рефералов: {profile['referred_count']}\n"
            f"👥 Список рефералов:\n"
        )

        if referrals:
            for ref in referrals:
                text += f"  - {ref[0]} (@{ref[1] or 'N/A'})\n"
        else:
            text += "  Нет рефералов\n"

        await update.message.reply_text(text)

    except Exception as e:
        logger.error(f"Ошибка отладки рефералов: {e}")
        await update.message.reply_text(f"❌ Ошибка: {e}")