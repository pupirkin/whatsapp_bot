import time
import datetime
import random
import config
import db
import telegram
from w_bot import WhatsAppBot


def is_working_time():
    now = datetime.datetime.now()
    if now.weekday() in config.DAYS_OFF:
        return False
    return config.WORKING_HOURS[0] <= now.hour < config.WORKING_HOURS[1]


def main():
    session_index = 0
    daily_counter = 0
    current_session = config.SESSIONS[session_index]
    bot = WhatsAppBot(current_session)

    print(f"Запуск. Сессия: {current_session}")
    telegram.send_tg_msg(f"Рассылка запущена. Сессия: {current_session}")

    while True:
        if not is_working_time():
            print("Нерабочее время. Спим 10 минут...")
            time.sleep(600)
            continue

        if daily_counter >= config.LIMIT_PER_DAY_PER_SESSION:
            print("Лимит сессии исчерпан. Переключаем...")
            # Логика смены сессии или завершения дня
            session_index = (session_index + 1) % len(config.SESSIONS)
            # Тут можно перезапустить бота с новой сессией
            # ...
            daily_counter = 0

        shop = db.get_next_shop(config.DB_FILE)
        if not shop:
            print("Нет номеров для рассылки.")
            time.sleep(300)
            continue

        shop_id, phone, link, name = shop
        target_phone = db.clean_phone(phone)  # Добавьте логику извлечения из ссылки если надо

        if not target_phone:
            db.update_shop_status(config.DB_FILE, shop_id, -1)
            continue

        print(f"[{daily_counter + 1}] Отправка {name} ({target_phone})...")

        msg = random.choice(config.MESSAGES)
        res = bot.send_message(target_phone, msg, config.ATTACHMENTS)

        if res == "SUCCESS":
            db.update_shop_status(config.DB_FILE, shop_id, 2)
            daily_counter += 1
            telegram.send_tg_msg(
                f"✅ Отправлено: <b>{name}</b> ({target_phone})\nСессия: {current_session} [{daily_counter}/{config.LIMIT_PER_DAY_PER_SESSION}]")
        elif res == "INVALID_NUMBER":
            db.update_shop_status(config.DB_FILE, shop_id, -1)
            print("Номера нет в WhatsApp")
        else:
            # Проверяем на бан
            if bot.check_ban():
                telegram.send_tg_msg(f"⚠️ СЕССИЯ ЗАБАНЕНА: {current_session}")
                # Переключение на следующую сессию
                bot.driver.quit()
                session_index = (session_index + 1) % len(config.SESSIONS)
                current_session = config.SESSIONS[session_index]
                bot = WhatsAppBot(current_session)
                continue

            db.update_shop_status(config.DB_FILE, shop_id, -1)

        # Рандомная задержка для имитации человека
        wait_time = random.randint(config.DELAY_MIN, config.DELAY_MAX)
        print(f"Ждем {wait_time} сек...")
        time.sleep(wait_time)


if __name__ == "__main__":
    main()