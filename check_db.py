# check_db.py
import asyncio
import database


async def main():
    print("🔍 Проверяем структуру базы данных...")

    # Проверим какие таблицы есть
    async with database.aiosqlite.connect(database.DB_NAME) as db:
        cursor = await db.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = await cursor.fetchall()
        print("📊 Таблицы в базе:")
        for table in tables:
            print(f"  - {table[0]}")

    # Проверим структуру deposit_requests
    await database.debug_deposit_requests_table()

    # Проверим есть ли запросы
    async with database.aiosqlite.connect(database.DB_NAME) as db:
        cursor = await db.execute("SELECT COUNT(*) FROM deposit_requests")
        count = await cursor.fetchone()
        print(f"📊 Всего запросов в базе: {count[0]}")

        # Покажем последние 3 запроса
        cursor = await db.execute("SELECT * FROM deposit_requests ORDER BY id DESC LIMIT 3")
        requests = await cursor.fetchall()
        print("📝 Последние запросы:")
        for req in requests:
            print(f"  ID: {req[0]}, User: {req[1]}, Amount: {req[3]}, Status: {req[6]}")


if __name__ == "__main__":
    asyncio.run(main())