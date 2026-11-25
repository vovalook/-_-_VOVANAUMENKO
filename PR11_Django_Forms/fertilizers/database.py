import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / 'fertilizers.sqlite3'

def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    # SQLite LOWER() не учитывает кириллицу без дополнительного обработчика.
    conn.create_function("casefold", 1, lambda value: value.casefold() if isinstance(value, str) else "")
    return conn

def get_all_fertilizers(query='', fertilizer_type=''):
    sql = '''
    SELECT
        f.id,
        f.name,
        f.type,
        f.season,
        f.dosage,
        f.effect,
        f.price,
        GROUP_CONCAT(fl.name, ' • ') AS flowers
    FROM fertilizers f
    LEFT JOIN fertilizer_flowers ff ON ff.fertilizer_id = f.id
    LEFT JOIN flowers fl ON fl.id = ff.flower_id
    WHERE (? = '' OR casefold(f.name) LIKE '%' || casefold(?) || '%'
           OR casefold(f.type) LIKE '%' || casefold(?) || '%'
           OR EXISTS (
               SELECT 1 FROM fertilizer_flowers ff2
               JOIN flowers fl2 ON fl2.id = ff2.flower_id
               WHERE ff2.fertilizer_id = f.id
                 AND casefold(fl2.name) LIKE '%' || casefold(?) || '%'
           ))
      AND (? = '' OR f.type = ?)
    GROUP BY f.id, f.name, f.type, f.season, f.dosage, f.effect, f.price
    ORDER BY f.name
    '''
    with get_connection() as conn:
        rows = conn.execute(sql, (query, query, query, query, fertilizer_type, fertilizer_type)).fetchall()
    return [dict(row) for row in rows]

def get_fertilizer(fertilizer_id):
    sql = '''
    SELECT
        f.id,
        f.name,
        f.type,
        f.season,
        f.dosage,
        f.effect,
        f.price,
        GROUP_CONCAT(fl.name, ' • ') AS flowers
    FROM fertilizers f
    LEFT JOIN fertilizer_flowers ff ON ff.fertilizer_id = f.id
    LEFT JOIN flowers fl ON fl.id = ff.flower_id
    WHERE f.id = ?
    GROUP BY f.id, f.name, f.type, f.season, f.dosage, f.effect, f.price
    '''
    with get_connection() as conn:
        row = conn.execute(sql, (fertilizer_id,)).fetchone()
    return dict(row) if row else None

def get_types():
    with get_connection() as conn:
        rows = conn.execute('SELECT DISTINCT type FROM fertilizers ORDER BY type').fetchall()
    return [row['type'] for row in rows]
