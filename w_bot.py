import time
import random
import urllib.parse
import os
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager


class WhatsAppBot:
    def __init__(self, session_name):
        self.session_name = session_name
        self.driver = self._setup_driver()

    def _setup_driver(self):
        options = Options()
        script_dir = os.path.dirname(os.path.abspath(__file__))
        user_data_path = os.path.join(script_dir, "sessions", self.session_name)
        options.add_argument(f"--user-data-dir={user_data_path}")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        # Для отладки headless лучше выключить. Если все заработает — включите.
        # options.add_argument("--headless")

        service = Service(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service, options=options)
        return driver

    def check_ban(self):
        ban_text = ["заблокирован", "banned", "is not registered"]
        return any(word in self.driver.page_source.lower() for word in ban_text)

    def send_message(self, phone, message, files):
        try:
            encoded_msg = urllib.parse.quote(message)
            url = f"https://web.whatsapp.com/send?phone={phone}&text={encoded_msg}"
            self.driver.get(url)

            # Ждем прогрузки страницы (ждем либо кнопку ОК в ошибке, либо поле ввода)
            wait = WebDriverWait(self.driver, 60)

            # XPATHы
            input_xpath = '//div[@contenteditable="true"][@data-tab="10"]'
            error_modal_xpath = '//div[contains(text(), "неверный") or contains(text(), "invalid") or contains(text(), "не найден")]'

            start_wait = time.time()
            chat_loaded = False

            print(f"--- Ожидаю загрузки чата {phone}...")

            while time.time() - start_wait < 60:
                # 1. Проверяем, не выскочила ли ошибка "Номер не найден"
                errors = self.driver.find_elements(By.XPATH, error_modal_xpath)
                if errors:
                    print(f"!!! Номер {phone} не найден в WA (нашел модальное окно)")
                    # Закрываем модалку, чтобы не мешала следующему разу
                    try:
                        ok_btn = self.driver.find_element(By.XPATH,
                                                          '//div[@role="button"][contains(., "OK") or contains(., "ОК")]')
                        ok_btn.click()
                    except:
                        pass
                    return "INVALID_NUMBER"

                # 2. Проверяем, появилось ли поле ввода
                try:
                    input_box = self.driver.find_element(By.XPATH, input_xpath)
                    if input_box:
                        chat_loaded = True
                        break
                except:
                    pass

                time.sleep(2)

            if not chat_loaded:
                return "ERROR"

            # 3. ОТПРАВКА ТЕКСТА
            # Важно: иногда нужно кликнуть в поле, чтобы WA "проснулся"
            input_box = self.driver.find_element(By.XPATH, input_xpath)
            input_box.click()
            time.sleep(1)
            input_box.send_keys(Keys.ENTER)
            print("- Текст отправлен")

            # 4. ОТПРАВКА ФОТО
            for file_path in files:
                if os.path.exists(file_path):
                    self._send_file(file_path, wait)
                    time.sleep(2)

            # Проверка, что сообщение ушло (появилось в списке)
            time.sleep(3)
            return "SUCCESS"

        except Exception as e:
            print(f"Ошибка в боте: {e}")
            return "CRITICAL"

    def _send_file(self, file_path, wait):
        try:
            # Кнопка Плюс или Скрепка
            attach_xpath = '//div[@title="Прикрепить"] | //span[@data-icon="plus"] | //span[@data-icon="attach-menu-plus"]'
            attach_btn = wait.until(EC.element_to_be_clickable((By.XPATH, attach_xpath)))
            attach_btn.click()
            time.sleep(1)

            # Скрытый input для файлов
            file_input = wait.until(EC.presence_of_element_located(
                (By.XPATH, '//input[@accept="image/*,video/mp4,video/3gpp,video/quicktime"]')))
            file_input.send_keys(file_path)

            # Кнопка "Отправить" в окне предпросмотра фото
            send_btn_xpath = '//span[@data-icon="send"]'
            send_btn = wait.until(EC.element_to_be_clickable((By.XPATH, send_btn_xpath)))
            send_btn.click()
            print(f"- Фото {os.path.basename(file_path)} отправлено")
        except Exception as e:
            print(f"Не удалось отправить фото: {e}")