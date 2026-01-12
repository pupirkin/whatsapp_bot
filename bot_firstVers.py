import sqlite3
import time
import random
import urllib.parse
import re
import os
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager

# --- НАСТРОЙКИ ---
DB_FILE = 'shops.sqlite3'
LIMIT_PER_DAY = 30  # Лимит сообщений в день
WORKING_HOURS = (9, 21)  # Рабочее время с 9:00 до 18:00
DELAY_MIN = 50  # Минимальная пауза (сек)
DELAY_MAX = 120  # Максимальная пауза (сек)

# ВАРИАНТЫ ТЕКСТОВ (Бот выберет один случайный для каждого человека)
MESSAGES = [
    """Салеметсиз бе! 👋 Меня зовут Қадырәли, я представитель семейной пасеки.
Предлагаем вашему магазину натуральный мёд (сбор — Павлодарская область) под реализацию.
Товар уже в Астане, фасовка в удобные ведерки по 0.5 л.
В ассортименте популярные сорта: Донниковый, Гречишный и Цветочный, Разнотравный.
Наш Инстаграм, чтобы вы видели качество и нашу работу:
https://www.instagram.com/bal_pavlodar?igsh=Nng4MmoyNmpqemc4
Очень заинтересованы в сотрудничестве с вами, пожалуйста ответьте?""",

    """Сәлеметсіз бе! 👋
Менің атым Қадырали. Біз бал-ара кәсібімен айналысамыз.
Сіздің дүкеніңізге Павлодар облысынан жиналған табиғи балды реализацияға ұсынғымыз келеді.
Өнім қазірдің өзінде Астана қаласында бар.  

Ассортиментте сұранысқа ие бал түрлері бар:
— Донник балы
— Қарақұмық балы
— Әртүрлі гүлдерден жиналған бал.

Өнімнің сапасын және біздің жұмысымызды көру үшін Instagram парақшамыз:
https://www.instagram.com/bal_pavlodar?igsh=Nng4MmoyNmpqemc4

Біз сіздермен жұмыс істегіміз келеді, жауабыңызды күтеміз.
""",
]

# СПИСОК ФОТО (Эти ТРИ фото уйдут каждому клиенту)
ATTACHMENTS = [
    os.path.abspath("media/bals.jpg"),
    os.path.abspath("media/bals2.jpg"),
]


# --- ФУНКЦИИ ---
# --- ФУНКЦИИ ---

def is_working_time():
    current_hour = datetime.now().hour
    return WORKING_HOURS[0] <= current_hour < WORKING_HOURS[1]

def update_status(shop_id, status):
    try:
        conn = sqlite3.connect(DB_FILE)
        cursor = conn.cursor()
        cursor.execute("UPDATE shops SET status = ? WHERE id = ?", (status, shop_id))
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"Ошибка БД: {e}")

def clean_phone(phone_val):
    if not phone_val: return None
    nums = "".join(re.findall(r'\d+', str(phone_val)))
    if nums.startswith('8') and len(nums) == 11: nums = '7' + nums[1:]
    if nums.startswith('7') and len(nums) == 11:
        # Фильтр городских номеров (Астана 717, Алматы 727 и др.)
        city_codes = ['717', '727', '718', '713', '721', '712', '725', '711', '724', '714', '715', '716', '723', '726', '728', '729']
        if any(nums.startswith('7' + code) for code in city_codes):
            return "CITY" # Помечаем как городской
        return nums
    return None

def extract_phone_from_link(link):
    if not link or str(link) == 'None': return None
    match = re.search(r'(?:phone=|wa.me/)(7\d{10})', str(link))
    return match.group(1) if match else None

# --- ЗАПУСК БРАУЗЕРА ---

chrome_options = Options()
script_dir = os.path.dirname(os.path.abspath(__file__))
chrome_options.add_argument(f"--user-data-dir={os.path.join(script_dir, 'whatsapp_session')}")
chrome_options.add_argument("--no-sandbox")
chrome_options.add_argument("--disable-dev-shm-usage")

driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=chrome_options)

# --- ОСНОВНОЙ ПРОЦЕСС ---

