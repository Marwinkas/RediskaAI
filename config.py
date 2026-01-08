import os

# --- ТОКЕНЫ (Вставь свои!) ---
BOT_TOKEN = "ТВОЙ_ТОКЕН_ТЕЛЕГРАМ"
GIPHY_API_KEY = "ТВОЙ_ТОКЕН_GIPHY"

# --- ФАЙЛЫ ---
DATA_FILE = "commands.json"
HISTORY_DIR = "chat_histories"
PASTA_FILE = "pasta_storage.json"
CHAT_SETTINGS_FILE = "chat_settings.json"
USERS_FILE = "users.json"
CURRENCY_FILE = "currency.json"

# --- КОНСТАНТЫ ---
ASCII_CHARS = "@%#*+=-:. "
SLOT_SYMBOLS = ["🍒", "🍋", "🍇", "🍉", "⭐", "🔔", "💎", "❤️"]
FARM_DELAY_HOURS = 4
CREDIT_PERCENT = 0.2
CREDIT_TIME_HOURS = 24
BUILD_COST = 100

SEASON_DATES = {
    "весны": (3, 1),
    "лета": (6, 1),
    "осени": (9, 1),
    "зимы": (12, 1),
}

# Создаем папки, если их нет
os.makedirs(HISTORY_DIR, exist_ok=True)
os.makedirs('downloads', exist_ok=True)