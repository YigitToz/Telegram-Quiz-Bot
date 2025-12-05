import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes
import threading
import time
import asyncio

# Enable logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=logging.INFO
)
logger = logging.getLogger(__name__)

# Questions and answers for the quiz
QUESTIONS = [
    {"question": "What is 2+1?", "options": ["3", "4", "6", "9"], "answer": 0},
    {"question": "What is 5+5?", "options": ["9", "10", "11", "12"], "answer": 1},
    # Add more questions as needed
]

LEADERBOARD = {}
CURRENT_QUESTION = 0
QUESTION_TIMER = 10
PARTICIPANTS_ANSWERED = set()
LOCK = threading.Lock()

# Start command handler
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    await context.bot.send_message(chat_id=chat_id, text="Welcome to the QuizBot! Get ready for the quiz.")
    await send_question(context, chat_id)

# Send a question to the participants
async def send_question(context: ContextTypes.DEFAULT_TYPE, chat_id):
    global CURRENT_QUESTION, PARTICIPANTS_ANSWERED
    if CURRENT_QUESTION < len(QUESTIONS):
        question_data = QUESTIONS[CURRENT_QUESTION]
        keyboard = [
            [InlineKeyboardButton(option, callback_data=str(index)) for index, option in enumerate(question_data["options"])]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await context.bot.send_message(
            chat_id=chat_id,
            text=f"Question {CURRENT_QUESTION + 1}: {question_data['question']}",
            reply_markup=reply_markup
        )
        PARTICIPANTS_ANSWERED.clear()
        threading.Timer(QUESTION_TIMER, lambda: end_question(context, chat_id)).start()
    else:
        await end_quiz(context, chat_id)

# Handle answer submissions
async def button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global LEADERBOARD, PARTICIPANTS_ANSWERED, CURRENT_QUESTION
    query = update.callback_query
    user_id = query.from_user.id
    user_name = query.from_user.first_name

    if user_id in PARTICIPANTS_ANSWERED:
        await query.answer("You have already answered this question.")
        return

    PARTICIPANTS_ANSWERED.add(user_id)
    await query.answer("Answer received!")

    with LOCK:
        if int(query.data) == QUESTIONS[CURRENT_QUESTION]["answer"]:
            if user_id not in LEADERBOARD:
                LEADERBOARD[user_id] = {"name": user_name, "score": 0, "time": time.time()}
            LEADERBOARD[user_id]["score"] += 1
            LEADERBOARD[user_id]["time"] = time.time()

# End the current question
def end_question(context: ContextTypes.DEFAULT_TYPE, chat_id):
    global CURRENT_QUESTION
    CURRENT_QUESTION += 1
    context.application.create_task(send_question(context, chat_id))

# End the quiz and display the leaderboard
async def end_quiz(context: ContextTypes.DEFAULT_TYPE, chat_id):
    global LEADERBOARD
    leaderboard_sorted = sorted(LEADERBOARD.values(), key=lambda x: (-x["score"], x["time"]))
    leaderboard_text = "\n".join(
        [f"{i+1}. {entry['name']} - Score: {entry['score']}" for i, entry in enumerate(leaderboard_sorted)]
    )
    await context.bot.send_message(
        chat_id=chat_id, text=f"Quiz finished!\n\nLeaderboard:\n{leaderboard_text}"
    )

# Main function to start the bot
async def main():
    application = Application.builder().token("YOUR TELEGRAM TOKEN HERE").build()

    application.add_handler(CommandHandler("start", start))
    application.add_handler(CallbackQueryHandler(button))

    # Start the bot components manually as suggested
    await application.initialize()
    await application.start()
    await application.updater.start_polling()

    # Block the program until interrupted
    try:
        await asyncio.Future()  # Keeps the bot running
    finally:
        await application.updater.stop()
        await application.stop()
        await application.shutdown()

if __name__ == "__main__":
    asyncio.run(main())