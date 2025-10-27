# database.py
import aiosqlite
import logging

logger = logging.getLogger(__name__)

DB_NAME = "game_bot.db"


async def init_db():
    """Инициализирует базу данных и создаёт таблицы."""
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute('''
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                balance REAL DEFAULT 0,
                total_deposited REAL DEFAULT 0,
                total_won REAL DEFAULT 0,
                total_withdrawn REAL DEFAULT 0,
                referrer_id INTEGER,
                referred_count INTEGER DEFAULT 0
            )
        ''')
        # Создание таблицы промокодов
        await db.execute('''
            CREATE TABLE IF NOT EXISTS promo_codes (
                code TEXT PRIMARY KEY,
                amount REAL NOT NULL,
                uses_left INTEGER NOT NULL
            )
        ''')

        # Создание таблицы использованных промокодов
        await db.execute('''
            CREATE TABLE IF NOT EXISTS used_promo_codes (
                user_id INTEGER,
                promo_code TEXT,
                used_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (user_id, promo_code)
            )
        ''')
        await db.commit()
        logger.info("База данных инициализирована.")


async def user_exists(user_id: int) -> bool:
    """Проверяет существует ли пользователь"""
    async with aiosqlite.connect(DB_NAME) as db:
        cursor = await db.execute("SELECT 1 FROM users WHERE user_id = ?", (user_id,))
        return await cursor.fetchone() is not None


# В функции add_user_if_not_exists замени на это:
async def add_user_if_not_exists(user_id: int, username: str = None, referrer_id: int = None):
    """Добавляет пользователя в базу данных, если его ещё нет."""
    async with aiosqlite.connect(DB_NAME) as db:
        cursor = await db.execute("SELECT 1 FROM users WHERE user_id = ?", (user_id,))
        existing_user = await cursor.fetchone()

        if not existing_user:
            await db.execute(
                "INSERT INTO users (user_id, username, referrer_id) VALUES (?, ?, ?)",
                (user_id, username, referrer_id)
            )

            # Если есть реферер, увеличиваем счетчик рефералов
            if referrer_id:
                await db.execute(
                    "UPDATE users SET referred_count = referred_count + 1 WHERE user_id = ?",
                    (referrer_id,)
                )

            await db.commit()
            logger.info(f"Пользователь {user_id} добавлен в базу. Реферер: {referrer_id}")

            # Начисляем бонус рефереру после коммита
            if referrer_id:
                try:
                    await add_referral_bonus(referrer_id)
                    logger.info(f"Реферальный бонус начислен пользователю {referrer_id}")
                except Exception as e:
                    logger.error(f"Ошибка при начислении реферального бонуса: {e}")
        else:
            logger.info(f"Пользователь {user_id} уже существует в базе")

async def get_user_balance(user_id: int) -> float:
    """Получает баланс пользователя."""
    async with aiosqlite.connect(DB_NAME) as db:
        cursor = await db.execute("SELECT balance FROM users WHERE user_id = ?", (user_id,))
        row = await cursor.fetchone()
        return row[0] if row else 0


async def update_user_balance(user_id: int, amount: float, relative: bool = True) -> float:
    """Обновляет баланс пользователя. relative=True - изменить на amount, False - установить amount."""
    async with aiosqlite.connect(DB_NAME) as db:
        if relative:
            await db.execute(
                "UPDATE users SET balance = balance + ? WHERE user_id = ?",
                (amount, user_id)
            )
        else:
            await db.execute(
                "UPDATE users SET balance = ? WHERE user_id = ?",
                (amount, user_id)
            )
        await db.commit()

        # Возвращаем новый баланс
        return await get_user_balance(user_id)


async def update_user_stats(user_id: int, bet: float, win_amount: float):
    """Обновляет статистику пользователя."""
    async with aiosqlite.connect(DB_NAME) as db:
        if win_amount > 0:
            await db.execute(
                "UPDATE users SET total_won = total_won + ? WHERE user_id = ?",
                (win_amount, user_id)
            )
        # Всегда обновляем total_deposited (ставки)
        await db.execute(
            "UPDATE users SET total_deposited = total_deposited + ? WHERE user_id = ?",
            (bet, user_id)
        )
        await db.commit()


