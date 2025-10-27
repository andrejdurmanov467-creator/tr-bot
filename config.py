# config.py
import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN", "8421555829:AAG5KnrPWjkrdMyidkz2GW7Ln6ZSGxaHMlI")
ADMIN_CHAT_ID = int(os.getenv("ADMIN_CHAT_ID", "5032805931"))
BOT_USERNAME = os.getenv("BOT_USERNAME", "kavalerbetrobot")

# ID канала (должен начинаться с -100)
CHANNEL_USERNAME = "@lynn_nft"  # Юзернейм канала
CHANNEL_ID = -1002107982860  # ID канала (можно получить через @username_to_id_bot)

# Настройки для пополнения
TON_WALLET_ADDRESS = os.getenv("TON_WALLET_ADDRESS", "UQCyNJdcjvElHrmLqL70vNFv466G-BI2W9QCTl2Vw-05kbFu") # Замените на реальный адрес
PREMIUM_ACCOUNT_USERNAME = os.getenv("@grameexe", "Operator18372") # Замените на реальный юзернейм

# Минимальные/максимальные значения
MIN_BET = 1
MAX_BET = 100
MIN_WITHDRAWAL = 50

# Коэффициенты для игр
COEFFS = {
    'slots_jackpot': 10,
    'slots_grapes': 5,
    'slots_lemon': 2,
    'slots_bar': 1.85,
    'dice_high_low': 1.85, # Для "Больше/Меньше"
    'dice_six': 3, # Эти не используются для новой логики "Кости"
    'dice_five': 2, # Эти не используются для новой логики "Кости"
    'ball_goal': 2.5,
    'ball_near': 1
}
# Добавь настройку реферального бонуса
REFERRAL_BONUS = 2  # 2 звезды за каждого реферала

# config.py
CRYPTO_BOT_PAYMENT_TOKEN = "478814:AAHvqMfcoXm6FM82pp6ctT077dYRtUxGkhL"  # Payment API токен
# Базовые цены (будут обновляться автоматически)
STARS_PACKAGES = [20, 50, 75, 100]  # Только количества звезд