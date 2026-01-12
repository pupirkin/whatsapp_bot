import sqlite3
import re

def clean_phone(phone_val):
    if not phone_val: return None
    nums = "".join(re.findall(r'\d+', str(phone_val)))
    if nums.startswith('8') and len(nums) == 11: nums = '7' + nums[1:]
    return nums if (len(nums) == 11) else None

def extract_phone_from_link(link):
    if not link: return None
    # Ищем 11 цифр после phone= или wa.me/
    match = re.search(r'(?:phone=|wa.me/)(7\d{10}|8\d{10})', str(link))
    if match:
        return clean_phone(match.group(1))
    return None

def get_next_shop(db_file):
    conn = sqlite3.connect(db_file)
    cursor = conn.cursor()
    # Приоритет: статус 1 (в работе), затем по полю priority (если вы его добавили)
    query = "SELECT id, phone, whatsapp_link, name FROM shops WHERE status IN (0, 1) ORDER BY priority DESC, id ASC LIMIT 1"
    cursor.execute(query)
    row = cursor.fetchone()
    conn.close()
    return row

def update_shop_status(db_file, shop_id, status):
    conn = sqlite3.connect(db_file)
    cursor = conn.cursor()
    cursor.execute("UPDATE shops SET status = ? WHERE id = ?", (status, shop_id))
    conn.commit()
    conn.close()