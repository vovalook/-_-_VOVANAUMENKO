FERTILIZERS = [
    {
        'id': 1,
        'name': 'Флора Рост',
        'type': 'Комплексное',
        'flowers': ['Роза', 'Пион', 'Лилия'],
        'season': 'Весна–лето',
        'dosage': '10 мл на 1 л воды',
        'effect': 'ускоряет рост, укрепляет стебли',
        'price': 280,
    },
    {
        'id': 2,
        'name': 'Бутон Плюс',
        'type': 'Фосфорное',
        'flowers': ['Роза', 'Тюльпан'],
        'season': 'Период бутонизации',
        'dosage': '8 мл на 1 л воды',
        'effect': 'улучшает цветение и размер бутонов',
        'price': 310,
    },
    {
        'id': 3,
        'name': 'Калий Баланс',
        'type': 'Калийное',
        'flowers': ['Пион', 'Ромашка', 'Хризантема'],
        'season': 'Лето–осень',
        'dosage': '12 мл на 2 л воды',
        'effect': 'повышает устойчивость к перепадам температуры',
        'price': 260,
    },
    {
        'id': 4,
        'name': 'Лист Сила',
        'type': 'Азотное',
        'flowers': ['Лилия', 'Ромашка', 'Фиалка'],
        'season': 'Весна',
        'dosage': '5 мл на 1 л воды',
        'effect': 'поддерживает зелёную массу и обновление листьев',
        'price': 190,
    },
    {
        'id': 5,
        'name': 'Корень Актив',
        'type': 'Комплексное',
        'flowers': ['Тюльпан', 'Лилия'],
        'season': 'После пересадки',
        'dosage': '7 мл на 1 л воды',
        'effect': 'стимулирует укоренение и снижает стресс',
        'price': 230,
    },
]

def get_all_fertilizers(query=''):
    query = query.lower().strip()
    if not query:
        return FERTILIZERS
    result = []
    for item in FERTILIZERS:
        flowers_line = ' '.join(item['flowers']).lower()
        if query in item['name'].lower() or query in item['type'].lower() or query in flowers_line:
            result.append(item)
    return result

def get_fertilizer(fertilizer_id):
    for item in FERTILIZERS:
        if item['id'] == fertilizer_id:
            return item
    return None
