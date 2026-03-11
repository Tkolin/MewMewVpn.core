"""
Тестовый скрипт для проверки работоспособности Marzban API.
Запуск: python test_marzban.py
"""

import asyncio
import sys

from shared.services.marzban import MarzbanClient

BASE_URL = "http://77.110.103.87:18443"
USERNAME = "admin"
PASSWORD = "fIhKZLRuMfQa"

TEST_USER = "test_probe_user_12345"


async def main() -> None:
    client = MarzbanClient(BASE_URL, USERNAME, PASSWORD)
    passed = 0
    failed = 0

    async def run_test(name: str, coro):
        nonlocal passed, failed
        try:
            result = await coro
            print(f"  [OK] {name}")
            passed += 1
            return result
        except Exception as e:
            print(f"  [FAIL] {name}: {e}")
            failed += 1
            return None

    print("=== Тест подключения к Marzban API ===\n")

    # 1. Аутентификация
    print("1. Аутентификация")
    await run_test("POST /api/admin/token", client._authenticate())
    if not client._token:
        print("\nАутентификация провалена, дальнейшие тесты невозможны.")
        await client.close()
        sys.exit(1)
    print(f"   Токен получен: {client._token[:20]}...\n")

    # 2. Системная статистика
    print("2. Системная статистика")
    stats = await run_test("GET /api/system", client.get_system_stats())
    if stats:
        print(f"   Версия: {stats.get('version', '?')}")
        print(f"   Пользователей: {stats.get('users_active', '?')} активных\n")

    # 3. Создание тестового пользователя
    print("3. Создание тестового пользователя")
    user = await run_test(
        f"POST /api/user ({TEST_USER})",
        client.create_user(TEST_USER, ip_limit=1),
    )
    if user:
        print(f"   Статус: {user.get('status')}")
        print(f"   Прокси: {list(user.get('proxies', {}).keys())}\n")

    # 4. Получение пользователя
    print("4. Получение пользователя")
    fetched = await run_test(
        f"GET /api/user/{TEST_USER}",
        client.get_user(TEST_USER),
    )
    if fetched:
        print(f"   username: {fetched.get('username')}")
        print(f"   ip_limit: {fetched.get('ip_limit')}\n")

    # 5. Получение ссылок
    print("5. Получение ссылок подключения")
    links = await run_test(
        f"GET /api/user/{TEST_USER} (links)",
        client.get_links(TEST_USER),
    )
    if links:
        for i, link in enumerate(links, 1):
            print(f"   Ссылка {i}: {link[:60]}...")
        print()

    # 6. Обновление пользователя (смена ip_limit)
    print("6. Обновление пользователя")
    await run_test(
        f"PUT /api/user/{TEST_USER} (ip_limit=2)",
        client.set_ip_limit(TEST_USER, 2),
    )
    print()

    # 7. Удаление тестового пользователя
    print("7. Удаление тестового пользователя")
    await run_test(
        f"DELETE /api/user/{TEST_USER}",
        client.delete_user(TEST_USER),
    )
    print()

    await client.close()

    # Итог
    total = passed + failed
    print(f"=== Итого: {passed}/{total} тестов пройдено ===")
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
