import json
import os
from config import *

# === УНИВЕРСАЛЬНЫЕ ЗАГРУЗЧИКИ ===

def load_json(filepath, default=None):
    if default is None: default = {}
    if not os.path.exists(filepath):
        return default
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return default

def save_json(filepath, data):
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

# === СПЕЦИФИЧЕСКИЕ ФУНКЦИИ (Обертки) ===

def load_users(): return load_json(USERS_FILE)
def save_users(data): save_json(USERS_FILE, data)

def load_chat_settings(): return load_json(CHAT_SETTINGS_FILE)
def save_chat_settings(data): save_json(CHAT_SETTINGS_FILE, data)

def load_pasta_storage(): return load_json(PASTA_FILE)
def save_pasta_storage(data): save_json(PASTA_FILE, data)

def load_commands_data(): return load_json(DATA_FILE)
def save_commands_data(data): save_json(DATA_FILE, data)

def load_currency_data(): 
    data = load_json(CURRENCY_FILE, {"chats": {}})
    if "chats" not in data: data["chats"] = {}
    return data
def save_currency_data(data): save_json(CURRENCY_FILE, data)

def get_history_path(chat_id):
    return os.path.join(HISTORY_DIR, f"{chat_id}.json")

def load_history(chat_id): return load_json(get_history_path(chat_id), [])
def save_history(chat_id, history): save_json(get_history_path(chat_id), history)