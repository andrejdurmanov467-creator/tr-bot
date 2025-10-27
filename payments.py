# payments.py
import logging
import database # Импортируем database, чтобы использовать её функции

logger = logging.getLogger(__name__)

# --- Вспомогательная функция для ручного пополнения (например, админом) ---
# Эта функция может быть вызвана из admin.py или другого места
async def add_stars_to_user_manually(user_id: int, stars: int, admin_context_info: str = ""):
    """
    Вспомогательная функция для добавления звёзд пользователю вручную.
    Например, администратор подтвердил внешний платёж (TON, Подарки).
    """
    try:
        # Обновляем баланс пользователя в базе данных
        await database.update_user_balance(user_id, stars, relative=True)
        # (Опционально) Также можно обновить статистику
        # await database.update_user_stats(user_id, 0, 0) # Не изменяет ставки/выигрыши, но можно добавить отдельное поле для ручных пополнений

        logger.info(f"Ручное пополнение: добавлено {stars} звёзд пользователю {user_id}. Инициатор: {admin_context_info}")
        return True # Успешно
    except Exception as e:
        logger.error(f"Ошибка при ручном пополнении для {user_id}: {e}")
        return False # Ошибка

# --- Вспомогательная функция для проверки статуса внешнего платежа (например, TON) ---
# Это сложнее и требует интеграции с TON API
# async def check_ton_payment_status(payment_hash: str) -> dict:
#     # Псевдокод
#     # response = await ton_api.get_transaction(payment_hash)
#     # if response and response.success and response.amount > 0:
#     #     return {"status": "confirmed", "amount": response.amount, "user_id": response.user_id}
#     # return {"status": "pending/error", ...}
#     pass

# --- Функции для обработки успешного платежа через API (не используются в текущем сценарии) ---
# async def precheckout_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
#     # Этот код не будет использоваться, так как автоматическое пополнение отключено
#     query = update.pre_checkout_query
#     await query.answer(ok=True) # Просто подтверждаем, если бы использовали

# async def successful_payment_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
#     # Этот код не будет использоваться, так как автоматическое пополнение отключено
#     user = update.effective_user
#     successful_payment = update.message.successful_payment
#     stars_added = successful_payment.total_amount
#     user_id = user.id
#     await add_stars_to_user_manually(user_id, stars_added, "API_Payment")
#     await update.message.reply_text(f"Спасибо за пополнение! Добавлено {stars_added} звёзд.")
#     logger.info(f"Платёж через API: пользователь {user_id} добавил {stars_added} звёзд.")