
import os
import sqlite3
import random
import telebot

from dotenv import load_dotenv
from telebot import types

# ==============================
# НАЛАШТУВАННЯ
# ==============================

load_dotenv()

TOKEN = os.getenv("BOT_TOKEN")

if not TOKEN:
    raise ValueError("Не знайдено BOT_TOKEN у файлі .env")

bot = telebot.TeleBot(TOKEN)

DB_NAME = "history.db"

# Активні вікторини користувачів
user_quizzes = {}


# ==============================
# БАЗА ДАНИХ
# ==============================

def init_db():
    with sqlite3.connect(DB_NAME) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                games INTEGER DEFAULT 0,
                correct INTEGER DEFAULT 0,
                total INTEGER DEFAULT 0
            )
        """)
        conn.commit()


def save_result(user_id, username, correct, total):
    with sqlite3.connect(DB_NAME) as conn:
        conn.execute("""
            INSERT INTO users
            (user_id, username, games, correct, total)
            VALUES (?, ?, 1, ?, ?)

            ON CONFLICT(user_id) DO UPDATE SET
                username = excluded.username,
                games = games + 1,
                correct = correct + excluded.correct,
                total = total + excluded.total
        """, (user_id, username, correct, total))

        conn.commit()


def get_stats(user_id):
    with sqlite3.connect(DB_NAME) as conn:
        return conn.execute("""
            SELECT games, correct, total
            FROM users
            WHERE user_id = ?
        """, (user_id,)).fetchone()


# ==============================
# ПИТАННЯ ВІКТОРИНИ
# ==============================

QUESTIONS = [
    {
        "question": "У якому році Україна проголосила незалежність?",
        "answers": ["1991", "1989", "1996", "2004"],
        "correct": 0,
        "info": "24 серпня 1991 року Верховна Рада ухвалила Акт проголошення незалежності України."
    },
    {
        "question": "Хто був першим президентом незалежної України?",
        "answers": [
            "Леонід Кучма",
            "Леонід Кравчук",
            "Віктор Ющенко",
            "Петро Порошенко"
        ],
        "correct": 1,
        "info": "Першим Президентом України став Леонід Кравчук."
    },
    {
        "question": "У якому році відбулося хрещення Русі?",
        "answers": ["882", "988", "1015", "1240"],
        "correct": 1,
        "info": "988 рік пов'язують із хрещенням Русі князем Володимиром Великим."
    },
    {
        "question": "Хто був гетьманом Війська Запорозького під час повстання 1648 року?",
        "answers": [
            "Іван Мазепа",
            "Петро Сагайдачний",
            "Богдан Хмельницький",
            "Пилип Орлик"
        ],
        "correct": 2,
        "info": "Богдан Хмельницький очолив Національно-визвольну війну."
    },
    {
        "question": "Яке місто є столицею України?",
        "answers": ["Львів", "Харків", "Одеса", "Київ"],
        "correct": 3,
        "info": "Київ — столиця України."
    },
    {
        "question": "Хто написав слова Державного Гімну України?",
        "answers": [
            "Тарас Шевченко",
            "Павло Чубинський",
            "Іван Франко",
            "Леся Українка"
        ],
        "correct": 1,
        "info": "Автор слів гімну — Павло Чубинський."
    },
    {
        "question": "У якому році була прийнята Конституція України?",
        "answers": ["1991", "1994", "1996", "2001"],
        "correct": 2,
        "info": "Конституцію України ухвалили 28 червня 1996 року."
    },
    {
        "question": "Хто був автором «Кобзаря»?",
        "answers": [
            "Іван Франко",
            "Тарас Шевченко",
            "Григорій Сковорода",
            "Михайло Коцюбинський"
        ],
        "correct": 1,
        "info": "«Кобзар» — відома збірка творів Тараса Шевченка."
    },
    {
        "question": "Як називалася перша українська Конституція Пилипа Орлика?",
        "answers": [
            "Конституція Русі",
            "Пакти й Конституції прав і вольностей Війська Запорозького",
            "Акт незалежності",
            "Березневі статті"
        ],
        "correct": 1,
        "info": "Документ Пилипа Орлика було укладено у 1710 році."
    },
    {
        "question": "Коли Україна відзначає День Соборності?",
        "answers": [
            "24 серпня",
            "28 червня",
            "22 січня",
            "1 грудня"
        ],
        "correct": 2,
        "info": "22 січня відзначають День Соборності України."
    }
]


# ==============================
# ГОЛОВНЕ МЕНЮ
# ==============================

def main_menu():
    markup = types.ReplyKeyboardMarkup(
        resize_keyboard=True
    )

    markup.row("🎯 Почати вікторину")
    markup.row("📊 Моя статистика")

    return markup


@bot.message_handler(commands=["start"])
def start(message):
    name = message.from_user.first_name or "друже"

    text = (
        f"🇺🇦 Вітаю, {name}!\n\n"
        "Я — HistoryUA, твій помічник "
        "у вивченні історії України! 📚\n\n"
        "Тут ти можеш:\n"
        "🎯 Перевірити свої знання\n"
        "🧠 Відповідати на цікаві питання\n"
        "🏆 Заробляти бали\n"
        "📊 Переглядати свої результати\n\n"
        "Обирай, що будемо робити!"
    )

    bot.send_message(
        message.chat.id,
        text,
        reply_markup=main_menu()
    )


# ==============================
# ПОЧАТОК ВІКТОРИНИ
# ==============================

def start_quiz(chat_id, user_id):
    questions = QUESTIONS.copy()
    random.shuffle(questions)

    user_quizzes[user_id] = {
        "questions": questions,
        "current": 0,
        "correct": 0,
        "answered": False
    }

    send_question(chat_id, user_id)


def send_question(chat_id, user_id):
    quiz = user_quizzes.get(user_id)

    if not quiz:
        return

    index = quiz["current"]

    if index >= len(quiz["questions"]):
        finish_quiz(chat_id, user_id)
        return

    question = quiz["questions"][index]
    quiz["answered"] = False

    markup = types.InlineKeyboardMarkup(row_width=2)

    for i, answer in enumerate(question["answers"]):
        markup.add(
            types.InlineKeyboardButton(
                text=answer,
                callback_data=f"answer_{i}"
            )
        )

    text = (
        f"🇺🇦 HISTORY UA\n\n"
        f"❓ Питання {index + 1}/{len(quiz['questions'])}\n\n"
        f"{question['question']}\n\n"
        f"🏆 Правильних відповідей: {quiz['correct']}"
    )

    bot.send_message(
        chat_id,
        text,
        reply_markup=markup
    )


# ==============================
# ПЕРЕВІРКА ВІДПОВІДІ
# ==============================

@bot.callback_query_handler(
    func=lambda call: call.data.startswith("answer_")
)
def check_answer(call):
    user_id = call.from_user.id
    quiz = user_quizzes.get(user_id)

    if not quiz or quiz["answered"]:
        bot.answer_callback_query(
            call.id,
            "Це питання вже опрацьовано!"
        )
        return

    index = quiz["current"]
    question = quiz["questions"][index]

    selected = int(call.data.split("_")[1])

    quiz["answered"] = True

    if selected == question["correct"]:
        quiz["correct"] += 1
        result = "✅ Правильно! Молодець!"
    else:
        correct_answer = question["answers"][
            question["correct"]
        ]

        result = (
            f"❌ Неправильно!\n"
            f"Правильна відповідь: {correct_answer}"
        )

    text = (
        f"{result}\n\n"
        f"📖 Цікавий факт:\n"
        f"{question['info']}\n\n"
        f"🏆 Твій рахунок: {quiz['correct']}"
    )

    markup = types.InlineKeyboardMarkup()

    markup.add(
        types.InlineKeyboardButton(
            "➡️ Наступне питання",
            callback_data="next_question"
        )
    )

    bot.answer_callback_query(call.id)

    bot.edit_message_text(
        text,
        call.message.chat.id,
        call.message.message_id,
        reply_markup=markup
    )


# ==============================
# НАСТУПНЕ ПИТАННЯ
# ==============================

@bot.callback_query_handler(
    func=lambda call: call.data == "next_question"
)
def next_question(call):
    user_id = call.from_user.id
    quiz = user_quizzes.get(user_id)

    if not quiz or not quiz["answered"]:
        bot.answer_callback_query(call.id)
        return

    quiz["current"] += 1

    bot.answer_callback_query(call.id)

    send_question(
        call.message.chat.id,
        user_id
    )


# ==============================
# ЗАВЕРШЕННЯ ВІКТОРИНИ
# ==============================

def finish_quiz(chat_id, user_id):
    quiz = user_quizzes.pop(user_id, None)

    if not quiz:
        return

    correct = quiz["correct"]
    total = len(quiz["questions"])

    username = str(user_id)

    save_result(
        user_id,
        username,
        correct,
        total
    )

    percent = round(correct / total * 100)

    if percent == 100:
        rank = "🏆 Легенда історії України!"
    elif percent >= 70:
        rank = "🥇 Чудовий результат!"
    elif percent >= 40:
        rank = "🥈 Непогано! Продовжуй навчатися!"
    else:
        rank = "📚 Не здавайся! Спробуй ще раз!"

    text = (
        "🇺🇦 ВІКТОРИНУ ЗАВЕРШЕНО!\n\n"
        f"✅ Правильних відповідей: {correct}/{total}\n"
        f"📊 Результат: {percent}%\n\n"
        f"{rank}\n\n"
        "Дякую за участь! 💙💛"
    )

    bot.send_message(
        chat_id,
        text,
        reply_markup=main_menu()
    )


# ==============================
# СТАТИСТИКА
# ==============================

def show_stats(message):
    user_id = message.from_user.id

    stats = get_stats(user_id)

    if not stats or stats[0] == 0:
        bot.send_message(
            message.chat.id,
            "📊 Ти ще не проходив вікторин!\n\n"
            "Натисни 🎯 Почати вікторину."
        )
        return

    games, correct, total = stats

    percent = round(correct / total * 100) if total else 0

    text = (
        "📊 ТВОЯ СТАТИСТИКА\n\n"
        f"🎮 Пройдено вікторин: {games}\n"
        f"✅ Правильних відповідей: {correct}\n"
        f"❓ Усього відповідей: {total}\n"
        f"🏆 Точність: {percent}%\n\n"
        "Продовжуй вивчати історію України! 🇺🇦"
    )

    bot.send_message(
        message.chat.id,
        text,
        reply_markup=main_menu()
    )


# ==============================
# КОМАНДИ
# ==============================

@bot.message_handler(commands=["quiz"])
def quiz_command(message):
    start_quiz(
        message.chat.id,
        message.from_user.id
    )


@bot.message_handler(commands=["stats"])
def stats_command(message):
    show_stats(message)


# ==============================
# КНОПКИ МЕНЮ
# ==============================

@bot.message_handler(
    func=lambda message: message.text == "🎯 Почати вікторину"
)
def quiz_button(message):
    start_quiz(
        message.chat.id,
        message.from_user.id
    )


@bot.message_handler(
    func=lambda message: message.text == "📊 Моя статистика"
)
def stats_button(message):
    show_stats(message)


# ==============================
# ЗАПУСК
# ==============================

if __name__ == "__main__":
    init_db()

    print("🇺🇦 HistoryUA успішно запущений!")

    bot.infinity_polling(
        skip_pending=True,
        timeout=30,
        long_polling_timeout=30
    )
