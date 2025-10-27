# deposit_requests.py
from datetime import datetime
import logging
from telegram import Update, InlineKeyboardMarkup, InlineKeyboardButton
from telegram.ext import ContextTypes, ConversationHandler, MessageHandler, filters
from config import ADMIN_CHAT_ID
import database


logger = logging.getLogger(__name__)

# Состояния для ConversationHandler
WAITING_SCREENSHOT = 1


async def start_deposit_request(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Начинает процесс запроса на пополнение"""
    query = update.callback_query
    await query.answer()

    payment_method = query.data.replace('deposit_request_', '')
    context.user_data['deposit_method'] = payment_method

    method_names = {
        'ton': 'TON',
        'gifts': 'Подарки Telegram'
    }

    text = (
        f"📋 <b>Запрос на пополнение через {method_names[payment_method]}</b>\n\n"
        f"1. Совершите перевод\n"
        f"2. Сделайте скриншот подтверждения оплаты\n"
        f"3. Отправьте скриншот в этот чат\n\n"
        f"⚠️ <i>На скриншоте должны быть видны:</i>\n"
        f"• Сумма перевода\n"
        f"• Адрес получателя\n"
        f"• Дата и время\n\n"
        f"🆔 <b>Ваш ID для комментария:</b> <code>{query.from_user.id}</code>"
    )

    keyboard = [
        [InlineKeyboardButton("❌ Отменить", callback_data='cancel_deposit_request')]
    ]

    reply_markup = InlineKeyboardMarkup(keyboard)
    await query.edit_message_text(text, reply_markup=reply_markup, parse_mode='HTML')

    return WAITING_SCREENSHOT


async def handle_screenshot(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Обрабатывает скриншот от пользователя"""
    user = update.effective_user
    payment_method = context.user_data.get('deposit_method')

    if not payment_method:
        await update.message.reply_text("❌ Ошибка: не найден метод оплаты. Начните заново.")
        return ConversationHandler.END

    # Получаем file_id скриншота
    if update.message.photo:
        file_id = update.message.photo[-1].file_id
    elif update.message.document:
        file_id = update.message.document.file_id
    else:
        await update.message.reply_text("❌ Пожалуйста, отправьте скриншот (изображение или файл).")
        return WAITING_SCREENSHOT

    # Создаем запрос в базе данных
    request_id = await database.create_deposit_request(
        user_id=user.id,
        username=user.username,
        amount=0,  # Сумму админ уточнит
        payment_method=payment_method,
        screenshot_file_id=file_id
    )

    # Отправляем уведомление админу
    await notify_admin_about_request(context.bot, request_id, user, payment_method, file_id)

    # Подтверждаем пользователю
    method_names = {
        'ton': 'TON',
        'gifts': 'Подарки Telegram'
    }

    text = (
        f"✅ <b>Запрос отправлен!</b>\n\n"
        f"📋 <b>Детали запроса:</b>\n"
        f"• Метод: {method_names[payment_method]}\n"
        f"• ID запроса: <code>#{request_id}</code>\n"
        f"• Ваш ID: <code>{user.id}</code>\n\n"
        f"⏳ <i>Запрос будет обработан в течение 15 минут</i>\n\n"
        f"📞 <b>По вопросам:</b> @Operator18372"
    )

    await update.message.reply_text(text, parse_mode='HTML')

    # Очищаем данные
    context.user_data.pop('deposit_method', None)

    return ConversationHandler.END


async def notify_admin_about_request(bot, request_id: int, user, payment_method: str, file_id: str):
    """Отправляет уведомление админу о новом запросе"""
    try:
        from datetime import datetime

        method_names = {
            'ton': 'TON',
            'gifts': 'Подарки Telegram'
        }

        text = (
            f"🆕 <b>Новый запрос на пополнение</b>\n\n"
            f"📋 <b>ID запроса:</b> <code>#{request_id}</code>\n"
            f"👤 <b>Пользователь:</b> @{user.username or 'N/A'} (<code>{user.id}</code>)\n"
            f"💳 <b>Метод:</b> {method_names[payment_method]}\n"
            f"🕒 <b>Время:</b> {datetime.now().strftime('%H:%M:%S %d.%m.%Y')}\n\n"
            f"⚡ <b>Действия:</b>"
        )

        keyboard = [
            [
                InlineKeyboardButton("✅ Одобрить", callback_data=f'approve_deposit_{request_id}'),
                InlineKeyboardButton("❌ Отклонить", callback_data=f'reject_deposit_{request_id}')
            ],
            #[InlineKeyboardButton("💬 Уточнить сумму", callback_data=f'ask_amount_{request_id}')]
        ]

        reply_markup = InlineKeyboardMarkup(keyboard)

        # Отправляем сообщение со скриншотом
        message = await bot.send_photo(
            chat_id=ADMIN_CHAT_ID,
            photo=file_id,
            caption=text,
            reply_markup=reply_markup,
            parse_mode='HTML'
        )

        # Сохраняем ID сообщения админа
       # await database.update_deposit_request_status(request_id, 'pending', message.message_id)

    except Exception as e:
        logger.error(f"Ошибка отправки уведомления админу: {e}")


async def cancel_deposit_request(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Отменяет запрос на пополнение"""
    query = update.callback_query
    await query.answer()

    # Очищаем данные
    context.user_data.pop('deposit_method', None)

    text = "❌ Запрос на пополнение отменен."
    await query.edit_message_text(text)

    return ConversationHandler.END


# Обработчики для админа
async def handle_deposit_approval(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Обрабатывает одобрение пополнения админом"""
    try:
        query = update.callback_query
        await query.answer()

        request_id = int(query.data.replace('approve_deposit_', ''))
        print(f"🔄 Одобряем запрос #{request_id}")

        # Получаем информацию о запросе
        request = await database.get_deposit_request(request_id)
        if not request:
            await query.edit_message_text("❌ Запрос не найден.")
            return

        # request - это кортеж, индексы согласно структуре таблицы:
        # [0]user_id, [1]username, [2]amount, [3]payment_method, [4]screenshot_file_id, [5]id
        user_id = request[0]  # user_id
        amount = request[2]  # amount

        print(f"📊 user_id: {user_id}, amount: {amount}")

        # Зачисляем баланс пользователю
        new_balance = await database.update_user_balance(user_id, amount)
        print(f"💰 Баланс пользователя {user_id} обновлен: {new_balance}")

        # Обновляем статус запроса
        await database.update_deposit_request_status(request_id, 'approved')

        # Уведомляем пользователя
        method_names = {
            'ton': 'TON',
            'gifts': 'Подарки Telegram'
        }

        user_text = (
            f"✅ <b>Ваш запрос на пополнение одобрен!</b>\n\n"
            f"📋 <b>Детали запроса:</b>\n"
            f"• ID запроса: <code>#{request_id}</code>\n"
            f"• Метод: {method_names[request[3]]}\n"  # payment_method
            f"• Сумма: {amount} ⭐\n\n"
            f"💰 <b>Баланс пополнен!</b>\n"
            f"• Зачислено: +{amount} ⭐\n"
            f"• Новый баланс: {new_balance} ⭐\n\n"
            f"🎉 <i>Спасибо за пополнение! Приятной игры!</i>"
        )

        await context.bot.send_message(
            chat_id=user_id,
            text=user_text,
            parse_mode='HTML'
        )

        print(f"✅ Запрос #{request_id} одобрен, пользователь уведомлен")

        # Обновляем сообщение админа
        new_text = query.message.text + f"\n\n✅ <b>ОДОБРЕНО</b> администратором\n💰 Зачислено: {amount} ⭐\n👤 Пользователь уведомлен"
        await query.edit_message_text(new_text, parse_mode='HTML')

    except Exception as e:
        print(f"❌ Ошибка при одобрении: {e}")
        await query.edit_message_text(f"❌ Ошибка: {e}")


async def handle_deposit_rejection(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Обрабатывает отклонение пополнения админом"""
    try:
        query = update.callback_query
        await query.answer()

        request_id = int(query.data.replace('reject_deposit_', ''))
        print(f"🔄 Отклоняем запрос #{request_id}")

        # Получаем информацию о запросе
        request = await database.get_deposit_request(request_id)
        if not request:
            await query.edit_message_text("❌ Запрос не найден.")
            return

        user_id = request[0]  # user_id

        # Обновляем статус запроса
        await database.update_deposit_request_status(request_id, 'rejected')

        # Уведомляем пользователя
        method_names = {
            'ton': 'TON',
            'gifts': 'Подарки Telegram'
        }

        user_text = (
            f"❌ <b>Ваш запрос на пополнение отклонен</b>\n\n"
            f"📋 <b>Детали запроса:</b>\n"
            f"• ID запроса: <code>#{request_id}</code>\n"
            f"• Метод: {method_names[request[3]]}\n"  # payment_method
            f"📞 <b>Причина отклонения:</b> Уточните у оператора @Operator18372\n\n"
            f"⚠️ <i>Возможные причины:</i>\n"
            f"• Неверный скриншот\n"
            f"• Несоответствие суммы\n"
            f"• Ошибка перевода\n"
            f"• Техническая проблема\n\n"
            f"🔁 <i>Вы можете создать новый запрос после устранения проблемы</i>"
        )

        await context.bot.send_message(
            chat_id=user_id,
            text=user_text,
            parse_mode='HTML'
        )

        print(f"❌ Запрос #{request_id} отклонен, пользователь уведомлен")

        # Обновляем сообщение админа
        new_text = query.message.text + f"\n\n❌ <b>ОТКЛОНЕНО</b> администратором\n👤 Пользователь уведомлен"
        await query.edit_message_text(new_text, parse_mode='HTML')

    except Exception as e:
        print(f"❌ Ошибка при отклонении: {e}")
        await query.edit_message_text(f"❌ Ошибка: {e}")

