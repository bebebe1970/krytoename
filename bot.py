
import os
import random
import logging
import requests
import telebot

from dotenv import load_dotenv
from telebot import types

from db import init_db, save_result, get_stats


# =====================================
# НАЛАШТУВАННЯ
# =====================================

load_dotenv()

TOKEN = os.getenv("BOT_TOKEN")

if not TOKEN:
    raise ValueError("Не знайдено BOT_TOKEN у файлі .env")

bot = telebot.TeleBot(TOKEN)

logging.basicConfig(
    filename="bot.log",
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    encoding="utf-8"
)

logger = logging.getLogger(__name__)

user_quizzes = {}


# =====================================
# ПИТАННЯ ВІКТОРИНИ
# =====================================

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
        "info": "988 рік традиційно пов'язують із хрещенням Русі князем Володимиром Великим."
    },
    {
        "question": "Хто очолив Національно-визвольну війну 1648 року?",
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
        "info": "Автор слів Державного Гімну України — Павло Чубинський."
    },
    {
        "question": "У якому році прийняли Конституцію України?",
        "answers": ["1991", "1994", "1996", "2001"],
        "correct": 2,
        "info": "Конституцію України ухвалили 28 червня 1996 року."
    },
    {
        "question": "Хто написав «Кобзар»?",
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
        "question": "Хто уклав Конституцію 1710 року?",
        "answers": [
            "Іван Мазепа",
            "Пилип Орлик",
            "Богдан Хмельницький",
            "Петро Дорошенко"
        ],
        "correct": 1,
        "info": "Пилип Орлик уклав документ, відомий як Конституція Пилипа Орлика."
    },
    {
        "question": "Коли відзначають День Соборності України?",
        "answers": [
            "24 серпня",
            "28 червня",
            "22 січня",
            "1 грудня"
        ],
        "correct": 2,
        "info": "22 січня в Україні відзначають День Соборності."
    }
]


# =====================================
# ЦІКАВІ ФАКТИ
# =====================================

FACTS = [
    "📚 Конституцію Пилипа Орлика уклали у 1710 році.",
    "🏰 Львів був заснований у XIII столітті.",
    "📖 Перше видання «Кобзаря» вийшло у 1840 році.",
    "🇺🇦 22 січня 1919 року проголосили Акт Злуки УНР і ЗУНР.",
    "⚔️ Запорозька Січ була важливим центром козацького життя.",
    "🏛️ Конституцію України ухвалили у 1996 році."
]


# =====================================
# ГОЛОВНЕ МЕНЮ
# =====================================

def main_menu():

    markup = types.ReplyKeyboardMarkup(
        resize_keyboard=True
    )

    markup.row(
        "🎯 Почати вікторину",
        "📊 Моя статистика"
    )

    markup.row(
        "📚 Історична бібліотека",
        "🧠 Цікавий факт"
    )

    markup.row(
        "🏆 Мій рейтинг",
        "ℹ️ Про бота"
    )

    return markup


# =====================================
# СТАРТ
# =====================================

@bot.message_handler(commands=["start"])
def start(message):

    name = message.from_user.first_name or "друже"

    logger.info(
        "Користувач %s запустив бота",
        message.from_user.id
    )

    text = (
        f"🇺🇦 Вітаю, {name}!\n\n"
        "Я — HISTORY UA 📚\n"
        "Твій помічник у вивченні історії України!\n\n"
        "🎯 Проходь вікторини\n"
        "🧠 Дізнавайся цікаві факти\n"
        "📚 Читай про історичні постаті\n"
        "🏆 Покращуй свої результати\n\n"
        "Обирай потрібний розділ нижче!"
    )

    bot.send_message(
        message.chat.id,
        text,
        reply_markup=main_menu()
    )


# =====================================
# ПОЧАТОК ВІКТОРИНИ
# =====================================

def start_quiz(chat_id, user_id):

    questions = QUESTIONS.copy()
    random.shuffle(questions)

    user_quizzes[user_id] = {
        "questions": questions,
        "current": 0,
        "correct": 0,
        "answered": False
    }

    logger.info(
        "Користувач %s почав вікторину",
        user_id
    )

    send_question(chat_id, user_id)


# =====================================
# ВІДПРАВКА ПИТАННЯ
# =====================================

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
        "🇺🇦 HISTORY UA\n\n"
        f"❓ Питання {index + 1}/{len(quiz['questions'])}\n\n"
        f"{question['question']}\n\n"
        f"🏆 Правильних відповідей: {quiz['correct']}"
    )

    bot.send_message(
        chat_id,
        text,
        reply_markup=markup
    )
    
