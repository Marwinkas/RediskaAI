import logging
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, filters
from config import BOT_TOKEN

# Импортируем хендлеры из файла handlers.py
from handlers import (
    create_command, choose_command, select_type, set_command,
    credit_middleware, handle_credit, handle_roll, handle_farm, handle_build_farm,
    rediskameme_command, random_cat_pic, gif, ascii_command,
    anekdot, meme, info, off_command, add_money, set_currency, balance,
    unified_handler
)

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)

if __name__ == "__main__":
    app = ApplicationBuilder().token(BOT_TOKEN).build()

    # --- Экономика и Админка ---
    app.add_handler(CommandHandler("set_currency", set_currency))
    app.add_handler(CommandHandler("add", add_money))
    # app.add_handler(MessageHandler(filters.Regex("^баланс$"), balance)) # Если нужен текстовый триггер
    app.add_handler(CommandHandler("credit", handle_credit))
    app.add_handler(CommandHandler("roll", handle_roll))
    app.add_handler(CommandHandler("off", off_command))
    
    # --- Ферма ---
    # Ферму ты вызываешь через текстовый триггер в unified_handler или добавь отдельные CommandHandler, если нужно
    
    # --- Кастомные команды ---
    app.add_handler(CommandHandler("createcommand", create_command))
    app.add_handler(CommandHandler("choosecommand", choose_command))
    app.add_handler(CommandHandler("selecttype", select_type))
    app.add_handler(CommandHandler("setcommand", set_command))

    # --- Медиа и Фан ---
    app.add_handler(CommandHandler("rediskameme", rediskameme_command))
    app.add_handler(CommandHandler("randomcatpic", random_cat_pic))
    app.add_handler(CommandHandler("gif", gif))
    app.add_handler(CommandHandler("ascii", ascii_command))
    app.add_handler(CommandHandler("anekdot", anekdot))
    app.add_handler(CommandHandler("meme", meme))
    app.add_handler(CommandHandler("info", info))

    # --- Общие обработчики ---
    # Middleware для кредитов (срабатывает на все сообщения)
    app.add_handler(MessageHandler(filters.ALL, credit_middleware), group=-1)
    
    # Единый обработчик текста (кастомные команды, пасты, статистика, триггеры фермы)
    app.add_handler(MessageHandler(filters.TEXT & (~filters.COMMAND), unified_handler))

    print("✅ RediskaSama is alive and modular!")
    app.run_polling()