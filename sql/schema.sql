PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS students (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL CHECK (length(trim(name)) > 0),
    student_group TEXT NOT NULL CHECK (length(trim(student_group)) > 0)
);

CREATE TABLE IF NOT EXISTS categories (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL CHECK (length(trim(name)) > 0),
    description TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS achievements (
    id INTEGER PRIMARY KEY,
    student_id INTEGER NOT NULL REFERENCES students(id),
    category_id INTEGER NOT NULL REFERENCES categories(id),
    title TEXT NOT NULL CHECK (length(trim(title)) > 0),
    search_text TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS confirmations (
    id INTEGER PRIMARY KEY,
    achievement_id INTEGER NOT NULL UNIQUE REFERENCES achievements(id),
    status TEXT NOT NULL CHECK (
        status IN ('Подтверждено', 'На проверке', 'Отклонено')
    ),
    points INTEGER NOT NULL CHECK (typeof(points) = 'integer' AND points >= 0)
);

CREATE INDEX IF NOT EXISTS idx_achievements_student
    ON achievements(student_id);
CREATE INDEX IF NOT EXISTS idx_achievements_category
    ON achievements(category_id);
CREATE INDEX IF NOT EXISTS idx_confirmations_status
    ON confirmations(status);
