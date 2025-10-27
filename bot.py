import asyncio
import logging
import sys
import os
import admin

# Настройка логирования ДО всех импортов
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO,
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler('bot.log')
    ]
)

logger = logging.getLogger(__name__)


def main():
    """Основная функция"""
    print("=== ЗАПУСК ТЕЛЕГРАМ БОТА ===")

    try:
        # Добавляем текущую директорию в путь
        sys.path.append(os.path.dirname(os.path.abspath(__file__)))

        logger.info("Проверка импортов...")

        # Импортируем здесь, чтобы видеть ошибки
        from telegram import Update, BotCommand
        from telegram.ext import (
            Application,
            CommandHandler,
            MessageHandler,
            filters,
            CallbackQueryHandler,
            ConversationHandler
        )

        import handlers
        import database
        from config import BOT_TOKEN

        logger.info("Все импорты успешны")

    except ImportError as e:
        logger.error(f"Ошибка импорта: {e}")
        print(f"ОШИБКА: {e}")
        input("Нажмите Enter для выхода...")
        return

    def setup_handlers(application):
        """Настройка всех обработчиков"""
        # Импортируем subscription здесь, чтобы избежать циклических импортов
        from subscription import subscription_callback

        # Обработчик проверки подписки (ДОЛЖЕН БЫТЬ ПЕРВЫМ!)
        application.add_handler(CallbackQueryHandler(subscription_callback, pattern='^check_subscription$'))

        application.add_handler(CommandHandler('promo', handlers.use_promo))
        #application.add_handler(CommandHandler("debug_ref", admin.debug_referral))
        from cryptobot_instant import (
            cryptobot_instant_menu,
            create_instant_invoice,
            check_instant_payment
            # refresh_prices больше не импортируем
        )

        application.add_handler(CallbackQueryHandler(cryptobot_instant_menu, pattern='^deposit_cryptobot_instant$'))
        application.add_handler(CallbackQueryHandler(create_instant_invoice, pattern='^crypto_instant_'))
        application.add_handler(CallbackQueryHandler(check_instant_payment, pattern='^check_instant_payment$'))
        #application.add_handler(CallbackQueryHandler(refresh_prices, pattern='^refresh_prices$'))
        from deposit_requests import (
            start_deposit_request,
            handle_screenshot,
            cancel_deposit_request,
            handle_deposit_approval,
            handle_deposit_rejection,

            WAITING_SCREENSHOT
        )


        # ConversationHandler для игр
        conv_handler_play = ConversationHandler(
            entry_points=[CallbackQueryHandler(handlers.play_game, pattern='^play$')],
            states={
                handlers.GAME_CHOICE: [CallbackQueryHandler(handlers.choose_game, pattern='^choose_game_.*$')],
                handlers.CHOOSING_HIGHER_LOWER: [
                    CallbackQueryHandler(handlers.choose_higher_lower, pattern='^bet_(higher|lower)$'),
                    CallbackQueryHandler(handlers.back_to_menu, pattern='^back_to_start$'),
                    CallbackQueryHandler(handlers.back_to_menu, pattern='^main_menu_from_nested$')
                ],
                handlers.BET_PLACEMENT: [MessageHandler(filters.TEXT & ~filters.COMMAND, handlers.place_bet)],
                handlers.RESULT_SHOWN: [
                    MessageHandler(filters.TEXT & ~filters.COMMAND, handlers.fallback_to_main_menu),
                    CallbackQueryHandler(handlers.back_to_menu, pattern='^back_to_start$'),
                    CallbackQueryHandler(handlers.back_to_menu, pattern='^main_menu_from_nested$')
                ],
            },
            fallbacks=[CallbackQueryHandler(handlers.back_to_menu, pattern='^back_to_start$'),
                       CommandHandler('start', handlers.start)],
            per_message=False
        )

        # ConversationHandler для вывода
        conv_handler_withdraw = ConversationHandler(
            entry_points=[CallbackQueryHandler(handlers.withdraw, pattern='^withdraw$')],
            states={
                handlers.WITHDRAW_AMOUNT: [
                    MessageHandler(filters.TEXT & ~filters.COMMAND, handlers.process_withdrawal_amount)],
                handlers.REQUEST_SENT: [
                    MessageHandler(filters.TEXT & ~filters.COMMAND, handlers.fallback_to_main_menu),
                    CallbackQueryHandler(handlers.back_to_menu, pattern='^back_to_start$'),
                    CallbackQueryHandler(handlers.back_to_menu, pattern='^main_menu_from_nested$')
                ],
            },
            fallbacks=[CallbackQueryHandler(handlers.back_to_menu, pattern='^back_to_start$'),
                       CommandHandler('start', handlers.start)],
            per_message=False
        )
        # ConversationHandler для запросов на пополнение
        conv_handler_deposit_request = ConversationHandler(
            entry_points=[
                CallbackQueryHandler(start_deposit_request, pattern='^deposit_request_'),
            ],
            states={
                WAITING_SCREENSHOT: [
                    MessageHandler(filters.PHOTO | filters.Document.IMAGE, handle_screenshot),
                    MessageHandler(filters.TEXT & ~filters.COMMAND, handle_screenshot),
                    # На случай если отправят файлом
                ],
            },
            fallbacks=[
                CallbackQueryHandler(cancel_deposit_request, pattern='^cancel_deposit_request$'),
            ],
            per_message=False
        )

        application.add_handler(conv_handler_deposit_request)

        # Регистрация обработчиков
        application.add_handler(conv_handler_play)
        application.add_handler(conv_handler_withdraw)

        # CallbackQueryHandler
        application.add_handler(CallbackQueryHandler(handlers.profile, pattern='^profile$'))
        application.add_handler(CallbackQueryHandler(handlers.play_game, pattern='^play$'))
        application.add_handler(CallbackQueryHandler(handlers.show_top, pattern='^top$'))
        application.add_handler(CallbackQueryHandler(handlers.withdraw, pattern='^withdraw$'))
        application.add_handler(CallbackQueryHandler(handlers.start_over, pattern='^start_over$'))
        application.add_handler(CallbackQueryHandler(handlers.back_to_menu, pattern='^back_to_start$'))
        application.add_handler(CallbackQueryHandler(handlers.back_to_menu, pattern='^main_menu_from_nested$'))
        application.add_handler(CallbackQueryHandler(handlers.deposit, pattern='^deposit$'))
        application.add_handler(CallbackQueryHandler(handlers.deposit_ton, pattern='^deposit_ton$'))
        application.add_handler(CallbackQueryHandler(handlers.deposit_gifts, pattern='^deposit_gifts$'))
        application.add_handler(CallbackQueryHandler(handlers.fallback_to_main_menu, pattern='^back_to_start$'))


        # CommandHandler для админ-команд
        application.add_handler(CommandHandler("admin", admin.admin_panel))
        application.add_handler(CommandHandler("check_balance", admin.check_user_balance))
        application.add_handler(CommandHandler("add_balance", admin.add_balance))
        application.add_handler(CommandHandler("sub_balance", admin.sub_balance))
        application.add_handler(CommandHandler("set_balance", admin.set_balance))
        application.add_handler(CommandHandler("server_stats", admin.server_stats))
        application.add_handler(CommandHandler("broadcast", admin.broadcast))
        application.add_handler(CommandHandler("create_promo", admin.create_promo))
        application.add_handler(CommandHandler("list_promos", admin.list_promos))
        application.add_handler(CallbackQueryHandler(handle_deposit_approval, pattern='^approve_deposit_'))
        application.add_handler(CallbackQueryHandler(handle_deposit_rejection, pattern='^reject_deposit_'))


        # CommandHandler для пользовательских команд
        application.add_handler(CommandHandler('start', handlers.start))
        application.add_handler(CommandHandler('profile', handlers.profile))

        logger.info("Все обработчики зарегистрированы")

    try:
        # Создаем и запускаем приложение СИНХРОННО
        logger.info("Инициализация базы данных...")

        # Запускаем инициализацию БД в event loop
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        loop.run_until_complete(database.init_db())

        logger.info("Создание приложения...")
        application = Application.builder().token(BOT_TOKEN).build()

        # Настройка обработчиков
        setup_handlers(application)

        logger.info("Установка команд бота...")
        loop.run_until_complete(application.bot.set_my_commands([
            BotCommand("start", "Запустить бота"),
            BotCommand("profile", "Посмотреть профиль"),
        ]))

        print("\n" + "=" * 50)
        print("🎰 БОТ УСПЕШНО ЗАПУЩЕН!")
        print("Для остановки нажмите Ctrl+C")
        print("=" * 50 + "\n")

        # Запускаем polling СИНХРОННО
        application.run_polling()

    except KeyboardInterrupt:
        print("\n✅ Бот остановлен пользователем")
    except Exception as e:
        logger.error(f"Критическая ошибка: {e}")
        print(f"КРИТИЧЕСКАЯ ОШИБКА: {e}")
    finally:
        print("Работа бота завершена")


if __name__ == "__main__":
    main()