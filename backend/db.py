import sqlite3

DB_PATH = "reference.db"

SECTIONS = [
    ("demolition", "Демонтаж"),
    ("waste_removal", "Вывоз мусора"),
    ("electrical", "Электрика"),
    ("plumbing", "Сантехника"),
    ("rough_materials", "Черновые материалы"),
    ("finish_materials", "Чистовые материалы"),
    ("doors_appliances", "Двери и приборы"),
    ("delivery", "Доставка"),
    ("reserve", "Резерв"),
]

# ВРЕМЕННЫЕ цифры (сом за м²). PM реальные цен берген соң алмаштырасыз.
# (section, level, min_per_m2, max_per_m2)
PRICE_RANGES = [
    ("demolition", "standard", 500, 900),
    ("electrical", "standard", 1500, 2200),
    ("plumbing", "standard", 900, 1500),
]


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_conn()
    conn.executescript("""
    CREATE TABLE IF NOT EXISTS sections (
        code TEXT PRIMARY KEY,
        name TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS price_ranges (
        section TEXT NOT NULL,
        level TEXT NOT NULL,
        min_per_m2 REAL NOT NULL,
        max_per_m2 REAL NOT NULL,
        source TEXT,
        price_date TEXT,
        PRIMARY KEY (section, level)
    );
    CREATE TABLE IF NOT EXISTS materials (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        unit TEXT,
        price_shop REAL,
        price_market REAL,
        source TEXT,
        price_date TEXT
    );
    """)
    conn.executemany("INSERT OR IGNORE INTO sections VALUES (?, ?)", SECTIONS)
    conn.executemany(
        "INSERT OR IGNORE INTO price_ranges VALUES (?, ?, ?, ?, ?, ?)",
        [(s, l, a, b, "placeholder", "2026-12-15") for s, l, a, b in PRICE_RANGES],
    )
    conn.commit()
    conn.close()


if __name__ == "__main__":
    init_db()
    print("DB ready")
