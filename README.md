# EnglishCard

Приложение для изучения английских слов.

## Технологии
- Python 3.12+
- PostgreSQL
- Streamlit
- psycopg2

## Установка
1. Установи PostgreSQL и создай БД `english_card`
2. `pip install -r requirements.txt`
3. Проверь пароль в DB_CONFIG в main.py

## Запуск
streamlit run main.py

## Функции
- Авторизация по имени
- Викторина: 4 варианта перевода
- Добавление/удаление персональных слов
- Статистика точности
- Схема БД

## Структура БД
- users — пользователи
- common_words — общие слова (10 штук)
- user_words — персональные слова
- learning_stats — статистика попыток

## Скрипт создания БД

Файл `database.sql` содержит:
- CREATE TABLE для 4 таблиц (users, common_words, user_words, learning_stats)
- INSERT для заполнения 10 общими словами
- 
Выполнить в DBeaver: открыть database.sql → Ctrl+Enter