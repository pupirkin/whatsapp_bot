import sqlite3
import pandas as pd
from pathlib import Path

# ====== НАСТРОЙКИ ======
EXCEL_PATH = Path(r"C:\Users\96514502\PycharmProjects\whatsapp\data.xlsx")
DB_PATH = Path(r"C:\Users\96514502\PycharmProjects\whatsapp\shops.sqlite3")
TABLE_NAME = "shops"
# =======================


def clean(value):
    if pd.isna(value):
        return None
    return str(value).strip()


def split_values(value):
    """
    Делит строку вида:
    "+7717..., +7775..." → ["+7717...", "+7775..."]
    """
    if not value or pd.isna(value):
        return []

    return [v.strip() for v in str(value).split(",") if v.strip()]


def main():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    df = pd.read_excel(EXCEL_PATH)

    for _, row in df.iterrows():
        shop_id = clean(row.get("id"))
        name = clean(row.get("name"))

        phones = split_values(row.get("phones"))
        whatsapp_links = split_values(row.get("whatsapp_link"))

        # сколько строк вставлять
        max_len = max(len(phones), len(whatsapp_links), 1)

        for i in range(max_len):
            phone = phones[i] if i < len(phones) else None
            whatsapp = whatsapp_links[i] if i < len(whatsapp_links) else None

            cursor.execute(
                f"""
                INSERT INTO {TABLE_NAME}
                (id, phone, whatsapp_link, name, status)
                VALUES (?, ?, ?, ?, 0)
                """,
                (shop_id, phone, whatsapp, name)
            )

    conn.commit()
    conn.close()

    print("✅ Excel успешно разложен и загружен в SQLite")


if __name__ == "__main__":
    main()