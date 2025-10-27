import asyncio
import logging
import sys
import os

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)

logger = logging.getLogger(__name__)


async def run_bot():
    """Запуск бота"""
    try:
        # Импорты внутри функции
        from telegram.ext import Application
        from config import BOT_TOKEN

        # Создаем приложение
        application = Application.builder().token(BOT_TOKEN).build()

        # Простая команда для теста
        from telegram import Update
        from telegram.ext import CommandHandler

        async def start(update: Update, context):
            await update.message.reply_text("🎰 Бот запущен и работает!")

        application.add_handler(CommandHandler("start", start))

        # Запускаем
        print("Бот запускается...")
        await application.run_polling()

    except Exception as e:
        logger.error(f"Ошибка: {e}")
        raise


def main():
    print("=== ПРОСТОЙ ТЕСТ БОТА ===")

    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

    try:
        asyncio.run(run_bot())
    except KeyboardInterrupt:
        print("\nБот остановлен")
    except Exception as e:
        print(f"Ошибка: {e}")


if __name__ == "__main__":
    main()