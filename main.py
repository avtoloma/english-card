import streamlit as st
import psycopg2
import pandas as pd
import random

st.set_page_config(page_title="EnglishCard", page_icon="📚", layout="wide")

DB_CONFIG = {
    "host": "localhost",
    "database": "english_card",
    "user": "postgres",
    "password": "avtoloma2003",
    "client_encoding": "UTF8",
}


def get_db_connection():
    return psycopg2.connect(**DB_CONFIG)


def init_database():
    conn = get_db_connection()
    conn.autocommit = True
    cur = conn.cursor()
    cur.execute("""CREATE TABLE IF NOT EXISTS users (
        id SERIAL PRIMARY KEY,
        username VARCHAR(100) UNIQUE NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)""")
    cur.execute("""CREATE TABLE IF NOT EXISTS common_words (
        id SERIAL PRIMARY KEY,
        russian_word VARCHAR(100) NOT NULL,
        english_word VARCHAR(100) NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        UNIQUE (russian_word, english_word))""")
    cur.execute("""CREATE TABLE IF NOT EXISTS user_words (
        id SERIAL PRIMARY KEY,
        user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
        russian_word VARCHAR(100) NOT NULL,
        english_word VARCHAR(100) NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)""")
    cur.execute("""CREATE TABLE IF NOT EXISTS learning_stats (
        id SERIAL PRIMARY KEY,
        user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
        word_id INTEGER NOT NULL,
        word_type VARCHAR(20) NOT NULL,
        correct_answers INTEGER DEFAULT 0,
        total_attempts INTEGER DEFAULT 0,
        last_reviewed TIMESTAMP DEFAULT CURRENT_TIMESTAMP)""")
    words = [("красный","red"),("синий","blue"),("зелёный","green"),
             ("я","I"),("ты","you"),("он","he"),
             ("кот","cat"),("собака","dog"),("книга","book"),("дом","house")]
    for ru, en in words:
        cur.execute("INSERT INTO common_words (russian_word, english_word) VALUES (%s,%s) ON CONFLICT DO NOTHING", (ru, en))
    cur.close()
    conn.close()


def login_user(username):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("INSERT INTO users (username) VALUES (%s) ON CONFLICT (username) DO UPDATE SET username=EXCLUDED.username RETURNING id", (username,))
    uid = cur.fetchone()[0]
    conn.commit(); cur.close(); conn.close()
    return uid


def get_user_words(user_id):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("""SELECT id, russian_word, english_word, 'common' FROM common_words
        UNION ALL SELECT id, russian_word, english_word, 'personal' FROM user_words WHERE user_id=%s""", (user_id,))
    rows = cur.fetchall()
    cur.close(); conn.close()
    return [{"id":r[0],"russian_word":r[1],"english_word":r[2],"word_type":r[3]} for r in rows]


def add_personal_word(user_id, ru, en):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT id FROM user_words WHERE user_id=%s AND english_word=%s", (user_id, en))
    if cur.fetchone():
        cur.close(); conn.close(); return False
    cur.execute("INSERT INTO user_words (user_id, russian_word, english_word) VALUES (%s,%s,%s)", (user_id, ru, en))
    conn.commit(); cur.close(); conn.close()
    return True


def delete_personal_word(user_id, word_id):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM user_words WHERE id=%s AND user_id=%s", (word_id, user_id))
    ok = cur.rowcount > 0
    conn.commit(); cur.close(); conn.close()
    return ok


def update_stats(user_id, word_id, word_type, is_correct):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT id FROM learning_stats WHERE user_id=%s AND word_id=%s AND word_type=%s", (user_id, word_id, word_type))
    ex = cur.fetchone()
    if ex:
        cur.execute("UPDATE learning_stats SET correct_answers=correct_answers+%s, total_attempts=total_attempts+1, last_reviewed=CURRENT_TIMESTAMP WHERE id=%s", (1 if is_correct else 0, ex[0]))
    else:
        cur.execute("INSERT INTO learning_stats (user_id, word_id, word_type, correct_answers, total_attempts) VALUES (%s,%s,%s,%s,1)", (user_id, word_id, word_type, 1 if is_correct else 0))
    conn.commit(); cur.close(); conn.close()


def get_statistics(user_id):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT COALESCE(SUM(total_attempts),0), COALESCE(SUM(correct_answers),0), COUNT(DISTINCT word_id) FROM learning_stats WHERE user_id=%s", (user_id,))
    total, correct, learned = cur.fetchone()
    acc = (correct/total*100) if total else 0
    cur.execute("SELECT word_id, word_type, correct_answers, total_attempts, last_reviewed FROM learning_stats WHERE user_id=%s ORDER BY last_reviewed DESC LIMIT 10", (user_id,))
    hist = cur.fetchall()
    cur.close(); conn.close()
    return {"total_attempts":total,"correct_answers":correct,"accuracy":round(acc,1),"words_learned":learned,"history":hist}