# =====================================
# ПЕРЕВІРКА ВІДПОВІДІ
# =====================================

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

    selected = int(call.data.split("_")[1])

    index = quiz["current"]
    question = quiz["questions"][index]

    if selected < 0 or selected >= len(question["answers"]):
        bot.answer_callback_query(call.id)
        return

    quiz["answered"] = True

    if selected == question["correct"]:
        quiz["correct"] += 1
        result = "✅ Правильно! Молодець!"
    else:
        correct_answer = question["answers"][question["correct"]]
        result = (
            "❌ Неправильно!\n"
            f"Правильна відповідь: {correct_answer}"
        )

    logger.info(
        "Користувач %s відповів на питання",
        user_id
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


# =====================================
# НАСТУПНЕ ПИТАННЯ
# =====================================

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


# =====================================
# ЗАВЕРШЕННЯ ВІКТОРИНИ
# =====================================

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
        rank = "🏆 ЛЕГЕНДА ІСТОРІЇ УКРАЇНИ!"
    elif percent >= 70:
        rank = "🥇 МАЙСТЕР ІСТОРІЇ!"
    elif percent >= 40:
        rank = "🥈 МОЛОДИЙ ДОСЛІДНИК!"
    else:
        rank = "📚 УЧЕНЬ ІСТОРІЇ!"

    logger.info(
        "Вікторина завершена: %s, результат %s/%s",
        user_id,
        correct,
        total
    )

    text = (
        "🇺🇦 ВІКТОРИНУ ЗАВЕРШЕНО!\n\n"
        f"✅ Правильних відповідей: {correct}/{total}\n"
        f"📊 Точність: {percent}%\n\n"
        f"{rank}\n\n"
        "Дякую за участь! 💙💛"
    )

    bot.send_message(
        chat_id,
        text,
        reply_markup=main_menu()
    )


# =====================================
# СТАТИСТИКА
# =====================================

def show_stats(message):

    user_id = message.from_user.id
    stats = get_stats(user_id)

    if not stats or stats[0] == 0:
        bot.send_message(
            message.chat.id,
            "📊 Ти ще не проходив вікторин!\n\n"
            "Натисни 🎯 Почати вікторину.",
            reply_markup=main_menu()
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


# =====================================
# ЦІКАВИЙ ФАКТ
# =====================================

def show_fact(message):

    fact = random.choice(FACTS)

    bot.send_message(
        message.chat.id,
        "🧠 ЦІКАВИЙ ФАКТ ДНЯ\n\n" + fact,
        reply_markup=main_menu()
    )


# =====================================
# WIKIPEDIA API
# =====================================

def get_history_info(topic):

    url = (
        "https://uk.wikipedia.org/api/rest_v1/page/summary/"
        + requests.utils.quote(topic, safe="")
    )

    headers = {
        "User-Agent": "HistoryUA/1.0 (educational Telegram bot)"
    }

    try:
        response = requests.get(
            url,
            headers=headers,
            timeout=10
        )

        response.raise_for_status()

        data = response.json()

        return {
            "title": data.get("title", topic),
            "description": data.get(
                "extract",
                "Інформацію не знайдено."
            ),
            "url": data.get("content_urls", {}).get(
                "desktop", {}
            ).get("page", "")
        }

    except (requests.RequestException, ValueError) as error:

        logger.error(
            "Помилка Wikipedia API: %s",
            error
        )

        return None


# =====================================
# ІСТОРИЧНА БІБЛІОТЕКА
# =====================================

def show_history(message):

    markup = types.InlineKeyboardMarkup(row_width=2)

    topics = [
        ("Богдан Хмельницький", "Богдан_Хмельницький"),
        ("Тарас Шевченко", "Тарас_Шевченко"),
        ("Київська Русь", "Київська_Русь"),
        ("Пилип Орлик", "Пилип_Орлик"),
        ("Іван Мазепа", "Іван_Мазепа"),
        ("Українська революція", "Українська_революція")
    ]

    for title, topic in topics:
        markup.add(
            types.InlineKeyboardButton(
                title,
                callback_data=f"history_{topic}"
            )
        )

    bot.send_message(
        message.chat.id,
        "📚 ІСТОРИЧНА БІБЛІОТЕКА\n\n"
        "Обери історичну постать або тему:",
        reply_markup=markup
    )


@bot.callback_query_handler(
    func=lambda call: call.data.startswith("history_")
)
def history_callback(call):

    topic = call.data.replace("history_", "", 1)

    bot.answer_callback_query(
        call.id,
        "Шукаю інформацію..."
    )

    info = get_history_info(topic)

    if not info:
        bot.send_message(
            call.message.chat.id,
            "❌ Не вдалося отримати інформацію. Спробуй пізніше."
        )
        return

    text = (
        f"📚 {info['title']}\n\n"
        f"{info['description']}"
    )

    markup = types.InlineKeyboardMarkup()

    if info["url"]:
        markup.add(
            types.InlineKeyboardButton(
                "🌐 Читати у Wikipedia",
                url=info["url"]
            )
        )

    bot.send_message(
        call.message.chat.id,
        text,
        reply_markup=markup
    )


# =====================================
# МІЙ РЕЙТИНГ
# =====================================

def show_rank(message):

    stats = get_stats(message.from_user.id)

    if not stats or stats[0] == 0:
        rank = "📚 Початківець"
    else:
        games, correct, total = stats

        percent = round(correct / total * 100) if total else 0

        if percent == 100:
            rank = "🏆 Легенда історії України"
        elif percent >= 70:
            rank = "🥇 Майстер історії"
        elif percent >= 40:
            rank = "🥈 Молодий дослідник"
        else:
            rank = "📚 Учень історії"

    bot.send_message(
        message.chat.id,
        f"🏆 ТВОЄ ЗВАННЯ\n\n{rank}\n\n"
        "Проходь більше вікторин, щоб покращувати свої результати!",
        reply_markup=main_menu()
    )


# =====================================
# ПРО БОТА
# =====================================

def about_bot(message):

    text = (
        "🇺🇦 HISTORY UA\n\n"
        "Освітній Telegram-бот для вивчення історії України.\n\n"
        "✨ МОЖЛИВОСТІ:\n\n"
        "🎯 Інтерактивні вікторини\n"
        "📊 Особиста статистика\n"
        "📚 Історична бібліотека\n"
        "🧠 Цікаві факти\n"
        "🏆 Система звань\n"
        "💾 Збереження результатів\n"
        "🌐 Wikipedia API\n"
        "📝 Журнал подій\n\n"
        "Вивчай історію України разом зі мною! 💙💛"
    )

    bot.send_message(
        message.chat.id,
        text,
        reply_markup=main_menu()
    )


# =====================================
# КНОПКИ ГОЛОВНОГО МЕНЮ
# =====================================

@bot.message_handler(
    func=lambda message: message.text == "🎯 Почати вікторину"
)
def quiz_button(message):
    start_quiz(message.chat.id, message.from_user.id)


@bot.message_handler(
    func=lambda message: message.text == "📊 Моя статистика"
)
def stats_button(message):
    show_stats(message)


@bot.message_handler(
    func=lambda message: message.text == "🧠 Цікавий факт"
)
def fact_button(message):
    show_fact(message)


@bot.message_handler(
    func=lambda message: message.text == "📚 Історична бібліотека"
)
def history_button(message):
    show_history(message)


@bot.message_handler(
    func=lambda message: message.text == "🏆 Мій рейтинг"
)
def rank_button(message):
    show_rank(message)


@bot.message_handler(
    func=lambda message: message.text == "ℹ️ Про бота"
)
def about_button(message):
    about_bot(message)


# =====================================
# КОМАНДИ
# =====================================

@bot.message_handler(commands=["quiz"])
def quiz_command(message):
    start_quiz(message.chat.id, message.from_user.id)


@bot.message_handler(commands=["stats"])
def stats_command(message):
    show_stats(message)


@bot.message_handler(commands=["fact"])
def fact_command(message):
    show_fact(message)


@bot.message_handler(commands=["help"])
def help_command(message):

    bot.send_message(
        message.chat.id,
        "Доступні команди:\n\n"
        "/start — головне меню\n"
        "/quiz — почати вікторину\n"
        "/stats — статистика\n"
        "/fact — цікавий факт\n"
        "/help — допомога",
        reply_markup=main_menu()
    )


# =====================================
# ЗАПУСК БОТА
# =====================================

if __name__ == "__main__":

    init_db()

    logger.info("HistoryUA успішно запущений!")

    print("🇺🇦 HistoryUA успішно запущений!")

    bot.infinity_polling(
        skip_pending=True,
        timeout=30,
        long_polling_timeout=30
    )

