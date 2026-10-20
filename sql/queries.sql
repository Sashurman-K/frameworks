-- name: students
-- Список студентов.
SELECT id, name, student_group AS "group"
FROM students ORDER BY name, id;

-- name: students_by_group
-- Студенты выбранной группы.
SELECT id, name, student_group AS "group"
FROM students WHERE student_group = ? ORDER BY name, id;

-- name: student_detail
SELECT id, name, student_group AS "group"
FROM students WHERE id = ?;

-- name: categories
-- Справочник направлений деятельности.
SELECT id, name, description FROM categories ORDER BY name, id;

-- name: achievements
-- Достижения со связанными данными.
SELECT a.id, a.title, s.id AS student_id, s.name AS student_name,
       s.student_group, k.id AS category_id, k.name AS category_name,
       c.id AS confirmation_id, c.status, COALESCE(c.points, 0) AS points
FROM achievements a
JOIN students s ON s.id = a.student_id
JOIN categories k ON k.id = a.category_id
LEFT JOIN confirmations c ON c.achievement_id = a.id
ORDER BY a.id DESC;

-- name: achievement_detail
SELECT a.id, a.title, s.id AS student_id, s.name AS student_name,
       s.student_group, k.id AS category_id, k.name AS category_name,
       c.id AS confirmation_id, c.status, COALESCE(c.points, 0) AS points
FROM achievements a
JOIN students s ON s.id = a.student_id
JOIN categories k ON k.id = a.category_id
LEFT JOIN confirmations c ON c.achievement_id = a.id
WHERE a.id = ?;

-- name: student_achievements
SELECT a.id, a.title, s.name AS student_name, k.name AS category_name,
       c.id AS confirmation_id, c.status, COALESCE(c.points, 0) AS points
FROM achievements a
JOIN students s ON s.id = a.student_id
JOIN categories k ON k.id = a.category_id
LEFT JOIN confirmations c ON c.achievement_id = a.id
WHERE a.student_id = ? ORDER BY a.id DESC;

-- name: search_achievements
-- Поиск по тексту, категории и статусу. search_text хранится в casefold-форме.
SELECT a.id, a.title, s.name AS student_name, k.name AS category_name,
       c.id AS confirmation_id, c.status, COALESCE(c.points, 0) AS points
FROM achievements a
JOIN students s ON s.id = a.student_id
JOIN categories k ON k.id = a.category_id
LEFT JOIN confirmations c ON c.achievement_id = a.id
WHERE a.search_text LIKE ? ESCAPE '!'
  AND (? IS NULL OR a.category_id = ?)
  AND (? = '' OR COALESCE(c.status, 'Без статуса') = ?)
ORDER BY a.id DESC;

-- name: confirmed_achievements
SELECT a.id, a.title, s.name AS student_name, k.name AS category_name,
       c.id AS confirmation_id, c.status, c.points
FROM achievements a
JOIN students s ON s.id = a.student_id
JOIN categories k ON k.id = a.category_id
JOIN confirmations c ON c.achievement_id = a.id
WHERE c.status = 'Подтверждено' ORDER BY c.points DESC, a.id;

-- name: pending_achievements
-- Достижения на проверке и без подтверждения.
SELECT a.id, a.title, s.name AS student_name, k.name AS category_name,
       c.id AS confirmation_id, c.status, COALESCE(c.points, 0) AS points
FROM achievements a
JOIN students s ON s.id = a.student_id
JOIN categories k ON k.id = a.category_id
LEFT JOIN confirmations c ON c.achievement_id = a.id
WHERE c.status = 'На проверке' OR c.id IS NULL
ORDER BY a.id;

-- name: students_without_achievements
-- Студенты, ещё не подавшие ни одной заявки.
SELECT s.id, s.name
FROM students s
WHERE NOT EXISTS (SELECT 1 FROM achievements a WHERE a.student_id = s.id)
ORDER BY s.name, s.id;

-- name: summary
-- Количественные показатели для главной страницы.
SELECT (SELECT COUNT(*) FROM students) AS students_count,
       (SELECT COUNT(*) FROM categories) AS categories_count,
       (SELECT COUNT(*) FROM achievements) AS achievements_count,
       (SELECT COUNT(*) FROM confirmations
        WHERE status = 'Подтверждено') AS confirmed_count;

-- name: status_counts
-- Число достижений по статусам, включая отсутствие подтверждения.
SELECT COALESCE(c.status, 'Без статуса') AS status, COUNT(a.id) AS total
FROM achievements a
LEFT JOIN confirmations c ON c.achievement_id = a.id
GROUP BY COALESCE(c.status, 'Без статуса') ORDER BY total DESC, status;

-- name: category_statistics
-- Все категории, в том числе без достижений.
SELECT k.id, k.name, COUNT(a.id) AS achievements_count,
       SUM(CASE WHEN c.status = 'Подтверждено' THEN 1 ELSE 0 END)
           AS confirmed_count,
       COALESCE(SUM(CASE WHEN c.status = 'Подтверждено'
                         THEN c.points ELSE 0 END), 0) AS total_points
FROM categories k
LEFT JOIN achievements a ON a.category_id = k.id
LEFT JOIN confirmations c ON c.achievement_id = a.id
GROUP BY k.id, k.name ORDER BY achievements_count DESC, k.name, k.id;

-- name: student_statistics
-- Количество достижений и подтверждённые баллы каждого студента.
SELECT s.id, s.name, s.student_group, COUNT(a.id) AS achievements_count,
       COALESCE(SUM(CASE WHEN c.status = 'Подтверждено'
                         THEN c.points ELSE 0 END), 0) AS total_points
FROM students s
LEFT JOIN achievements a ON a.student_id = s.id
LEFT JOIN confirmations c ON c.achievement_id = a.id
GROUP BY s.id, s.name, s.student_group ORDER BY s.name, s.id;

-- name: active_students_count
-- Число студентов, имеющих хотя бы одно достижение.
SELECT COUNT(*) AS total FROM (
    SELECT s.id FROM students s
    LEFT JOIN achievements a ON a.student_id = s.id
    GROUP BY s.id
    HAVING COUNT(a.id) > 0
);
