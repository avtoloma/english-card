-- ============================================================
-- EnglishCard - Скрипт создания базы данных
-- Курсовая работа по курсу «Базы данных»
-- ============================================================

-- Удалить старые таблицы (для пересоздания)
DROP TABLE IF EXISTS learning_stats;
DROP TABLE IF EXISTS user_words;
DROP TABLE IF EXISTS common_words;
DROP TABLE IF EXISTS users;

-- Таблица 1: пользователи
CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    username VARCHAR(100) UNIQUE NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Таблица 2: общие слова (для всех пользователей)
CREATE TABLE common_words (
    id SERIAL PRIMARY KEY,
    russian_word VARCHAR(100) NOT NULL,
    english_word VARCHAR(100) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (russian_word, english_word)
);

-- Таблица 3: персональные слова пользователя
CREATE TABLE user_words (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
    russian_word VARCHAR(100) NOT NULL,
    english_word VARCHAR(100) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Таблица 4: статистика изучения слов
CREATE TABLE learning_stats (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
    word_id INTEGER NOT NULL,
    word_type VARCHAR(20) NOT NULL,
    correct_answers INTEGER DEFAULT 0,
    total_attempts INTEGER DEFAULT 0,
    last_reviewed TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ============================================================
-- Заполнение общими словами (10 слов для всех)
-- ============================================================
INSERT INTO common_words (russian_word, english_word) VALUES
    ('красный', 'red'),
    ('синий', 'blue'),
    ('зелёный', 'green'),
    ('я', 'I'),
    ('ты', 'you'),
    ('он', 'he'),
    ('кот', 'cat'),
    ('собака', 'dog'),
    ('книга', 'book'),
    ('дом', 'house');
