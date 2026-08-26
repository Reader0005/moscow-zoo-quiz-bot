import logging
import os
from pathlib import Path

from dotenv import load_dotenv
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import (
    ApplicationBuilder,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
)

from data.quiz_data import QUESTIONS, ANIMALS

load_dotenv()
TOKEN = os.getenv("BOT_TOKEN")
CONTACT = os.getenv("CONTACT", "@your_username")
BOT_USERNAME = os.getenv("BOT_USERNAME", "your_bot_username")

logging.basicConfig(
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

user_data = {}


def main_menu():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🐾 Начать викторину", callback_data="start_quiz")],
        [InlineKeyboardButton("ℹ️ Как это работает", callback_data="help")],
    ])


def question_keyboard(question):
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(answer["text"], callback_data=f"answer:{answer['id']}")]
        for answer in question["answers"]
    ])


def result_keyboard():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("💚 Узнать об опеке", callback_data="care")],
        [InlineKeyboardButton("📤 Поделиться результатом", callback_data="share")],
        [InlineKeyboardButton("👤 Связаться с сотрудником", callback_data="contact")],
        [InlineKeyboardButton("🔄 Попробовать ещё раз", callback_data="start_quiz")],
        [InlineKeyboardButton("⭐ Оставить отзыв", callback_data="feedback")],
    ])


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_data[update.effective_user.id] = {"scores": {}, "question": 0, "result": None}
    text = (
        "🐾 <b>Какое у вас тотемное животное?</b>\n\n"
        "Ответьте на несколько вопросов — и я подберу животное, "
        "которое лучше всего совпадает с вашим характером.\n\n"
        "Вопросы вдохновлены особенностями животных и идеей программы опеки Московского зоопарка."
    )
    await update.message.reply_text(text, parse_mode="HTML", reply_markup=main_menu())


async def send_question(query, user_id):
    state = user_data.setdefault(user_id, {"scores": {}, "question": 0, "result": None})
    index = state["question"]
    if index >= len(QUESTIONS):
        await finish(query, user_id)
        return
    q = QUESTIONS[index]
    await query.edit_message_text(
        f"<b>Вопрос {index + 1} из {len(QUESTIONS)}</b>\n\n{q['text']}",
        parse_mode="HTML",
        reply_markup=question_keyboard(q),
    )


async def finish(query, user_id):
    state = user_data[user_id]
    animal_id = max(state["scores"], key=state["scores"].get)
    animal = ANIMALS[animal_id]
    state["result"] = animal_id

    share_text = (
        f"Моё тотемное животное в Московском зоопарке — {animal['name']}! "
        f"Узнай своё: https://t.me/{BOT_USERNAME}"
    )

    text = (
        f"🎉 <b>Ваш результат</b>\n\n"
        f"🐾 <b>{animal['name']}</b>\n\n"
        f"{animal['description']}\n\n"
        f"💡 <b>Интересный факт:</b> {animal['fact']}\n\n"
        f"Если хотите узнать больше о программе «Возьми животное под опеку», "
        f"нажмите кнопку ниже."
    )
    await query.edit_message_text(text, parse_mode="HTML", reply_markup=result_keyboard())


async def button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = update.effective_user.id

    if query.data == "start_quiz":
        user_data[user_id] = {"scores": {}, "question": 0, "result": None}
        await send_question(query, user_id)
        return

    if query.data == "help":
        await query.edit_message_text(
            "ℹ️ <b>Как это работает</b>\n\n"
            "Вы отвечаете на вопросы. Каждый ответ добавляет баллы одному или нескольким "
            "животным. В конце бот выбирает животное с наибольшим количеством баллов.\n\n"
            "Можно пройти викторину заново в любое время.",
            parse_mode="HTML",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("🐾 Начать", callback_data="start_quiz")]
            ]),
        )
        return

    if query.data == "care":
        await query.edit_message_text(
            "💚 <b>Программа «Возьми животное под опеку»</b>\n\n"
            "Опека — это способ поддержать заботу о животных и развитие зоопарка. "
            "Участником программы может стать как частное лицо, так и организация.\n\n"
            "Подробнее о программе можно узнать на официальном сайте Московского зоопарка:\n"
            "https://moscowzoo.ru/guardianship",
            parse_mode="HTML",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("🔄 Пройти ещё раз", callback_data="start_quiz")]
            ]),
        )
        return

    if query.data == "share":
        state = user_data.get(user_id, {})
        animal_id = state.get("result")
        animal = ANIMALS.get(animal_id)
        if not animal:
            await query.edit_message_text("Сначала пройдите викторину.", reply_markup=main_menu())
            return
        text = (
            f"🐾 Моё тотемное животное — {animal['name']}!\n\n"
            f"Узнай своё тотемное животное: https://t.me/{BOT_USERNAME}"
        )
        await query.message.reply_text(
            "📤 Скопируйте текст ниже и отправьте друзьям или опубликуйте в соцсетях:\n\n" + text
        )
        return

    if query.data == "contact":
        state = user_data.get(user_id, {})
        animal_id = state.get("result")
        animal = ANIMALS.get(animal_id)
        result = animal["name"] if animal else "результат ещё не получен"
        await query.message.reply_text(
            f"👤 Для вопросов о программе опеки свяжитесь с сотрудником: {CONTACT}\n\n"
            f"Результат вашей викторины: {result}"
        )
        return

    if query.data == "feedback":
        await query.message.reply_text(
            "⭐ Спасибо за обратную связь!\n\n"
            "Напишите следующим сообщением, что вам понравилось или что стоит улучшить. "
            "Для учебной версии сообщение можно сохранить в логах бота."
        )
        context.user_data["waiting_feedback"] = True
        return

    if query.data.startswith("answer:"):
        answer_id = query.data.split(":", 1)[1]
        state = user_data.setdefault(user_id, {"scores": {}, "question": 0, "result": None})
        question = QUESTIONS[state["question"]]

        selected = next(a for a in question["answers"] if a["id"] == answer_id)
        for animal_id, points in selected["scores"].items():
            state["scores"][animal_id] = state["scores"].get(animal_id, 0) + points

        state["question"] += 1
        await send_question(query, user_id)


async def text_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if context.user_data.get("waiting_feedback"):
        context.user_data["waiting_feedback"] = False
        logger.info("Feedback from %s: %s", update.effective_user.id, update.message.text)
        await update.message.reply_text(
            "Спасибо! Отзыв принят ⭐\n\n"
            "Вы можете пройти викторину ещё раз командой /start."
        )
    else:
        await update.message.reply_text(
            "Используйте кнопки бота или команду /start, чтобы начать викторину."
        )


async def error_handler(update, context):
    logger.exception("Bot error: %s", context.error)


def run():
    if not TOKEN:
        raise RuntimeError("BOT_TOKEN is not set. Add it to .env")

    app = ApplicationBuilder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(button))
    app.add_handler(__import__("telegram.ext", fromlist=["MessageHandler"]).MessageHandler(
        __import__("telegram.ext", fromlist=["filters"]).filters.TEXT & ~__import__("telegram.ext", fromlist=["filters"]).filters.COMMAND,
        text_message,
    ))
    app.add_error_handler(error_handler)

    logger.info("Bot started")
    app.run_polling()


if __name__ == "__main__":
    run()
