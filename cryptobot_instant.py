# cryptobot_instant.py
import logging
import aiohttp
import asyncio
from telegram import Update, InlineKeyboardMarkup, InlineKeyboardButton
from telegram.ext import ContextTypes
from config import CRYPTO_BOT_PAYMENT_TOKEN, STARS_PACKAGES
from exchange_rates import get_stars_packages
import database

logger = logging.getLogger(__name__)


class CryptoBotPayment:
    def __init__(self):
        self.token = CRYPTO_BOT_PAYMENT_TOKEN
        self.base_url = "https://pay.crypt.bot/api/"

    async def create_invoice(self, user_id: int, amount: float) -> dict:
        """Создает инвойс в CryptoBot"""
        try:
            url = f"{self.base_url}createInvoice"
            headers = {
                "Crypto-Pay-API-Token": self.token,
                "Content-Type": "application/json"
            }

            data = {
                "asset": "USDT",
                "amount": str(amount),
                "description": f"Пакет звезд - {amount} USDT",
                "hidden_message": f"User ID: {user_id}",
                "paid_btn_name": "viewItem",
                "paid_btn_url": "https://t.me/your_bot",
                "payload": str(user_id),
                "allow_comments": False,
                "allow_anonymous": False,
                "expires_in": 3600  # 1 час
            }

            async with aiohttp.ClientSession() as session:
                async with session.post(url, json=data, headers=headers) as response:
                    result = await response.json()

                    if result.get("ok"):
                        return {
                            "success": True,
                            "invoice_url": result["result"]["pay_url"],
                            "invoice_id": result["result"]["invoice_id"]
                        }
                    else:
                        logger.error(f"CryptoBot error: {result}")
                        return {"success": False, "error": result.get("error", {}).get("name", "Unknown error")}

        except Exception as e:
            logger.error(f"CryptoBot invoice error: {e}")
            return {"success": False, "error": str(e)}

    async def check_invoice(self, invoice_id: str) -> dict:
        """Проверяет статус инвойса"""
        try:
            url = f"{self.base_url}getInvoices"
            params = {"invoice_ids": invoice_id}
            headers = {"Crypto-Pay-API-Token": self.token}

            async with aiohttp.ClientSession() as session:
                async with session.get(url, params=params, headers=headers) as response:
                    result = await response.json()

                    if result.get("ok") and result["result"]["items"]:
                        invoice = result["result"]["items"][0]
                        return {
                            "status": invoice["status"],
                            "paid": invoice["status"] == "paid",
                            "amount": float(invoice["amount"]),
                            "asset": invoice["asset"]
                        }
                    return {"status": "unknown", "paid": False}

        except Exception as e:
            logger.error(f"CryptoBot check error: {e}")
            return {"status": "error", "paid": False}


crypto_bot = CryptoBotPayment()


