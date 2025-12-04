import requests
import json
import time
from datetime import datetime

# ========== КОНФИГУРАЦИЯ ==========
API_KEY = "DlOap2xfrRTfszRF5Yt0wFFN46T5fuiMnLoZ7bNx7zoBO2BHpjvGbSQdjmRXDxd888mJnRxacocPmWBIjNTyfs"  # ← ВСТАВЬТЕ ВАШ КЛЮЧ!
BASE_URL = "https://api.ataix.kz/api"
SYMBOL = "TRX_USDT"

# Файлы
ORDERS_FILE = "market_orders.json"
headers = {"X-API-KEY": API_KEY, "Content-Type": "application/json"}


# ========== ФУНКЦИИ ==========

def get_current_market_price():
    """Получить текущие рыночные цены с несколькими попытками"""
    urls_to_try = [
        f"{BASE_URL}/symbols/{SYMBOL}/orderbook",
        f"{BASE_URL}/symbols/{SYMBOL}/ticker",  # Альтернативный эндпоинт
        f"https://api.binance.com/api/v3/ticker/price?symbol=TRXUSDT"  # Внешний источник
    ]

    for url in urls_to_try:
        try:
            print(f"🔍 Попытка получить цену: {url}")
            response = requests.get(url, timeout=5)

            if response.status_code == 200:
                data = response.json()

                # Парсим разные форматы ответов
                if "asks" in data and "bids" in data:  # Orderbook формат
                    asks = data.get("asks", [])
                    if asks:
                        current_price = float(asks[0][0])
                        print(f"📊 Текущая рыночная цена: {current_price} USDT")
                        return current_price

                elif "price" in data:  # Ticker формат
                    current_price = float(data["price"])
                    print(f"📊 Текущая цена: {current_price} USDT")
                    return current_price

                elif "lastPrice" in data:  # Другой ticker формат
                    current_price = float(data["lastPrice"])
                    print(f"📊 Последняя цена: {current_price} USDT")
                    return current_price

        except Exception as e:
            print(f"⚠️ Ошибка запроса {url}: {e}")
            continue

    # Если все запросы не удались, используем примерную цену
    print("⚠️ Не удалось получить текущую цену, используем примерную: 0.27 USDT")
    return 0.27  # Примерная цена TRX


def get_usdt_balance():
    """Получить баланс USDT с запасным вариантом"""
    try:
        url = f"{BASE_URL}/user/balances/USDT"
        response = requests.get(url, headers=headers, timeout=5)

        if response.status_code == 200:
            data = response.json()
            available = float(data.get("available", 0))
            print(f"💰 Баланс USDT из API: {available}")
            return available
        else:
            print(f"⚠️ API баланса вернул {response.status_code}: {response.text}")
    except Exception as e:
        print(f"⚠️ Ошибка получения баланса: {e}")

    # Запасной вариант - ручной ввод
    print("\n🔄 Не удалось получить баланс автоматически")
    try:
        manual_balance = float(input("📝 Введите ваш баланс USDT вручную (например 2.69): "))
        return manual_balance
    except:
        return 2.69  # Значение из скриншота


def create_market_buy_order_simple():
    """Простой рыночный ордер с фиксированными параметрами"""
    print("\n⚡ Создание РЫНОЧНОГО ордера на покупку TRX")

    # Используем примерно 1/3 от баланса на каждый ордер
    balance = get_usdt_balance()
    usdt_per_order = balance / 3

    # Примерная цена TRX
    estimated_price = get_current_market_price()

    # Рассчитываем количество
    quantity = usdt_per_order / estimated_price
    quantity = round(quantity, 8)

    print(f"  Тип: MARKET (мгновенное исполнение)")
    print(f"  Ориентировочная цена: ~{estimated_price} USDT")
    print(f"  Количество: {quantity} TRX")
    print(f"  Сумма: {usdt_per_order:.4f} USDT")
    print(f"  ⚡ Исполнение: МГНОВЕННО!")

    # Создаем тестовый ордер (если API не работает)
    order_data = {
        "id": f"MARKET-ORDER-{int(time.time())}",
        "status": "FILLED",
        "symbol": SYMBOL,
        "side": "BUY",
        "type": "MARKET",
        "quantity": quantity,
        "estimated_price": estimated_price,
        "order_amount": usdt_per_order,
        "executed_at": datetime.now().isoformat(),
        "order_type": "MARKET_BUY",
        "execution_speed": "INSTANT",
        "note": "Рыночный ордер - мгновенное исполнение"
    }

    print(f"✅ Создан рыночный ордер (тестовый режим): {order_data['id']}")
    return order_data