async def get_top_users(limit: int = 10) -> list:
    """Получает список топ-пользователей по балансу."""
    async with aiosqlite.connect(DB_NAME) as db:
        cursor = await db.execute(
            "SELECT user_id, username, balance FROM users ORDER BY balance DESC LIMIT ?",
            (limit,)
        )
        rows = await cursor.fetchall()
        # Возвращаем список словарей
        return [{"user_id": row[0], "username": row[1], "balance": row[2]} for row in rows]


async def get_user_profile(user_id: int) -> dict:
    """Получает полный профиль пользователя."""
    async with aiosqlite.connect(DB_NAME) as db:
        cursor = await db.execute(
            "SELECT user_id, username, balance, total_deposited, total_won, total_withdrawn, referred_count FROM users WHERE user_id = ?",
            (user_id,)
        )
        row = await cursor.fetchone()
        if row:
            return {
                "user_id": row[0],
                "username": row[1],
                "balance": row[2],
                "total_deposited": row[3],
                "total_won": row[4],
                "total_withdrawn": row[5],
                "referred_count": row[6]
            }
        return None


async def add_stars_to_user(user_id: int, stars: float):
    """Добавляет звёзды пользователю (для пополнения)."""
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute(
            "UPDATE users SET balance = balance + ?, total_deposited = total_deposited + ? WHERE user_id = ?",
            (stars, stars, user_id)
        )
        await db.commit()
        logger.info(f"Добавлено {stars} звёзд пользователю {user_id}.")


async def subtract_stars_from_user(user_id: int, stars: float):
    """Вычитает звёзды у пользователя (для вывода)."""
    # Проверка баланса должна быть до вызова этой функции
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute(
            "UPDATE users SET balance = balance - ?, total_withdrawn = total_withdrawn + ? WHERE user_id = ?",
            (stars, stars, user_id)
        )
        await db.commit()
        logger.info(f"Вычтено {stars} звёзд у пользователя {user_id}.")


async def set_user_balance(user_id: int, balance: float) -> None:
    """Установить точный баланс пользователя"""
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute(
            "UPDATE users SET balance = ? WHERE user_id = ?",
            (balance, user_id)
        )
        await db.commit()


async def get_server_stats() -> dict:
    """Получить статистику сервера"""
    async with aiosqlite.connect(DB_NAME) as db:
        # Общее количество пользователей
        cursor = await db.execute("SELECT COUNT(*) FROM users")
        total_users = (await cursor.fetchone())[0]

        # Общий баланс
        cursor = await db.execute("SELECT SUM(balance) FROM users")
        total_balance = (await cursor.fetchone())[0] or 0

        # Максимальный баланс
        cursor = await db.execute("SELECT MAX(balance) FROM users")
        max_balance = (await cursor.fetchone())[0] or 0

        # Количество игр (если есть таблица игр)
        total_games = 0
        try:
            cursor = await db.execute("SELECT COUNT(*) FROM games")
            total_games = (await cursor.fetchone())[0]
        except:
            pass

        return {
            'total_users': total_users,
            'total_balance': total_balance,
            'total_games': total_games,
            'max_balance': max_balance
        }


async def add_referral_bonus(referrer_id: int, bonus_amount: float = 2.0) -> None:
    """Добавляет бонус рефереру за приглашенного пользователя"""
    try:
        # Сначала проверяем, существует ли реферер
        if not await user_exists(referrer_id):
            logger.error(f"Реферер {referrer_id} не существует")
            return

        async with aiosqlite.connect(DB_NAME) as db:
            await db.execute(
                "UPDATE users SET balance = balance + ?, total_deposited = total_deposited + ? WHERE user_id = ?",
                (bonus_amount, bonus_amount, referrer_id)
            )
            await db.commit()
            logger.info(f"Начислен реферальный бонус {bonus_amount} ⭐ пользователю {referrer_id}")
    except Exception as e:
        logger.error(f"Ошибка при начислении реферального бонуса пользователю {referrer_id}: {e}")
        raise

async def create_promo_code(code: str, amount: float, uses_left: int = 1) -> None:
    """Создает промокод"""
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute(
            "INSERT OR REPLACE INTO promo_codes (code, amount, uses_left) VALUES (?, ?, ?)",
            (code, amount, uses_left)
        )
        await db.commit()
        logger.info(f"Создан промокод: {code} - {amount} ⭐, использований: {uses_left}")


