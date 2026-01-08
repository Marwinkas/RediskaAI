import requests
from bs4 import BeautifulSoup 
import urllib.parse
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes
from io import BytesIO
from PIL import Image
from transformers import pipeline
import torch
import json
import os
from collections import deque
from telegram import Update, Message
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes, MessageHandler, filters
import random
import re
from transformers import AutoTokenizer
from transformers import AutoModelForCausalLM, AutoTokenizer, GenerationConfig
from transformers import WhisperProcessor, WhisperForConditionalGeneration
import subprocess
import tempfile
import os
import asyncio
import warnings
warnings.filterwarnings("ignore", category=UserWarning, module="bitsandbytes")
repo_name = "IlyaGusev/saiga_llama3_8b"
device = "cuda" if torch.cuda.is_available() else "cpu"
tokenizer = AutoTokenizer.from_pretrained(repo_name, use_fast=True)
model = None
model = AutoModelForCausalLM.from_pretrained(
        repo_name,
        load_in_8bit=True,
        torch_dtype=torch.bfloat16,
        device_map="auto"
)
model.eval()
generation_config = GenerationConfig.from_pretrained(repo_name)

@torch.inference_mode()
def generate_response(text: str, blacklist_names: set[str]) -> str:
    text = text[-8192:]
    prompt = f"system:Ты — Редиска, милая девущка, которая шутит шутки \n\n{text}\nbot:"
    
    print("DEBUG: Prompt for generation:\n", prompt)  # <-- Отладочный вывод prompt
    input_ids = tokenizer(prompt, return_tensors="pt").input_ids.to(device)

    output_ids = model.generate(
        input_ids,
        max_new_tokens=256,
        temperature=0.85,
        top_p=0.9,
        top_k=40,
        repetition_penalty=1.1,
        do_sample=True,
        pad_token_id=tokenizer.eos_token_id
    )

    generated_text = tokenizer.decode(output_ids[0], skip_special_tokens=True)

    if "bot:" in generated_text:
        parts = generated_text.split("bot:")
        bot_text = parts[-1]
        if "user:" in bot_text:
            bot_text = bot_text.split("user:")[0]
        bot_text = bot_text.strip()
    else:
        bot_text = generated_text.strip()

    # Разбиваем на строки, ищем, с какой строки начинается ник из blacklist_names
    lines = bot_text.splitlines()

    # Поиск первой строки, где ник из blacklist
    cut_index = len(lines)  # если не нашли — оставим весь текст
    for i, line in enumerate(lines):
        if ":" in line:
            speaker = line.split(":")[0].strip()
            if speaker in blacklist_names:
                cut_index = i
                print(f"DEBUG: Detected blacklisted speaker '{speaker}' at line {i}, truncating output.")
                break

    # Возвращаем текст только до строки с чужим ником
    allowed_lines = lines[:cut_index]
    final_text = "\n".join(allowed_lines).strip()

    return final_text

# Твой список разрешённых доменов
ALLOWED_DOMAINS = [
    "wikipedia.org",
    "store.steampowered.com",
    "fandom.com",
    "vidal.ru",
    "rlsnet.ru",
    "mail.ru",
    "cyclowiki.org",
    "reddit.com"
]

def clean_query(query):
    return query.encode('utf-8', 'ignore').decode('utf-8')

def is_allowed_url(url):
    try:
        parsed = urllib.parse.urlparse(url)
        netloc = parsed.netloc.lower()
        for domain in ALLOWED_DOMAINS:
            if netloc == domain or netloc.endswith("." + domain):
                return True
        return False
    except Exception:
        return False
from duckduckgo_search import DDGS
import urllib.parse
GOOGLE_API_KEY = "AIzaSyDY9xrJZxVyxcGw5cFBSAVAz4XwwPyevLQ"
GOOGLE_CSE_ID = "a1041a28b78284247"  # твой Search Engine ID

def google_search(query, max_results=3):
    url = "https://www.googleapis.com/customsearch/v1"
    params = {
        "key": GOOGLE_API_KEY,
        "cx": GOOGLE_CSE_ID,
        "q": query,
        "num": max_results
    }
    
    try:
        r = requests.get(url, params=params, timeout=10)
        r.raise_for_status()
        data = r.json()
    except Exception as e:
        print(f"Ошибка запроса Google Custom Search: {e}")
        return []

    links = []
    items = data.get("items", [])
    if not items:
        print("Нет результатов в Google Custom Search API.")
        return []

    for item in items:
        link = item.get("link")
        if link and is_allowed_url(link):
            links.append(link)
    return links

def get_page_text(url):
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/115.0.0.0 Safari/537.36"
        )
    }
    try:
        response = requests.get(url, headers=headers, timeout=5)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, 'html.parser')
        
        selector = None
        if "wikipedia.org" in url:
            selector = "#mw-content-text"
        elif "store.steampowered.com" in url:
            selector = ".game_area_description"
        elif url.endswith("fandom.com") or "fandom.com" in urllib.parse.urlparse(url).netloc:
            selector = ".mw-content-ltr"
        elif "vidal.ru" in url:
            selector = ".more-info"
        elif "rlsnet.ru" in url:
            selector = ".tn__desc_update"
        elif "health.mail.ru" in url:
            selector = "main"  # используем тег <main>
        elif "cyclowiki.org" in url:
            selector = ".mw-content-text"
        elif "reddit.com" in url:
            selector = ".main-content"
        if selector:
            content = soup.select_one(selector)
            if content:
                text = content.get_text(separator=' ', strip=True)
            else:
                text = soup.get_text(separator=' ', strip=True)
        else:
            text = soup.get_text(separator=' ', strip=True)
        
        return text[:2500]
    except Exception as e:
        return f"Ошибка при загрузке {url}: {e}"

# Обработчик команды /search
async def search_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("Пожалуйста, укажите запрос после команды, например:\n/search Python")
        return
    
    query = " ".join(context.args)
    await update.message.reply_text(f"Ищем по запросу: {query}...\nЭто может занять несколько секунд.")
    
    try:
        urls = google_search(query, max_results=3)
        if not urls:
            await update.message.reply_text("Не найдено результатов на разрешённых сайтах.")
            return
        
        combined_texts = []
        for i, url in enumerate(urls, 1):
            text = get_page_text(url)
            combined_texts.append(f"Источник {i}: {url}\n{text}")
        
        full_text = "\n\n".join(combined_texts)
        prompt_for_bot = f"Дай ответ на вопрос:'{query}', вот тебе источники:\n\n{full_text}"
        
        # blacklist_names можно передать пустым, если не нужен фильтр
        bot_response = generate_response(prompt_for_bot, blacklist_names=set())
        
        # Ограничим длину сообщения, если нужно
        max_msg_len = 4000
        for start in range(0, len(bot_response), max_msg_len):
            await update.message.reply_text(bot_response[start:start+max_msg_len])
            
    except Exception as e:
        await update.message.reply_text(f"Произошла ошибка: {e}")

if __name__ == "__main__":
    TOKEN = "8117034955:AAFRfWki2AqbNTowxSUUO0UEsqFgVtMYYtU"
    
    application = ApplicationBuilder().token(TOKEN).build()
    
    application.add_handler(CommandHandler("search", search_command))

    print("Бот запущен...")
    application.run_polling()