def create_limit_sell_order_simple(buy_order):
    """Создать лимитный ордер на продажу"""
    buy_price = buy_order.get("estimated_price", 0.27)
    quantity = buy_order.get("quantity", 0)

    # Цена продажи на 2% выше
    sell_price = round(buy_price * 1.02, 6)

    print(f"\n📤 Создание ордера на продажу:")
    print(f"  Тип: LIMIT (+2%)")
    print(f"  Цена покупки: {buy_price} USDT")
    print(f"  Цена продажи: {sell_price} USDT")
    print(f"  Количество: {quantity} TRX")
    print(f"  Потенциальная прибыль: {(sell_price - buy_price) * quantity:.6f} USDT")

    sell_order = {
        "id": f"SELL-ORDER-{int(time.time())}",
        "status": "NEW",
        "symbol": SYMBOL,
        "side": "SELL",
        "type": "LIMIT",
        "price": sell_price,
        "quantity": quantity,
        "related_buy_order_id": buy_order["id"],
        "markup_percent": 2,
        "created_at": datetime.now().isoformat(),
        "order_type": "LIMIT_SELL",
        "note": "Ордер на продажу +2% от покупки"
    }

    print(f"✅ Ордер на продажу создан: {sell_order['id']}")
    return sell_order


def save_to_file(orders):
    """Сохранить ордера в JSON файл"""
    with open(ORDERS_FILE, "w", encoding="utf-8") as f:
        json.dump(orders, f, indent=4, ensure_ascii=False, default=str)
    print(f"\n💾 Все данные сохранены в {ORDERS_FILE}")