def generate_options(correct, all_words):
    opts = [correct]
    others = [w["english_word"] for w in all_words if w["english_word"] != correct]
    random.shuffle(others)
    opts.extend(others[:3])
    while len(opts) < 4:
        opts.append("-")
    random.shuffle(opts)
    return opts


def render_sidebar():
    st.sidebar.title("👤 Авторизация")
    if "user_id" not in st.session_state:
        st.session_state.user_id = None
        st.session_state.username = None
    if st.session_state.user_id is None:
        name = st.sidebar.text_input("Твоё имя", key="login_name")
        if st.sidebar.button("Войти", use_container_width=True):
            if name.strip():
                st.session_state.username = name.strip()
                st.session_state.user_id = login_user(name.strip())
                st.rerun()
            else:
                st.sidebar.warning("Введи имя")
    else:
        st.sidebar.success(f"👋 Привет, {st.session_state.username}!")
        if st.sidebar.button("Выйти", use_container_width=True):
            st.session_state.user_id = None
            st.session_state.username = None
            st.rerun()


def render_study_tab(words):
    st.subheader("📖 Угадай перевод")
    if not words:
        st.info("Слов нет."); return
    if "current_word" not in st.session_state or st.session_state.current_word not in words:
        st.session_state.current_word = random.choice(words)
    w = st.session_state.current_word
    st.markdown(f"### Как по-английски: **{w['russian_word']}**?")
    opts = generate_options(w["english_word"], words)
    cols = st.columns(4)
    for i, o in enumerate(opts):
        if cols[i].button(o, key=f"opt_{i}", use_container_width=True):
            ok = (o == w["english_word"])
            update_stats(st.session_state.user_id, w["id"], w["word_type"], ok)
            if ok: st.success(f"✅ Правильно! {w['english_word']}")
            else: st.error(f"❌ Неверно. Ответ: {w['english_word']}")
            st.session_state.current_word = random.choice(words)
            st.rerun()
    if st.button("🔄 Другое слово"):
        st.session_state.current_word = random.choice(words)
        st.rerun()


def render_add_word_tab():
    st.subheader("➕ Добавить своё слово")
    ru = st.text_input("Слово на русском", key="add_ru")
    en = st.text_input("Перевод", key="add_en")
    if st.button("Добавить", use_container_width=True):
        if ru.strip() and en.strip():
            if add_personal_word(st.session_state.user_id, ru.strip(), en.strip()):
                st.success(f"✅ {ru} — {en}")
                ws = get_user_words(st.session_state.user_id)
                st.info(f"📚 Твоих слов: {len([x for x in ws if x['word_type']=='personal'])}")
            else:
                st.warning("Уже есть")
        else:
            st.warning("Заполни поля")


def render_delete_word_tab(words):
    st.subheader("🗑️ Удалить своё слово")
    personal = [w for w in words if w["word_type"] == "personal"]
    if not personal:
        st.info("Нет своих слов"); return
    opts = {f"{w['russian_word']} — {w['english_word']}": w["id"] for w in personal}
    ch = st.selectbox("Выбери", list(opts.keys()))
    if st.button("Удалить", type="primary", use_container_width=True):
        if delete_personal_word(st.session_state.user_id, opts[ch]):
            st.success("🗑️ Удалено"); st.rerun()


def render_statistics_tab(user_id):
    st.subheader("📊 Статистика")
    s = get_statistics(user_id)
    c1,c2,c3 = st.columns(3)
    c1.metric("Попыток", s["total_attempts"])
    c2.metric("Верных", s["correct_answers"])
    c3.metric("Точность", f"{s['accuracy']}%")
    if s["history"]:
        df = pd.DataFrame(s["history"], columns=["word_id","type","correct","total","last_reviewed"])
        st.dataframe(df, use_container_width=True)


def render_schema():
    st.subheader("🗃️ Схема БД")
    st.markdown("**users** — id, username, created_at\n\n**common_words** — id, russian_word, english_word, created_at\n\n**user_words** — id, user_id, russian_word, english_word, created_at\n\n**learning_stats** — id, user_id, word_id, word_type, correct_answers, total_attempts, last_reviewed")


def main():
    try:
        init_database()
    except Exception as e:
        st.error(f"Ошибка БД: {e}"); return
    st.title("📚 EnglishCard")
    render_sidebar()
    if st.session_state.user_id is None:
        st.markdown("### 👋 Введи имя слева и нажми **Войти**"); return
    words = get_user_words(st.session_state.user_id)
    t1,t2,t3,t4,t5 = st.tabs(["📖 Изучение","➕ Добавить","🗑️ Удалить","📊 Статистика","🗃️ Схема"])
    with t1: render_study_tab(words)
    with t2: render_add_word_tab()
    with t3: render_delete_word_tab(words)
    with t4: render_statistics_tab(st.session_state.user_id)
    with t5: render_schema()


if __name__ == "__main__":
    main()
