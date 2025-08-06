import logging
import requests
import os
from dotenv import load_dotenv
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, ContextTypes, filters
from langchain.llms import OpenAI

load_dotenv()

TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)


def generate_mermaid_code(prompt: str) -> str:
    llm = OpenAI(openai_api_key=OPENAI_API_KEY, temperature=0.2)
    system_prompt = (
        "Ты помощник, который по описанию пользователя создает только код диаграммы на языке Mermaid DSL. "
        "Не добавляй никаких пояснений, только код между тройными обратными кавычками."
    )
    full_prompt = f"{system_prompt}\nОписание: {prompt}\nОтвет:"
    response = llm(full_prompt)
    import re
    match = re.search(r"```mermaid\s*(.*?)```", response, re.DOTALL)
    if match:
        return match.group(1).strip()
    else:
        return response.strip()


def render_mermaid_via_kroki(mermaid_code: str) -> bytes:
    url = "https://kroki.io/mermaid/png"
    headers = {"Content-Type": "text/plain"}
    response = requests.post(url, data=mermaid_code.encode("utf-8"), headers=headers)
    response.raise_for_status()
    return response.content


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_prompt = update.message.text
    await update.message.reply_text("Генерирую диаграмму, пожалуйста, подождите...")
    try:
        mermaid_code = generate_mermaid_code(user_prompt)
        image_bytes = render_mermaid_via_kroki(mermaid_code)
        await update.message.reply_photo(photo=image_bytes, caption="Ваша диаграмма:")
    except Exception as e:
        logging.exception("Ошибка при генерации диаграммы")
        await update.message.reply_text(f"Произошла ошибка: {e}")


def main():
    app = ApplicationBuilder().token(TELEGRAM_TOKEN).build()
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    print("Бот запущен!")
    app.run_polling()

if __name__ == "__main__":
    main()