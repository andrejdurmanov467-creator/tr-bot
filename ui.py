# ui.py
from telegram import InlineKeyboardButton, InlineKeyboardMarkup

def get_main_menu_keyboard():
    keyboard = [
        [
            # Убрали кнопку "🎮 Играть", переместим её
            # InlineKeyboardButton("🎮 Играть", callback_data='play'), # <-- Убрана из первой строки
        ],
        [
            # Переместили "🎮 Играть" сюда
            InlineKeyboardButton("🎮 Играть", callback_data='play'),
            # Убрали кнопку "📜 Правила"
            # InlineKeyboardButton("📜 Правила", callback_data='rules'),
        ],
        [
            InlineKeyboardButton("🏆 Топ", callback_data='top'),
            # Переместили "🏆 Топ" сюда
        ],
        [
            InlineKeyboardButton("👤 Профиль", callback_data='profile'),
            InlineKeyboardButton("📤 Вывести", callback_data='withdraw'),
        ],
        [
            InlineKeyboardButton("⭐ Пополнить", callback_data='deposit'),
        ]
    ]
    return InlineKeyboardMarkup(keyboard)

def get_game_choice_keyboard():
    keyboard = [
        [
            InlineKeyboardButton("🎲 Кости (Больше/Меньше)", callback_data='choose_game_dice'),
            InlineKeyboardButton("🏀 Баскетбол", callback_data='choose_game_basketball'),
        ],
        [
            InlineKeyboardButton("⚽ Футбол", callback_data='choose_game_football'),
            InlineKeyboardButton("🎰 Слоты", callback_data='choose_game_slots'),
        ],
        [
            InlineKeyboardButton("🔙 Назад", callback_data='back_to_start'),
        ]
    ]
    return InlineKeyboardMarkup(keyboard)

def get_back_to_menu_keyboard_simple():
    keyboard = [
        [InlineKeyboardButton("🔙 Назад", callback_data='back_to_start')]
    ]
    return InlineKeyboardMarkup(keyboard)

def get_back_to_menu_keyboard_nested():
    keyboard = [
        [InlineKeyboardButton("🔙 Назад", callback_data='main_menu_from_nested')]
    ]
    return InlineKeyboardMarkup(keyboard)

def get_deposit_keyboard():
    keyboard = [
        [InlineKeyboardButton("⚡ CryptoBot (Мгновенно)", callback_data='deposit_cryptobot_instant')],
        [InlineKeyboardButton("💳 Fragment", callback_data='deposit_ton')],
        [InlineKeyboardButton("🎁 Подарки", callback_data='deposit_gifts')],
        [InlineKeyboardButton("⬅️ Назад", callback_data='back_to_start')]
    ]
    return InlineKeyboardMarkup(keyboard)

# Новые клавиатуры для TON и Подарков (уже были добавлены ранее)
def get_deposit_ton_keyboard():
    keyboard = [
        [
            InlineKeyboardButton("🔙 Назад", callback_data='deposit'),
        ]
    ]
    return InlineKeyboardMarkup(keyboard)

def get_deposit_gifts_keyboard():
    keyboard = [
        [
            InlineKeyboardButton("🔙 Назад", callback_data='deposit'),
        ]
    ]
    return InlineKeyboardMarkup(keyboard)