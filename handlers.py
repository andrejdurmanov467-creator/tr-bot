# handlers.py
import logging
import asyncio
from html import escape
from subscription import check_subscription_decorator
from telegram import Update, InlineKeyboardMarkup, InlineKeyboardButton
from telegram.ext import ContextTypes, ConversationHandler
import database
from config import MIN_BET, MAX_BET, MIN_WITHDRAWAL, ADMIN_CHAT_ID, BOT_USERNAME, COEFFS, TON_WALLET_ADDRESS, \
    PREMIUM_ACCOUNT_USERNAME, REFERRAL_BONUS
from ui import get_main_menu_keyboard, get_game_choice_keyboard, get_back_to_menu_keyboard_nested, \
    get_back_to_menu_keyboard_simple, get_deposit_keyboard, get_deposit_ton_keyboard, get_deposit_gifts_keyboard

logger = logging.getLogger(__name__)

# Определение состояний для ConversationHandler
MAIN_MENU, GAME_CHOICE, BET_PLACEMENT, CHOOSING_HIGHER_LOWER, RESULT_SHOWN, WITHDRAW_AMOUNT, REQUEST_SENT = range(7)


@check_subscription_decorator
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    user = update.effective_user
    referrer_id = None
    if context.args:
        try:
            referrer_id = int(context.args[0])
            if referrer_id == user.id:
                referrer_id = None  # Пользователь не может реферить сам себя
                logger.info(f"Пользователь {user.id} попытался использовать собственную реферальную ссылку")
        except (ValueError, TypeError):
            logger.warning(f"Неверный реферальный аргумент: {context.args[0]}")
            pass  # Если аргумент не число, игнорируем

    # Проверяем, новый ли пользователь
    is_new_user = not await database.user_exists(user.id)
    logger.info(f"Пользователь {user.id} - новый: {is_new_user}, реферер: {referrer_id}")

    await database.add_user_if_not_exists(user.id, user.username, referrer_id)

    # Уведомляем реферера о новом реферале (только для новых пользователей)
    if referrer_id and is_new_user:
        try:
            # Проверяем, существует ли реферер
            if await database.user_exists(referrer_id):
                from config import REFERRAL_BONUS
                await context.bot.send_message(
                    chat_id=referrer_id,
                    text=f"🎉 По вашей ссылке зарегистрировался новый пользователь @{user.username or user.id}! Вы получили {REFERRAL_BONUS} ⭐"
                )
                logger.info(f"Уведомление отправлено рефереру {referrer_id}")
            else:
                logger.warning(f"Реферер {referrer_id} не существует, уведомление не отправлено")
        except Exception as e:
            logger.error(f"Не удалось уведомить реферера {referrer_id}: {e}")

    text = f"👋 Привет, {user.mention_html()}!\n\nДобро пожаловать в наш игровой бот! Выбери действие:"
    reply_markup = get_main_menu_keyboard()

    if update.message:
        await update.message.reply_html(text, reply_markup=reply_markup)
    elif update.callback_query:
        await update.callback_query.edit_message_text(text, reply_markup=reply_markup, parse_mode='HTML')

    return MAIN_MENU