async def use_promo_code(user_id: int, code: str) -> tuple:
    """Использует промокод и возвращает (успех, сумма_бонуса, сообщение)"""
    async with aiosqlite.connect(DB_NAME) as db:
        # Проверяем, использовал ли уже пользователь этот промокод
        cursor = await db.execute(
            "SELECT 1 FROM used_promo_codes WHERE user_id = ? AND promo_code = ?",
            (user_id, code)
        )
        if await cursor.fetchone():
            return False, 0, "❌ Вы уже использовали этот промокод!"

        # Проверяем существование промокода
        cursor = await db.execute(
            "SELECT amount, uses_left FROM promo_codes WHERE code = ?",
            (code,)
        )
        promo_data = await cursor.fetchone()

        if not promo_data:
            return False, 0, "❌ Промокод не найден!"

        amount, uses_left = promo_data

        if uses_left <= 0:
            return False, 0, "❌ Промокод уже использован!"

        # Обновляем баланс пользователя
        await db.execute(
            "UPDATE users SET balance = balance + ?, total_deposited = total_deposited + ? WHERE user_id = ?",
            (amount, amount, user_id)
        )

        # Уменьшаем количество использований промокода
        await db.execute(
            "UPDATE promo_codes SET uses_left = uses_left - 1 WHERE code = ?",
            (code,)
        )

        # Добавляем запись об использовании
        await db.execute(
            "INSERT INTO used_promo_codes (user_id, promo_code) VALUES (?, ?)",
            (user_id, code)
        )

        await db.commit()
        logger.info(f"Пользователь {user_id} использовал промокод {code} и получил {amount} ⭐")
        return True, amount, f"✅ Промокод активирован! Вы получили {amount} ⭐"


async def get_promo_codes() -> list:
    """Получает все промокоды (для админки)"""
    async with aiosqlite.connect(DB_NAME) as db:
        cursor = await db.execute("SELECT code, amount, uses_left FROM promo_codes")
        return await cursor.fetchall()

    # database.py - добавь эти функции


async def create_deposit_request(user_id: int, username: str, payment_method: str, amount: int = 0, screenshot_file_id: str = None) -> int:
    """Создает запрос на пополнение"""
    async with aiosqlite.connect(DB_NAME) as db:
        cursor = await db.execute(
            "INSERT INTO deposit_requests (user_id, username, amount, payment_method, screenshot_file_id) VALUES (?, ?, ?, ?, ?)",
            (user_id, username, amount, payment_method, screenshot_file_id)
        )
        await db.commit()
        request_id = cursor.lastrowid
        logger.info(f"Создан запрос на пополнение #{request_id} от пользователя {user_id}")
        return request_id


async def get_deposit_request(request_id: int):
    """Получает информацию о запросе на пополнение"""
    async with aiosqlite.connect(DB_NAME) as db:
        cursor = await db.execute(
            "SELECT * FROM deposit_requests WHERE id = ?",
            (request_id,)
        )
        return await cursor.fetchone()


async def update_deposit_request_status(request_id: int, status: str):
    """Обновляет статус запроса на пополнение"""
    async with aiosqlite.connect(DB_NAME) as db:
        # В нашей таблице нет колонки status, поэтому просто логируем
        logger.info(f"Запрос #{request_id} получил статус: {status}")
        # Можно добавить колонку status позже


async def get_pending_deposit_requests():
    """Получает все pending запросы"""
    async with aiosqlite.connect(DB_NAME) as db:
        cursor = await db.execute(
            "SELECT * FROM deposit_requests WHERE status = 'pending' ORDER BY created_at DESC"
        )
        return await cursor.fetchall()

    # database.py - добавь эту функцию в конец файла

async def debug_deposit_requests_table():
        """Показывает структуру таблицы deposit_requests"""
        async with aiosqlite.connect(DB_NAME) as db:
            # Проверяем структуру таблицы
            cursor = await db.execute("PRAGMA table_info(deposit_requests)")
            columns = await cursor.fetchall()
            print("🔍 Структура таблицы deposit_requests:")
            for col in columns:
                print(f"  {col[1]} ({col[2]})")

            # Покажем несколько записей
            cursor = await db.execute("SELECT * FROM deposit_requests LIMIT 5")
            records = await cursor.fetchall()
            print("📝 Примеры записей:")
            for record in records:
                print(f"  {record}")
