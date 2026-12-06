-- 1. Все удобрения
SELECT * FROM fertilizers;

-- 2. Все цветы
SELECT * FROM flowers;

-- 3. Удобрения для розы
SELECT f.name, f.type, f.price
FROM fertilizers f
JOIN fertilizer_flowers ff ON ff.fertilizer_id = f.id
JOIN flowers fl ON fl.id = ff.flower_id
WHERE fl.name = 'Роза';

-- 4. Комплексные удобрения
SELECT name, season, dosage FROM fertilizers WHERE type = 'Комплексное';

-- 5. Удобрения дороже 250 рублей
SELECT name, price FROM fertilizers WHERE price > 250;

-- 6. Список удобрений и цветов
SELECT f.name AS fertilizer_name, GROUP_CONCAT(fl.name, ' • ') AS flowers
FROM fertilizers f
JOIN fertilizer_flowers ff ON ff.fertilizer_id = f.id
JOIN flowers fl ON fl.id = ff.flower_id
GROUP BY f.id, f.name
ORDER BY f.name;

-- 7. Количество удобрений по типам
SELECT type, COUNT(*) AS total FROM fertilizers GROUP BY type;

-- 8. Дешевле 250 рублей
SELECT name, type, price FROM fertilizers WHERE price <= 250 ORDER BY price;

-- 9. Для каких цветов подходит удобрение "Флора Рост"
SELECT fl.name
FROM flowers fl
JOIN fertilizer_flowers ff ON ff.flower_id = fl.id
JOIN fertilizers f ON f.id = ff.fertilizer_id
WHERE f.name = 'Флора Рост';

-- 10. Поиск по названию
SELECT * FROM fertilizers WHERE name LIKE '%Плюс%';
