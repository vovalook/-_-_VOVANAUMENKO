import sqlite3
from pathlib import Path
BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / 'fertilizers.sqlite3'
SCHEMA_PATH = BASE_DIR / 'sql' / 'schema.sql'
flowers = [
    (1, 'Роза', 'Красный'),
    (2, 'Тюльпан', 'Жёлтый'),
    (3, 'Пион', 'Розовый'),
    (4, 'Лилия', 'Белый'),
    (5, 'Ромашка', 'Белый'),
]
fertilizers = [
    (1, 'Флора Рост', 'Комплексное', 'Весна–лето', '10 мл на 1 л воды', 'ускоряет рост, укрепляет стебли', 280),
    (2, 'Бутон Плюс', 'Фосфорное', 'Период бутонизации', '8 мл на 1 л воды', 'улучшает цветение и размер бутонов', 310),
    (3, 'Калий Баланс', 'Калийное', 'Лето–осень', '12 мл на 2 л воды', 'повышает устойчивость к перепадам температуры', 260),
    (4, 'Лист Сила', 'Азотное', 'Весна', '5 мл на 1 л воды', 'поддерживает зелёную массу и обновление листьев', 190),
    (5, 'Корень Актив', 'Комплексное', 'После пересадки', '7 мл на 1 л воды', 'стимулирует укоренение и снижает стресс', 230),
]
links = [
    (1, 1), (1, 3), (1, 4),
    (2, 1), (2, 2),
    (3, 3), (3, 5),
    (4, 4), (4, 5),
    (5, 2), (5, 4),
]
def main():
    schema = SCHEMA_PATH.read_text(encoding='utf-8')
    if DB_PATH.exists():
        DB_PATH.unlink()
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.executescript(schema)
    cur.executemany('INSERT INTO flowers (id, name, color) VALUES (?, ?, ?)', flowers)
    cur.executemany('INSERT INTO fertilizers (id, name, type, season, dosage, effect, price) VALUES (?, ?, ?, ?, ?, ?, ?)', fertilizers)
    cur.executemany('INSERT INTO fertilizer_flowers (fertilizer_id, flower_id) VALUES (?, ?)', links)
    conn.commit()
    conn.close()
    print('База fertilizers.sqlite3 создана и заполнена.')
if __name__ == '__main__':
    main()