driver.get("https://web.whatsapp.com")
print("\n>>> Ожидаю загрузки WhatsApp Web...")
input(">>> Когда всё загрузится, нажмите ENTER...")

# Берем из базы 100 штук, чтобы точно набрать 30 успешных (учитывая ошибки и городские)
conn = sqlite3.connect(DB_FILE)
cursor = conn.cursor()
cursor.execute("SELECT id, phone, whatsapp_link, name FROM shops WHERE status = 0 LIMIT 100")
rows = cursor.fetchall()
conn.close()

if not rows:
    print("Нет новых записей (status=0) в базе данных.")
    driver.quit()
    exit()

success_count = 0
for shop_id, db_phone, db_link, name in rows:
    if success_count >= LIMIT_PER_DAY:
        print(f"Дневной лимит {LIMIT_PER_DAY} достигнут.")
        break

    while not is_working_time():
        print(f"[{datetime.now().strftime('%H:%M')}] Не рабочее время. Жду...")
        time.sleep(600)

    target_phone = extract_phone_from_link(db_link)
    if not target_phone:
        target_phone = clean_phone(db_phone)

    # Если номер городской или пустой - сразу статус -1 и к следующему
    if not target_phone or target_phone == "CITY":
        print(f"ID {shop_id}: Пропуск (Городской/Нет номера).")
        update_status(shop_id, -1)
        continue

    chosen_msg = random.choice(MESSAGES)
    encoded_msg = urllib.parse.quote(chosen_msg)
    url = f"https://web.whatsapp.com/send?phone={target_phone}&text={encoded_msg}"

    print(f"\n[Успешно: {success_count}/{LIMIT_PER_DAY}] Пробую: {name} ({target_phone})")

    try:
        driver.get(url)
        # Небольшая пауза, чтобы страница начала грузиться
        time.sleep(5)
        wait = WebDriverWait(driver, 50)

        # 1. ОТПРАВКА ТЕКСТА
        msg_input_xpath = '//div[@contenteditable="true"][@data-tab="10"]'
        input_box = wait.until(EC.presence_of_element_located((By.XPATH, msg_input_xpath)))
        time.sleep(random.uniform(4, 7))
        input_box.send_keys(Keys.ENTER)
        print("- Текст отправлен")

        # 2. ОТПРАВКА ФОТО
        for file_path in ATTACHMENTS:
            if os.path.exists(file_path):
                attach_xpath = '//div[@title="Прикрепить"] | //span[@data-icon="plus"] | //span[@data-icon="attach-menu-plus"]'
                attach_btn = wait.until(EC.element_to_be_clickable((By.XPATH, attach_xpath)))
                attach_btn.click()
                time.sleep(1.5)

                file_input = wait.until(EC.presence_of_element_located((By.XPATH, '//input[@accept="image/*,video/mp4,video/3gpp,video/quicktime"]')))
                file_input.send_keys(file_path)

                send_file_btn = wait.until(EC.element_to_be_clickable((By.XPATH, '//span[@data-icon="send"]')))
                time.sleep(2)
                send_file_btn.click()
                print(f"- Фото отправлено: {os.path.basename(file_path)}")
                time.sleep(2)

        # Если дошли сюда без ошибок - значит ВСЁ отправилось
        update_status(shop_id, 2)
        success_count += 1
        print(f">>> УСПЕХ! Статус 2 установлен.")

        sleep_time = random.randint(DELAY_MIN, DELAY_MAX)
        print(f"Пауза {sleep_time} сек...")
        time.sleep(sleep_time)

    except Exception as e:
        # Проверка на ошибку "Номер не в WhatsApp"
        try:
            driver.find_element(By.XPATH, '//*[contains(text(), "недопустим") or contains(text(), "invalid") or contains(text(), "не найден")]')
            print("Результат: Номера нет в WhatsApp.")
        except:
            print(f"Техническая ошибка (таймаут или сбой страницы).")

        update_status(shop_id, -1)
        time.sleep(5)

print(f"\nГотово. Всего успешно отправлено: {success_count}")
driver.quit()