import sqlite3
from pathlib import Path
DB_PATH = Path(__file__).resolve().parent.parent / 'fertilizers.sqlite3'
queries = {
    'Все удобрения и связанные цветы': """
        SELECT f.name, f.type, f.price, GROUP_CONCAT(fl.name, ' • ') AS flowers
        FROM fertilizers f
        JOIN fertilizer_flowers ff ON ff.fertilizer_id = f.id
        JOIN flowers fl ON fl.id = ff.flower_id
        GROUP BY f.id, f.name, f.type, f.price
        ORDER BY f.name;
    """,
    'Удобрения для розы': """
        SELECT f.name, f.type, f.dosage
        FROM fertilizers f
        JOIN fertilizer_flowers ff ON ff.fertilizer_id = f.id
        JOIN flowers fl ON fl.id = ff.flower_id
        WHERE fl.name = 'Роза';
    """,
}
with sqlite3.connect(DB_PATH) as conn:
    conn.row_factory = sqlite3.Row
    for title, query in queries.items():
        print('\n' + title)
        print('-' * len(title))
        for row in conn.execute(query).fetchall():
            print(dict(row))