@check_subscription_decorator
async def start_over(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    return await start(update, context)


@check_subscription_decorator
async def back_to_menu(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()

    user = update.effective_user
    text = f"👋 Привет, {user.mention_html()}!\n\nВы в главном меню. Выберите действие:"
    reply_markup = get_main_menu_keyboard()

    await query.edit_message_text(text, reply_markup=reply_markup, parse_mode='HTML')

    return ConversationHandler.END


@check_subscription_decorator
async def play_game(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    await query.edit_message_text("Выберите игру:", reply_markup=get_game_choice_keyboard())
    return GAME_CHOICE


@check_subscription_decorator
async def choose_game(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    game_name = query.data.split('_')[2]
    context.user_data["game"] = game_name

    if game_name == "dice":
        # Для костей спрашиваем, на что ставим
        await query.edit_message_text(
            f"Вы выбрали Кости.\nТеперь выберите: ставите на <b>Больше 3</b> или <b>Меньше 4</b>?",
            parse_mode='HTML',
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("Больше 3", callback_data='bet_higher')],
                [InlineKeyboardButton("Меньше 4", callback_data='bet_lower')],
                [get_back_to_menu_keyboard_simple().inline_keyboard[0][0]]  # Кнопка "Назад"
            ]))
        return CHOOSING_HIGHER_LOWER
    else:
        # Для других игр - просто ставка
        await query.edit_message_text(
            f"Вы выбрали {game_name}. Теперь введите вашу ставку (от {MIN_BET} до {MAX_BET} ⭐):")
        return BET_PLACEMENT


@check_subscription_decorator
async def choose_higher_lower(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    choice = query.data.split('_')[1]  # 'higher' или 'lower'
    context.user_data["bet_choice"] = choice
    await query.edit_message_text(
        f"Вы выбрали ставку на <b>{'Больше 3' if choice == 'higher' else 'Меньше 4'}</b>.\nТеперь введите вашу ставку (от {MIN_BET} до {MAX_BET} ⭐):")
    return BET_PLACEMENT


@check_subscription_decorator
async def place_bet(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    user = update.effective_user
    try:
        bet = int(update.message.text)
    except (ValueError, TypeError):
        await update.message.reply_text("Пожалуйста, введите числовое значение.",
                                        reply_markup=get_back_to_menu_keyboard_nested())
        return RESULT_SHOWN

    user_balance = await database.get_user_balance(user.id)

    if not (MIN_BET <= bet <= MAX_BET) or bet > user_balance:
        await update.message.reply_text(f"Некорректная ставка. Ваш баланс: {user_balance} ⭐.",
                                        reply_markup=get_back_to_menu_keyboard_nested())
        return RESULT_SHOWN

    await database.update_user_balance(user.id, -bet, relative=True)

    game_emoji_map = {
        "dice": "🎲",
        "basketball": "🏀",
        "football": "⚽",
        "slots": "🎰"
    }
    game_emoji = game_emoji_map.get(context.user_data["game"], "❓")

    if context.user_data["game"] == "slots":
        win_amount, result_text = simulate_slots(bet)
    elif context.user_data["game"] == "dice":
        # Для костей используем новую логику с выбором
        msg = await context.bot.send_dice(chat_id=update.effective_chat.id, emoji=game_emoji)
        await asyncio.sleep(3.5)
        dice_value = msg.dice.value
        win_amount, result_text = calculate_win_dice(context.user_data["game"], dice_value, bet,
                                                     context.user_data.get("bet_choice"))
    else:
        # Для других игр - оригинальная логика
        msg = await context.bot.send_dice(chat_id=update.effective_chat.id, emoji=game_emoji)
        await asyncio.sleep(3.5)
        dice_value = msg.dice.value
        win_amount, result_text = calculate_win_dice(context.user_data["game"], dice_value, bet)

    if win_amount > 0:
        await database.update_user_balance(user.id, win_amount, relative=True)

    await database.update_user_stats(user.id, bet, win_amount)

    final_balance = await database.get_user_balance(user.id)

    text = (f"{result_text}\n\n"
            f"Ваша ставка: {bet} ⭐ | Выигрыш: {win_amount} ⭐\n"
            f"Ваш новый баланс: <b>{final_balance}</b> ⭐")

    await update.message.reply_html(text, reply_markup=get_back_to_menu_keyboard_nested())
    return RESULT_SHOWN


def simulate_slots(bet):
    import random
    outcomes = [
        (COEFFS['slots_jackpot'], "ДЖЕКПОТ! 7️⃣7️⃣7️⃣", 1),
        (COEFFS['slots_grapes'], "Отлично! Три винограда! 🍇🍇🍇", 5),
        (COEFFS['slots_lemon'], "Неплохо! Три лимона! 🍋🍋🍋", 10),
        (COEFFS['slots_bar'], "Выигрыш! Три BAR! 🅱️🅱️🅱️", 20),
        (COEFFS['ball_near'], "Почти! Возврат ставки.", 40),  # Используем коэффициент из другого словаря
        (0, "К сожалению, вы проиграли.", 53)  # Оставшиеся 53%
    ]

    total_weight = sum(outcome[2] for outcome in outcomes)
    choice = random.randint(1, total_weight)
    current_weight = 0
    for coeff, text, weight in outcomes:
        current_weight += weight
        if choice <= current_weight:
            win_amount = int(bet * coeff)
            return win_amount, text
    return 0, "К сожалению, вы проиграли."


def calculate_win_dice(game, dice_value, bet, bet_choice=None):
    """
    Логика для игр, использующих кости (dice, basketball, football).
    Теперь для 'dice' реализует "Больше/Меньше" с учётом bet_choice.
    """
    if game == 'dice':
        if bet_choice == 'higher':
            # Ставка на "Больше 3" (т.е. 4, 5, 6)
            if dice_value > 3:
                return int(bet * COEFFS.get('dice_high_low', 2)), f"Выпало {dice_value}! Вы выиграли!"
            else:
                return 0, f"Выпало {dice_value}. Вы проиграли."
        elif bet_choice == 'lower':
            # Ставка на "Меньше 4" (т.е. 1, 2, 3)
            if dice_value < 4:
                return int(bet * COEFFS.get('dice_high_low', 2)), f"Выпало {dice_value}! Вы выиграли!"
            else:
                return 0, f"Выпало {dice_value}. Вы проиграли."
        else:
            # Если выбор не был сделан (например, ошибка), считаем проигрышем
            return 0, "Ошибка при выборе ставки. Вы проиграли."
    elif game in ['basketball', 'football']:
        # Оригинальная логика для баскетбола/футбола
        if dice_value == 5:  # Условно, 5 - гол
            return int(bet * COEFFS['ball_goal']), "ГОЛ! Вы победили!"
        elif dice_value == 4:  # Условно, 4 - рядом
            return int(bet * COEFFS['ball_near']), "Почти! Ваша ставка возвращена."
    # Проигрыш для баскетбола/футбола
    return 0, "К сожалению, вы проиграли."


@check_subscription_decorator
async def withdraw(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    user_id = update.effective_user.id
    user_balance = await database.get_user_balance(user_id)

    if user_balance < MIN_WITHDRAWAL:
        await query.edit_message_text(
            f"❌ Ошибка: минимальная сумма для вывода {MIN_WITHDRAWAL} ⭐. У вас на балансе {user_balance} ⭐.",
            reply_markup=get_back_to_menu_keyboard_nested())
        return REQUEST_SENT

    await query.edit_message_text(f"Ваш баланс: {user_balance} ⭐. Введите сумму, которую хотите вывести:")
    return WITHDRAW_AMOUNT


@check_subscription_decorator
async def process_withdrawal_amount(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    user = update.effective_user
    user_id = user.id
    try:
        amount = int(update.message.text)
    except (ValueError, TypeError):
        await update.message.reply_text("Пожалуйста, введите числовое значение.",
                                        reply_markup=get_back_to_menu_keyboard_nested())
        return REQUEST_SENT

    user_balance = await database.get_user_balance(user.id)

    if amount < MIN_WITHDRAWAL or amount > user_balance:
        await update.message.reply_text(f"Некорректная сумма. Вывод доступен от 50⭐.",
                                        reply_markup=get_back_to_menu_keyboard_nested())
        return REQUEST_SENT

    await database.update_user_balance(user.id, -amount, relative=True)
    new_balance = await database.get_user_balance(user_id)

    admin_message = (f"❗️ <b>Новый запрос на вывод</b> ❗️\n\n"
                     f"Пользователь: {user.mention_html()} ({user.id})\n"
                     f"Сумма: <b>{amount}</b> ⭐\n"
                     f"Баланс после: {new_balance} ⭐")

    try:
        if ADMIN_CHAT_ID:
            await context.bot.send_message(chat_id=ADMIN_CHAT_ID, text=admin_message, parse_mode='HTML')
            await update.message.reply_text(f"✅ Ваш запрос на вывод {amount} ⭐ принят.",
                                            reply_markup=get_back_to_menu_keyboard_nested())
        else:
            await update.message.reply_text("Ошибка: не удалось отправить запрос.",
                                            reply_markup=get_back_to_menu_keyboard_nested())
            await database.update_user_balance(user.id, amount, relative=True)
    except Exception as e:
        logger.error(f"Ошибка вывода: {e}")
        await update.message.reply_text("Ошибка: не удалось отправить запрос.",
                                        reply_markup=get_back_to_menu_keyboard_nested())
        await database.update_user_balance(user.id, amount, relative=True)

    return REQUEST_SENT


@check_subscription_decorator
async def show_top(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    if query:
        await query.answer()

    top_users = await database.get_top_users(10)

    if not top_users:
        text = "🏆 Таблица лидеров пока пуста."
    else:
        text = "<b>🏆 Топ-10 игроков по балансу:</b>\n\n"
        for i, user in enumerate(top_users):
            rank = i + 1
            display_name = user.get('username') or f"User {user['user_id']}"
            safe_display_name = escape(display_name)
            balance = user['balance']

            line = f"<b>{rank}.</b> {safe_display_name} — <code>{balance}</code> ⭐\n"
            if user['user_id'] == update.effective_user.id:
                line = f"➡️ {line}"
            text += line

    reply_markup = get_back_to_menu_keyboard_simple()

    if query:
        await query.edit_message_text(text, reply_markup=reply_markup, parse_mode='HTML')
    else:
        await update.message.reply_html(text, reply_markup=reply_markup)


@check_subscription_decorator
async def profile(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    if query:
        await query.answer()

    user = update.effective_user
    user_id = user.id
    username = user.username
    profile_data = await database.get_user_profile(user_id)

    if not profile_data:
        await query.edit_message_text("❌ Профиль не найден.", reply_markup=get_back_to_menu_keyboard_simple())
        return

    balance = profile_data['balance']
    total_deposited = profile_data['total_deposited']
    total_won = profile_data['total_won']
    total_withdrawn = profile_data['total_withdrawn']
    referred_count = profile_data['referred_count']

    # Генерация реферальной ссылки
    if BOT_USERNAME:
        referral_link = f"https://t.me/{BOT_USERNAME}?start={user_id}"
    else:
        # Замените 'your_bot_username' на настоящее имя вашего бота в config.py
        referral_link = f"https://t.me/your_bot_username?start={user_id}"

    safe_username = escape(username) if username else "не задан"
    safe_user_mention = user.mention_html() if user.username else f"<a href='tg://user?id={user_id}'>{escape(user.first_name)}</a>"

    text = (
        "<b>👤 Ваш Профиль</b>\n\n"
        f"├ 📋<b>Имя:</b> {safe_user_mention}\n"
        f"├ 👀<b>Username:</b> @{safe_username}\n"
        f"├ 📱 <b>ID:</b> <code>{user_id}</code>\n"
        f"├ 💰<b>Баланс:</b> <b>{balance}</b> ⭐\n"
        f"├ 💲<b>Всего пополнено:</b> <code>{total_deposited}</code> ⭐\n"
        f"├ 💸<b>Всего выиграно:</b> <code>{total_won}</code> ⭐\n"
        f"├ ✔<b>Всего выведено:</b> <code>{total_withdrawn}</code> ⭐\n"
        f"├ 🙋‍♂️<b>Рефералов:</b> <code>{referred_count}</code>\n"
        f"└ 🎱<b>Реферальная ссылка:</b> <code>{referral_link}</code>\n\n"
        f"💎 <b>Приглашайте друзей и получайте {REFERRAL_BONUS} ⭐ за каждого!</b>"
    )

    reply_markup = get_back_to_menu_keyboard_simple()

    if query:
        await query.edit_message_text(text, reply_markup=reply_markup, parse_mode='HTML')
    else:
        await update.message.reply_html(text, reply_markup=reply_markup)


@check_subscription_decorator
async def deposit(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    text = "Выберите способ пополнения."
    reply_markup = get_deposit_keyboard()
    await query.edit_message_text(text, reply_markup=reply_markup, parse_mode='HTML')


@check_subscription_decorator
async def deposit_ton(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    text = (
        f"💳 <b>Пополнение через Fragment</b>\n\n"
        f"Для пополнения отправьте звёзды через Fragment\n"
       
        f" https://clck.ru/3PtxMV \n"
        f"После перевода, пожалуйста, отправьте скриншот оплаты на аккаунт @Operator18372."
    )
    keyboard = [
        [InlineKeyboardButton("✅ Я пополнил(а)", callback_data='deposit_request_ton')],
        [InlineKeyboardButton("⬅️ Назад", callback_data='deposit')]
    ]

    reply_markup = InlineKeyboardMarkup(keyboard)
    await query.edit_message_text(text, reply_markup=reply_markup, parse_mode='HTML')


@check_subscription_decorator
async def deposit_gifts(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    text = (
        f"🎁 <b>Пополнение через Подарки Telegram</b>\n\n"
        f"Пожалуйста, отправьте <b>Подарки</b> на следующий аккаунт:\n"
        f"@{PREMIUM_ACCOUNT_USERNAME}\n\n"
        f"<i>Обратите внимание: бот не может автоматически отследить этот платёж. "
        f"После отправки подарков, пожалуйста, отправьте скриншот оплаты на аккаунт @Operator18372.</i>"
    )
    keyboard = [
        [InlineKeyboardButton("✅ Я пополнил(а)", callback_data='deposit_request_gifts')],
        [InlineKeyboardButton("⬅️ Назад", callback_data='deposit')]
    ]

    reply_markup = InlineKeyboardMarkup(keyboard)
    await query.edit_message_text(text, reply_markup=reply_markup, parse_mode='HTML')


# --- НОВАЯ ФУНКЦИЯ ДЛЯ ПРОМОКОДОВ ---
@check_subscription_decorator
async def use_promo(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Обработчик команды /promo"""
    if not context.args:
        await update.message.reply_text(
            "🎁 Использование промокода:\n/promo <код>\n\nПример: /promo WELCOME100"
        )
        return

    promo_code = context.args[0].upper()
    user_id = update.effective_user.id

    success, amount, message = await database.use_promo_code(user_id, promo_code)

    if success:
        # Показываем обновленный баланс
        new_balance = await database.get_user_balance(user_id)
        message += f"\n\n💰 Ваш новый баланс: {new_balance} ⭐"

    await update.message.reply_text(message)


# --- Функции для обработки состояний ---
@check_subscription_decorator
async def fallback_to_main_menu(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    user = update.effective_user
    text = f"👋 Привет, {user.mention_html()}!\n\nВы в главном меню. Выберите действие:"
    reply_markup = get_main_menu_keyboard()
    if update.message:
        await update.message.reply_html(text, reply_markup=reply_markup)
    elif update.callback_query:
        await update.callback_query.edit_message_text(text, reply_markup=reply_markup, parse_mode='HTML')
    return MAIN_MENU

# Не забываем импортировать InlineKeyboardMarkup и InlineKeyboardButton
# Это уже добавлено в начале файла