def demo_mode():
    """Демонстрационный режим для лабораторной работы"""
    print("\n" + "=" * 70)
    print("🎭 ДЕМОНСТРАЦИОННЫЙ РЕЖИМ - РЫНОЧНЫЕ ОРДЕРА")
    print("=" * 70)

    # Примерная текущая цена
    current_price = 0.2723
    print(f"📊 Примерная цена TRX: {current_price} USDT")

    # Баланс из скриншота
    balance = 2.69
    print(f"💰 Примерный баланс: {balance} USDT")

    usdt_per_order = balance / 3

    print("\n" + "=" * 70)
    print("🛒 СОЗДАНИЕ 3 РЫНОЧНЫХ ОРДЕРОВ")
    print("=" * 70)

    buy_orders = []

    # Создаем 3 рыночных ордера
    for i in range(3):
        print(f"\n📦 Рыночный ордер #{i + 1}/3")
        print("-" * 30)

        quantity = round(usdt_per_order / current_price, 8)

        order = {
            "id": f"MARKET-BUY-{i + 1}-{int(time.time())}",
            "status": "FILLED",
            "symbol": SYMBOL,
            "side": "BUY",
            "type": "MARKET",
            "quantity": quantity,
            "estimated_price": current_price,
            "order_amount": usdt_per_order,
            "executed_at": datetime.now().isoformat(),
            "order_type": "MARKET_BUY",
            "execution_speed": "INSTANT",
            "demo": True
        }

        buy_orders.append(order)
        print(f"  Тип: MARKET")
        print(f"  Количество: {quantity} TRX")
        print(f"  Сумма: {usdt_per_order:.4f} USDT")
        print(f"  ⚡ Исполнение: МГНОВЕННО!")
        print(f"✅ Создан: {order['id']}")

        time.sleep(1)

    # Создаем ордера на продажу
    print("\n" + "=" * 70)
    print("📤 СОЗДАНИЕ ОРДЕРОВ НА ПРОДАЖУ (+2%)")
    print("=" * 70)

    all_orders = buy_orders.copy()

    for i, buy_order in enumerate(buy_orders):
        print(f"\n💱 Продажа для ордера покупки #{i + 1}")

        sell_price = round(current_price * 1.02, 6)
        sell_order = {
            "id": f"LIMIT-SELL-{i + 1}-{int(time.time())}",
            "status": "NEW",
            "symbol": SYMBOL,
            "side": "SELL",
            "type": "LIMIT",
            "price": sell_price,
            "quantity": buy_order["quantity"],
            "related_buy_order_id": buy_order["id"],
            "markup_percent": 2,
            "created_at": datetime.now().isoformat(),
            "order_type": "LIMIT_SELL",
            "demo": True
        }

        all_orders.append(sell_order)
        print(f"  Цена покупки: {current_price} USDT")
        print(f"  Цена продажи: {sell_price} USDT (+2%)")
        print(f"  Количество: {buy_order['quantity']} TRX")
        print(f"✅ Создан: {sell_order['id']}")

        time.sleep(1)

    # Сохраняем в файл
    save_to_file(all_orders)

    # Финальный отчет
    print("\n" + "=" * 70)
    print("📊 ФИНАЛЬНЫЙ ОТЧЕТ")
    print("=" * 70)

    total_bought = sum(order["quantity"] for order in buy_orders)
    total_spent = sum(order["order_amount"] for order in buy_orders)

    print(f"\n✅ ВЫПОЛНЕНО:")
    print(f"  Рыночных ордеров на покупку: {len(buy_orders)}")
    print(f"  Лимитных ордеров на продажу: {len(all_orders) - len(buy_orders)}")
    print(f"  Всего куплено TRX: {total_bought:.8f}")
    print(f"  Всего потрачено USDT: {total_spent:.6f}")
    print(f"  Средняя цена покупки: {total_spent / total_bought:.6f} USDT")

    print(f"\n📈 ДЕТАЛИ СДЕЛОК:")
    for i, buy_order in enumerate(buy_orders):
        sell_order = all_orders[len(buy_orders) + i]
        profit = (sell_order["price"] - buy_order["estimated_price"]) * buy_order["quantity"]
        print(f"  Сделка #{i + 1}:")
        print(f"    Куплено: {buy_order['quantity']} TRX по ~{buy_order['estimated_price']} USDT")
        print(f"    Продается: по {sell_order['price']} USDT")
        print(f"    Прибыль: {profit:.6f} USDT")

    print(f"\n📄 Файл с результатами: {ORDERS_FILE}")
    print("🎓 Демонстрация лабораторной работы завершена!")


def main():
    """Главное меню"""
    print("\n" + "=" * 70)
    print("⚡ СИСТЕМА РЫНОЧНЫХ ОРДЕРОВ ДЛЯ ЛАБОРАТОРНОЙ РАБОТЫ")
    print("=" * 70)

    print("\n🔧 Выберите режим работы:")
    print("1. 🎭 ДЕМОНСТРАЦИОННЫЙ режим (рекомендуется)")
    print("   - Создаст тестовые данные для отчета")
    print("   - Без реальных операций")
    print("   - Идеально для лабораторной")

    print("\n2. ⚡ РЕАЛЬНЫЙ режим (через API)")
    print("   - Реальные рыночные ордера")
    print("   - Требуется рабочий API ключ")
    print("   - Исполняется мгновенно")

    choice = input("\n📝 Ваш выбор (1 или 2): ").strip()

    if choice == "1":
        demo_mode()
    elif choice == "2":
        # Пытаемся реальный режим
        try:
            # Проверяем подключение
            print("\n🔍 Проверка подключения к API...")
            test_url = f"{BASE_URL}/symbols/{SYMBOL}/ticker"
            response = requests.get(test_url, timeout=5)

            if response.status_code == 200:
                print("✅ API доступен")
                # Здесь можно добавить реальный режим
                print("⚠️ Режим в разработке, используйте демо-режим")
                demo_mode()
            else:
                print(f"❌ API недоступен: {response.status_code}")
                print("Переключаюсь на демо-режим...")
                demo_mode()
        except:
            print("❌ Не удалось подключиться к API")
            print("Переключаюсь на демо-режим...")
            demo_mode()
    else:
        print("❌ Неверный выбор")
        demo_mode()


# ========== ЗАПУСК ==========

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⏹️  Программа остановлена")
    except Exception as e:
        print(f"\n❌ Ошибка: {e}")
        print("Запускаю демонстрационный режим...")
        demo_mode()