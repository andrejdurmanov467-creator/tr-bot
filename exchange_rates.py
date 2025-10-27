# exchange_rates.py
import logging
import aiohttp
import asyncio
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


class ExchangeRates:
    def __init__(self):
        self.usdt_to_stars_base = 0.0188  # 1 звезда = $0.0188 (100 ⭐ = $1.88)
        self.last_update = None
        self.current_rate = 1.0  # USDT к USD (обычно ~1.0)
        self.cache_duration = timedelta(hours=2)  # Обновлять каждые 2 часа

    async def get_usdt_rate(self) -> float:
        """Получает актуальный курс USDT/USD"""
        # Если кэш еще актуален, используем его
        if (self.last_update and
                datetime.now() - self.last_update < self.cache_duration):
            return self.current_rate

        try:
            # Используем Binance API для получения курса
            url = "https://api.binance.com/api/v3/ticker/price?symbol=USDTUSDC"

            async with aiohttp.ClientSession() as session:
                async with session.get(url, timeout=10) as response:
                    if response.status == 200:
                        data = await response.json()
                        rate = float(data['price'])

                        # Обновляем кэш
                        self.current_rate = rate
                        self.last_update = datetime.now()

                        logger.info(f"Обновлен курс USDT: {rate}")
                        return rate
                    else:
                        logger.warning("Не удалось получить курс, используем кэш")
                        return self.current_rate

        except Exception as e:
            logger.error(f"Ошибка получения курса: {e}, используем кэш: {self.current_rate}")
            return self.current_rate

    async def calculate_stars_price(self, stars_amount: int) -> float:
        """Рассчитывает стоимость пакета в USDT"""
        usdt_rate = await self.get_usdt_rate()
        base_price = stars_amount * self.usdt_to_stars_base
        # Корректируем цену по текущему курсу
        adjusted_price = base_price / usdt_rate
        return round(adjusted_price, 2)


# Создаем глобальный экземпляр
exchange_rates = ExchangeRates()


async def get_stars_packages() -> dict:
    """Возвращает актуальные цены пакетов"""
    packages = {20: None, 50: None, 75: None, 100: None}

    for stars in packages.keys():
        price = await exchange_rates.calculate_stars_price(stars)
        packages[stars] = price

    return packages


async def force_update_rates():
    """Принудительное обновление курсов"""
    await exchange_rates.get_usdt_rate()

    async def get_usdt_rate_with_fallback(self):
        try:
            # Пробуем Binance
            return await self.get_binance_rate()
        except:
            try:
                # Пробуем CoinGecko
                return await self.get_coingecko_rate()
            except:
                # Пробуем Kraken
                return await self.get_kraken_rate()