async def cryptobot_instant_menu(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Меню моментального пополнения с актуальными ценами"""
    query = update.callback_query
    await query.answer()

    # Получаем актуальные цены
    packages = await get_stars_packages()

    text = (
        "⚡ <b>Моментальное пополнение через CryptoBot</b>\n\n"
        "Выберите пакет звёзд:\n\n"
        "💡 <i>Баланс пополняется автоматически сразу после оплаты!</i>"
    )

    keyboard = []
    for stars, usdt_price in packages.items():
        keyboard.append([
            InlineKeyboardButton(
                f"{stars} ⭐ - {usdt_price} USDT",
                callback_data=f'crypto_instant_{stars}'
            )
        ])

    keyboard.append([InlineKeyboardButton("⬅️ Назад", callback_data='deposit')])

    reply_markup = InlineKeyboardMarkup(keyboard)
    await query.edit_message_text(text, reply_markup=reply_markup, parse_mode='HTML')


async def create_instant_invoice(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Создает инвойс для моментального пополнения"""
    query = update.callback_query
    await query.answer()

    stars_amount = int(query.data.replace('crypto_instant_', ''))
    user_id = query.from_user.id

    # Получаем актуальную цену
    packages = await get_stars_packages()
    usdt_price = packages.get(stars_amount)

    if not usdt_price:
        await query.edit_message_text(
            "❌ Ошибка: пакет не найден",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("⬅️ Назад", callback_data='deposit_cryptobot_instant')]
            ])
        )
        return

    # Создаем инвойс
    result = await crypto_bot.create_invoice(user_id, usdt_price)

    if result["success"]:
        # Сохраняем данные инвойса
        context.user_data["crypto_invoice"] = {
            "id": result["invoice_id"],
            "usd_amount": usdt_price,
            "stars_amount": stars_amount,
            "user_id": user_id
        }

        text = (
            f"💳 <b>Пакет {stars_amount} ⭐</b>\n\n"
            f"💰 Стоимость: {usdt_price} USDT\n"
            f"⭐ Вы получите: {stars_amount} ⭐\n\n"
            f"Нажмите кнопку ниже для оплаты:"
        )

        keyboard = [
            [InlineKeyboardButton("💳 Оплатить сейчас", url=result["invoice_url"])],
            [InlineKeyboardButton("🔍 Проверить оплату", callback_data='check_instant_payment')],
            [InlineKeyboardButton("🔄 Выбрать другой пакет", callback_data='deposit_cryptobot_instant')]
        ]

        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.edit_message_text(text, reply_markup=reply_markup, parse_mode='HTML')
    else:
        await query.edit_message_text(
            f"❌ Ошибка создания платежа\n\n"
            f"Попробуйте позже или используйте другие способы пополнения.",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("⬅️ Назад", callback_data='deposit_cryptobot_instant')]
            ])
        )


async def check_instant_payment(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Проверяет оплату инвойса"""
    query = update.callback_query
    await query.answer()

    invoice_data = context.user_data.get("crypto_invoice")

    if not invoice_data:
        await query.edit_message_text(
            "❌ Не найден активный платеж",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("🔄 Создать новый", callback_data='deposit_cryptobot_instant')]
            ])
        )
        return

    # Проверяем статус инвойса
    result = await crypto_bot.check_invoice(invoice_data["id"])

    if result["paid"]:
        # Автоматически зачисляем звёзды
        await database.update_user_balance(invoice_data["user_id"], invoice_data["stars_amount"])
        new_balance = await database.get_user_balance(invoice_data["user_id"])

        text = (
            f"✅ <b>Оплата подтверждена!</b>\n\n"
            f"💳 Оплачено: {invoice_data['usd_amount']} USDT\n"
            f"⭐ Зачислено: {invoice_data['stars_amount']} ⭐\n"
            f"💰 Новый баланс: {new_balance} ⭐\n\n"
            f"🎉 Спасибо за пополнение!"
        )

        keyboard = [
            [InlineKeyboardButton("🎮 Играть", callback_data='play')],
            [InlineKeyboardButton("💳 Пополнить еще", callback_data='deposit_cryptobot_instant')]
        ]

        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.edit_message_text(text, reply_markup=reply_markup, parse_mode='HTML')

        # Очищаем данные
        context.user_data.pop("crypto_invoice", None)

    elif result["status"] == "active":
        # Платеж еще не прошел
        text = (
            f"⏳ <b>Ожидание оплаты</b>\n\n"
            f"Пакет: <b>{invoice_data['stars_amount']} ⭐</b>\n"
            f"Сумма: <b>{invoice_data['usd_amount']} USDT</b>\n"
            f"Статус: <b>Не оплачено</b>\n\n"
            f"Нажмите '💳 Оплатить сейчас' для завершения платежа."
        )

        keyboard = [
            [InlineKeyboardButton("💳 Оплатить сейчас", callback_data=f'crypto_instant_{invoice_data["stars_amount"]}')],
            [InlineKeyboardButton("🔍 Проверить снова", callback_data='check_instant_payment')],
            [InlineKeyboardButton("🔄 Другой пакет", callback_data='deposit_cryptobot_instant')]
        ]

        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.edit_message_text(text, reply_markup=reply_markup, parse_mode='HTML')
    else:
        # Ошибка или просрочено
        await query.edit_message_text(
            "❌ Платеж не найден или просрочен\n\n"
            "Создайте новый инвойс для оплаты.",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("🔄 Создать новый", callback_data='deposit_cryptobot_instant')]
            ])
        )