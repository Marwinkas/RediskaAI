import random
import asyncio
import aiohttp
import logging
from datetime import datetime, timedelta
from telegram import Update, InputFile
from telegram.ext import ContextTypes
from telegram.constants import ChatAction

# Импорты наших модулей
from config import *
from storage import *
from media_utils import * # Глобальные переменные для рантайма
editing_command = {}
commands_data = load_commands_data() # Загружаем сразу при старте

if os.path.exists(DATA_FILE):
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        commands_data = json.load(f)
else:
    commands_data = {}
# Храним текущие редактируемые команды для пользователей
def save_datas():
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(commands_data, f, ensure_ascii=False, indent=2)

async def create_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = str(update.effective_chat.id)
    if len(context.args) < 2:
        await update.message.reply_text("Использование: /createcommand <имя_команды> <триггер>")
        return
    
    name = context.args[0]
    trigger = context.args[1]

    if chat_id not in commands_data:
        commands_data[chat_id] = {}

    commands_data[chat_id][name] = {
        "trigger": trigger,
        "type": None,
        "content": None
    }
    save_datas()

    await update.message.reply_text(f"Команда '{name}' создана с триггером '{trigger}'.")
async def choose_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = str(update.effective_chat.id)
    if len(context.args) < 1:
        await update.message.reply_text("Использование: /choosecommand <имя_команды>")
        return
    
    name = context.args[0]
    if chat_id not in commands_data or name not in commands_data[chat_id]:
        await update.message.reply_text("Команда не найдена.")
        return

    editing_command[update.effective_user.id] = name
    await update.message.reply_text(f"Вы редактируете команду '{name}'.")
async def select_type(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    chat_id = str(update.effective_chat.id)

    if user_id not in editing_command:
        await update.message.reply_text("Сначала выберите команду через /choosecommand")
        return

    if len(context.args) < 1:
        await update.message.reply_text("Использование: /selecttype <текстовая|изображение|гифка|ответ>")
        return
    
    type_name = context.args[0].lower()
    if type_name not in ["текстовая", "изображение", "гифка","ответ"]:
        await update.message.reply_text("Тип должен быть: текстовая, изображение или гифка.")
        return

    name = editing_command[user_id]
    commands_data[chat_id][name]["type"] = type_name
    save_datas()

    await update.message.reply_text(f"Тип команды '{name}' установлен как '{type_name}'.")
async def set_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    chat_id = str(update.effective_chat.id)

    if user_id not in editing_command:
        await update.message.reply_text("Сначала выберите команду через /choosecommand")
        return

    if not context.args:
        await update.message.reply_text("Использование: /setcommand <содержимое>")
        return
    
    content = " ".join(context.args)
    name = editing_command[user_id]
    commands_data[chat_id][name]["content"] = content
    save_datas()

    await update.message.reply_text(f"Содержимое команды '{name}' обновлено.")
async def off_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = str(update.effective_chat.id)

    if not context.args:
        await update.message.reply_text("Укажи функцию для отключения, например: /off ферма")
        return

    feature = context.args[0].lower()

    settings = load_chat_settings()
    if chat_id not in settings:
        settings[chat_id] = {"disabled_features": []}

    disabled = settings[chat_id]["disabled_features"]

    if feature in disabled:
        await update.message.reply_text(f"Функция «{feature}» уже отключена.")
    else:
        disabled.append(feature)
        save_chat_settings(settings)
        await update.message.reply_text(f"Функция «{feature}» отключена в этом чате.")        
        
async def on_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = str(update.effective_chat.id)

    if not context.args:
        await update.message.reply_text("Укажи функцию для включения, например: /on ферма")
        return

    feature = context.args[0].lower()

    settings = load_chat_settings()
    if chat_id not in settings:
        settings[chat_id] = {"disabled_features": []}

    disabled = settings[chat_id]["disabled_features"]

    if feature not in disabled:
        await update.message.reply_text(f"Функция «{feature}» уже включена.")
    else:
        disabled.remove(feature)
        save_chat_settings(settings)
        await update.message.reply_text(f"Функция «{feature}» включена в этом чате.")   
async def rediskameme_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    reply = update.message.reply_to_message
    if not reply or (not reply.photo and not reply.sticker and not reply.animation and not reply.video):
        await update.message.reply_text("Используйте /rediskameme <верхний текст>|<нижний текст> в ответ на изображение, видео или стикер.")
        return

    if not context.args:
        await update.message.reply_text("Укажи текст в формате: /rediskameme Верх | Низ")
        return

    input_text = " ".join(context.args)
    parts = input_text.split("|", 1)
    top_text = parts[0].strip()
    bottom_text = parts[1].strip() if len(parts) > 1 else ""

    file_id = None
    file_ext = None
    is_gif = False
    is_animation = False
    is_video = False
    is_tgs = False

    if reply.photo:
        file_id = reply.photo[-1].file_id
        file_ext = "png"
    elif reply.sticker:
        file_id = reply.sticker.file_id
        if reply.sticker.is_video:
            # Animated stickers are webm now, not tgs
            is_animation = True
            file_ext = "webm"
        else:
            file_ext = "webp"
    elif reply.animation:
        file_id = reply.animation.file_id
        file_ext = "gif"
        is_animation = True
    elif reply.video:
        file_id = reply.video.file_id
        # Можно использовать оригинальное расширение или mp4
        # По умолчанию mp4
        file_ext = "mp4"
        is_video = True
    else:
        await update.message.reply_text("Поддерживаются только изображения, видео, анимации и стикеры.")
        return

    file_path = ""
    meme_path = ""
    try:
        file = await context.bot.get_file(file_id)
        os.makedirs('downloads', exist_ok=True)

        file_path = os.path.join('downloads', f"{file_id}.{file_ext}")
        await file.download_to_drive(file_path)

        if is_tgs:
            await update.message.reply_text("Поддержка анимированных стикеров (.tgs) пока не реализована.")
            return

        if is_video:
            meme_path = draw_meme_video_ffmpeg(file_path, top_text, bottom_text)
            with open(meme_path, 'rb') as vid:
                await update.message.reply_video(video=vid)

        elif is_animation:
            # В зависимости от расширения файла (gif или webm)
            if file_ext == "gif":
                meme_path = draw_meme_ffmpeg(file_path, top_text, bottom_text)
            else:
                # Для webm анимированных стикеров
                meme_path = draw_meme_webm_sticker(file_path, top_text, bottom_text)

            with open(meme_path, 'rb') as animation_file:
                await update.message.reply_animation(animation=animation_file)

        else:
            meme_path = draw_meme(file_path, top_text, bottom_text)
            with open(meme_path, 'rb') as img:
                if meme_path.lower().endswith('.gif'):
                    await update.message.reply_animation(animation=img)
                else:
                    await update.message.reply_photo(photo=img)

    except Exception as e:
        print(f"[ERROR][meme] {e}")
        await update.message.reply_text("Не получилось создать мем...")
    finally:
        for path in [file_path, meme_path]:
            if path and os.path.exists(path):
                os.remove(path)
def can_farm(user_data):
    last_time_str = user_data.get("last_farm")
    if not last_time_str:
        return True
    last_time = datetime.fromisoformat(last_time_str)
    return datetime.utcnow() >= last_time + timedelta(hours=FARM_DELAY_HOURS)
async def rediskacute_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    reply = update.message.reply_to_message
    if not reply or (not reply.photo and not reply.sticker):
        await update.message.reply_text("Используйте /rediskacute в ответ на изображение или стикер (.webp), чтобы я оценила его милоту.")
        return

    if reply.photo:
        file_id = reply.photo[-1].file_id
        file_ext = "jpg"
    elif reply.sticker:
        if not reply.sticker.is_animated and not reply.sticker.is_video:
            file_id = reply.sticker.file_id
            file_ext = "webp"
        else:
            await update.message.reply_text("Анимированные или видео-стикеры не поддерживаются.")
            return
    else:
        await update.message.reply_text("Поддерживаются только изображения и стикеры.")
        return

    file = await context.bot.get_file(file_id)
    os.makedirs('downloads', exist_ok=True)
    file_path = os.path.join('downloads', f"{file_id}.{file_ext}")

    try:
        await file.download_to_drive(file_path)

        with Image.open(file_path) as img:
            if img.mode != 'RGB':
                img = img.convert('RGB')

            # Заглушка: случайная милота
            rating = rate_cuteness(img)

        await update.message.chat.send_action(ChatAction.TYPING)

        if rating >= 90:
            comment = "О боже, это *ультра мило*!"
        elif rating >= 75:
            comment = "Это очень мило!"
        elif rating >= 50:
            comment = "Довольно мило."
        elif rating >= 30:
            comment = "Ну, что-то есть..."
        else:
            comment = "Милоты не обнаружено."

        await update.message.reply_text(f"Милота картинки: {rating}/100\n{comment}", parse_mode="Markdown")
    except Exception as e:
        print(f"[ERROR][Cuteness rating] {e}")
        await update.message.reply_text("Ошибка при попытке оценить милоту изображения.")
    finally:
        if os.path.exists(file_path):
            os.remove(file_path)
SLOT_SYMBOLS = ["🍒", "🍋", "🍇", "🍉", "⭐", "🔔", "💎", "❤️"]
def check_credit(user_id, users):
    """Проверяет и списывает кредит, если время пришло."""
    user_data = users.get(user_id)
    if not user_data or "credit" not in user_data:
        return False

    credit_info = user_data["credit"]
    taken_time = datetime.fromisoformat(credit_info["time"])
    if datetime.utcnow() >= taken_time + timedelta(hours=CREDIT_TIME_HOURS):
        debt = int(credit_info["amount"] * (1 + CREDIT_PERCENT))
        user_data["points"] -= debt
        del user_data["credit"]  # удаляем кредит после списания
        return debt
    return False
CREDIT_PERCENT = 0.2  # 20% процентов
CREDIT_TIME_HOURS = 24
async def handle_credit(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = str(update.effective_chat.id)
    if is_feature_disabled(chat_id, "кредит"):
        return

    user_id = str(update.effective_user.id)
    users = load_users()
    user_data = users.get(user_id, {"points": 0})
    if user_data["points"] < 0:
            await update.message.reply_text("❌ У тебя меньше 0 очков. Нужно хотя бы немного, чтобы взять кредит.")
            return

    # Проверка на активный кредит
    if "credit" in user_data:
        await update.message.reply_text("❌ У тебя уже есть непогашенный кредит!")
        return

    # Проверка аргументов
    if not context.args or not context.args[0].isdigit():
        await update.message.reply_text("💳 Используй: /credit <сумма>")
        return

    amount = int(context.args[0])
    if amount <= 0:
        await update.message.reply_text("❌ Сумма должна быть больше нуля.")
        return

    # Выдаём кредит и сохраняем в JSON
    user_data["points"] += amount
    user_data["credit"] = {
        "amount": amount,
        "time": datetime.utcnow().isoformat()
    }
    users[user_id] = user_data
    save_users(users)

    await update.message.reply_text(
        f"💳 Ты взял кредит на {amount} очков.\n"
        f"Через {CREDIT_TIME_HOURS}ч будет списано {int(amount*(1+CREDIT_PERCENT))} очков."
    )

# Пример команды с проверкой кредита
BUILD_COST = 100  # цена за улучшение фермы

async def handle_build_farm(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.effective_user.id)
    users = load_users()
    user_data = users.get(user_id, {"points": 0, "last_farm": None, "farm_level": 0})

    if user_data["points"] < BUILD_COST:
        await update.message.reply_text(f"❌ У тебя недостаточно очков для постройки фермы. Нужно {BUILD_COST} очков.")
        return

    user_data["points"] -= BUILD_COST
    user_data["farm_level"] = user_data.get("farm_level", 0) + 1
    users[user_id] = user_data
    save_users(users)

    await update.message.reply_text(
        f"🏗️ Ферма построена! Теперь уровень фермы: {user_data['farm_level']}.\n"
        f"Разброс очков при фарме увеличен!"
    )
async def handle_roll(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = str(update.effective_chat.id)
    if is_feature_disabled(chat_id, "казино"):
        return

    user_id = str(update.effective_user.id)
    users = load_users()
    user_data = users.get(user_id, {"points": 0, "last_farm": None})

    if not context.args or not context.args[0].isdigit():
        await update.message.reply_text("🎰 Используй: /roll <ставка>")
        return

    bet = int(context.args[0])
    if bet <= 0:
        await update.message.reply_text("❌ Ставка должна быть больше нуля.")
        return

    if user_data["points"] < bet:
        await update.message.reply_text("💸 У тебя недостаточно очков для этой ставки.")
        return

    # Снимаем ставку
    user_data["points"] -= bet
    users[user_id] = user_data
    save_users(users)

    # Начальная рамка
    msg = await update.message.reply_text("🎰 Крутим барабаны...")

    slots = ["⬜", "⬜", "⬜"]  # начальное состояние
    spin_time = [1.5, 2.0, 2.5]  # время прокрутки каждого барабана
    start_time = asyncio.get_event_loop().time()

    last_frame = None
    while True:
        now = asyncio.get_event_loop().time()
        done = True
        for i in range(3):
            if now - start_time < spin_time[i]:
                slots[i] = random.choice(SLOT_SYMBOLS)
                done = False

        frame = (
            "╔══════════╗\n"
            f"║ {slots[0]} | {slots[1]} | {slots[2]} ║\n"
            "╚══════════╝"
        )
        text_to_send = f"🎰 Казино Vulkan\n{frame}"

        if text_to_send != last_frame:
            try:
                await msg.edit_text(text_to_send)
                last_frame = text_to_send
            except Exception as e:
                print(f"[WARN] edit_text пропущен: {e}")

        await asyncio.sleep(0.5)  # ← увеличил задержку

        if done:
            break

    # Вычисляем результат
    if slots[0] == slots[1] == slots[2]:
        win = bet * 5
        text = f"💎 Джекпот! {slots[0]} {slots[1]} {slots[2]} — выигрыш {win} очков!"
    elif slots[0] == slots[1] or slots[1] == slots[2] or slots[0] == slots[2]:
        win = bet * 2
        text = f"⭐ Отлично! {' '.join(slots)} — выигрыш {win} очков!"
    else:
        win = 0
        text = f"💔 Проигрыш... {' '.join(slots)}"

    # Записываем баланс
    user_data["points"] += win
    users[user_id] = user_data
    save_users(users)

    frame = (
        "╔══════════╗\n"
        f"║ {slots[0]} | {slots[1]} | {slots[2]} ║\n"
        "╚══════════╝"
    )
    await msg.edit_text(f"🎰 Казино Vulkan\n{frame}\n\n{text}\n💰 Баланс: {user_data['points']} очков.")
async def handle_farm(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = str(update.effective_chat.id)
    if is_feature_disabled(chat_id, "ферма"):
        return

    user_id = str(update.effective_user.id)
    users = load_users()
    user_data = users.get(user_id, {"points": 0, "last_farm": None, "farm_level": 0})

    if not can_farm(user_data):
        next_time = datetime.fromisoformat(user_data["last_farm"]) + timedelta(hours=FARM_DELAY_HOURS)
        remaining = next_time - datetime.utcnow()
        hours, remainder = divmod(int(remaining.total_seconds()), 3600)
        minutes = remainder // 60
        await update.message.reply_text(
            f"🌱 Земля ещё отдыхает... приходи через {hours}ч {minutes}м."
        )
        return

    # Чем выше уровень фермы — тем шире разброс очков
    farm_level = user_data.get("farm_level", 0)
    base_min = 10
    base_max = 50
    # Увеличиваем диапазон на 5 очков сверху и снизу за каждый уровень
    min_points = max(1, base_min - farm_level * 5)
    max_points = base_max + farm_level * 5

    # События на ферме
    events = [
        {"text": "Ты собрал обычный урожай.", "mult": 1.0, "emoji": "🌾"},
        {"text": "Нашёл редкий золотой арбуз!", "mult": 2.5, "emoji": "🍉"},
        {"text": "Сосед помог собрать урожай.", "mult": 1.5, "emoji": "🤝"},
        {"text": "Гусеницы съели часть урожая.", "mult": 0.5, "emoji": "🐛"},
        {"text": "Прошёл дождь, урожай удался!", "mult": 2.0, "emoji": "🌧️"},
        {"text": "Ураган унёс половину урожая.", "mult": 0.3, "emoji": "🌪️"},
    ]
    event = random.choice(events)

    base_points = random.randint(min_points, max_points)
    points = int(base_points * event["mult"])

    user_data["points"] += points
    user_data["last_farm"] = datetime.utcnow().isoformat()
    users[user_id] = user_data
    save_users(users)

    await update.message.reply_text(
        f"{event['emoji']} {event['text']}\n"
        f"Ты получил {points} очков! Теперь у тебя {user_data['points']} очков.\n"
        f"Уровень фермы: {farm_level}."
    )
async def handle_balance(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = str(update.effective_chat.id)
    if is_feature_disabled(chat_id, "баланс"):
        return

    user_id = str(update.effective_user.id)
    users = load_users()
    user_data = users.get(user_id, {"points": 0})

    # Проверка и списание кредита
    if "credit" in user_data:
        credit_info = user_data["credit"]
        taken_time = datetime.fromisoformat(credit_info["time"])
        now = datetime.utcnow()

        # Если пора списывать
        if now >= taken_time + timedelta(hours=CREDIT_TIME_HOURS):
            debt = int(credit_info["amount"] * (1 + CREDIT_PERCENT))
            user_data["points"] -= debt
            if user_data["points"] < 0:
                user_data["points"] = 0
            del user_data["credit"]
            users[user_id] = user_data
            save_users(users)
            await update.message.reply_text(f"💥 Списан долг по кредиту: {debt} очков!")

        else:
            # Показываем обратный отсчёт
            remaining = (taken_time + timedelta(hours=CREDIT_TIME_HOURS)) - now
            hours, remainder = divmod(int(remaining.total_seconds()), 3600)
            minutes = remainder // 60
            debt = int(credit_info["amount"] * (1 + CREDIT_PERCENT))
            await update.message.reply_text(
                f"💰 Твой баланс: {user_data['points']} очков.\n"
                f"💳 Кредит: {credit_info['amount']} очков (долг {debt})\n"
                f"⏳ Осталось до списания: {hours}ч {minutes}м."
            )
            return  # выходим, чтобы не показывать второй раз баланс

    # Если кредита нет — просто баланс
    save_users(users)
    await update.message.reply_text(f"💰 Твой баланс: {user_data['points']} очков.")
# === Unified handler для сообщений ===
async def handle_statistics(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = str(update.effective_chat.id)
    if is_feature_disabled(chat_id, "статистика"):
        return
    chat_id = str(update.effective_chat.id)
    users_all = load_users()

    if chat_id not in users_all or not users_all[chat_id]:
        await update.message.reply_text("Нет данных о пользователях в этом чате.")
        return

    users = users_all[chat_id]

    text = update.message.text.lower()
    now = datetime.utcnow()

    if "сутки" in text:
        period = timedelta(days=1)
        header = "📊 Статистика по общительным пользователям за сутки"
    elif "месяц" in text:
        period = timedelta(days=30)
        header = "📊 Статистика по общительным пользователям за месяц"
    else:
        period = None
        header = "📊 Вся статистика по общительным пользователям"

    filtered_users = []
    total_messages = 0

    for user_id, data in users.items():
        msgs = data.get("messages_count", 0)
        last_msg_str = data.get("last_message")
        username = data.get("username")
        first_name = data.get("first_name")

        if period and last_msg_str:
            try:
                last_msg = datetime.fromisoformat(last_msg_str)
            except Exception:
                last_msg = None
            if not last_msg or last_msg < now - period:
                continue

        if msgs == 0:
            continue

        total_messages += msgs

        custom_nick = data.get("custom_nick")
        if custom_nick:
            display_name = custom_nick
            link = f"tg://openmessage?user_id={user_id}"  # ссылка на пользователя
        elif username:
            display_name = username
            link = f"https://t.me/{username}"
        else:
            display_name = first_name or user_id
            link = f"tg://openmessage?user_id={user_id}"
        filtered_users.append((msgs, display_name, link))

    if not filtered_users:
        await update.message.reply_text("Нет данных за этот период.")
        return

    filtered_users.sort(key=lambda x: x[0], reverse=True)

    lines = []
    for i, (msgs, name, link) in enumerate(filtered_users, 1):
        house_emoji = "🏠 " if i <= 4 else ""
        lines.append(f"{i}. {house_emoji}[{name}]({link}) — {msgs}")

    text_out = header + "\n\n" + "\n".join(lines)
    text_out += f"\n\nВсего сообщений: {total_messages}"

    if len(text_out) > 4000:
        text_out = text_out[:3997] + "..."

    await update.message.reply_markdown(text_out)
async def handle_set_custom_nick(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = str(update.effective_chat.id)
    message = update.message
    chat_id = str(message.chat.id)
    user = message.from_user
    text = message.text.strip()

    # Проверяем, что сообщение начинается с "+ник " (с пробелом)
    if not text.lower().startswith("+ник "):
        return  # Не наша команда

    custom_nick = text[5:].strip()  # Отрезаем "+ник " — 4 символа + пробел = 5

    if not custom_nick:
        await message.reply_text("Пожалуйста, укажите ник после '+ник ', например: +ник МойНик")
        return

    users = load_users()
    if chat_id not in users:
        users[chat_id] = {}

    chat_users = users[chat_id]
    user_id = str(user.id)

    if user_id not in chat_users:
        chat_users[user_id] = {
            "messages_count": 0,
            "last_message": None,
            "username": user.username,
            "first_name": user.first_name,
            "points": 0,
            "custom_nick": None
        }

    chat_users[user_id]["custom_nick"] = custom_nick
    save_users(users)

    await message.reply_text(f"Ваш кастомный ник установлен: {custom_nick}")
def update_user_stats(chat_id, user_id, username, first_name):
    users = load_users()
    if chat_id not in users:
        users[chat_id] = {}

    chat_users = users[chat_id]

    if user_id not in chat_users:
        chat_users[user_id] = {
            "messages_count": 0,
            "last_message": None,
            "username": username,
            "first_name": first_name,
            "points": 0,
            "custom_nick": None
        }

    user_data = chat_users[user_id]
    user_data["messages_count"] += 1
    user_data["last_message"] = datetime.utcnow().isoformat()
    user_data["username"] = username or user_data.get("username")
    user_data["first_name"] = first_name or user_data.get("first_name")
    # Не меняем custom_nick, чтобы пользователь сам мог задавать

    save_users(users)
SEASON_DATES = {
    "весны": (3, 1),
    "лета": (6, 1),
    "осени": (9, 1),
    "зимы": (12, 1),
}
import datetime
def get_next_season_datetime(now: datetime, season: str) -> datetime:
    month, day = SEASON_DATES[season]
    year = now.year
    season_date = datetime(year, month, day)
    if now >= season_date:
        season_date = datetime(year + 1, month, day)
    return season_date

def format_delta(delta) -> str:
    days = delta.days
    hours = delta.seconds // 3600
    minutes = (delta.seconds % 3600) // 60
    return f"{days} дн., {hours} ч., {minutes} мин."

from telegram import Update, InputFile
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes, MessageHandler, filters
from io import BytesIO
from PIL import Image, ImageDraw, ImageOps
import imageio


tarot_deck = [
    # Старшие Арканы
    {"name": "Шут", "suit": None, "meaning": "Начало, свобода, беззаботность, спонтанность", "future": "Новое приключение и свобода выбора"},
    {"name": "Маг", "suit": None, "meaning": "Мастерство, воля, концентрация, творчество", "future": "Использование своих ресурсов для достижения целей"},
    {"name": "Верховная Жрица", "suit": None, "meaning": "Интуиция, тайна, знание, подсознание", "future": "Глубокое понимание и внутренние открытия"},
    {"name": "Императрица", "suit": None, "meaning": "Творчество, изобилие, материнство, природа", "future": "Плодородие, рост и забота о близких"},
    {"name": "Император", "suit": None, "meaning": "Власть, структура, лидерство, стабильность", "future": "Установление порядка и уверенное руководство"},
    {"name": "Иерофант", "suit": None, "meaning": "Традиции, учение, духовные наставники", "future": "Следование традициям и получение мудрости"},
    {"name": "Влюбленные", "suit": None, "meaning": "Любовь, выбор, гармония, партнерство", "future": "Важный выбор в отношениях или союз"},
    {"name": "Колесница", "suit": None, "meaning": "Победа, движение, решимость", "future": "Преодоление препятствий и достижение успеха"},
    {"name": "Сила", "suit": None, "meaning": "Мужество, терпение, внутренняя сила", "future": "Преодоление трудностей с помощью силы духа"},
    {"name": "Отшельник", "suit": None, "meaning": "Поиск истины, уединение, мудрость", "future": "Период саморазмышления и поиска ответов"},
    {"name": "Колесо Фортуны", "suit": None, "meaning": "Судьба, перемены, циклы", "future": "Неожиданные перемены, новый этап жизни"},
    {"name": "Справедливость", "suit": None, "meaning": "Истина, справедливость, закон", "future": "Получение справедливого решения"},
    {"name": "Повешенный", "suit": None, "meaning": "Жертва, переосмысление, пауза", "future": "Необходимость изменить взгляд и потерпеть"},
    {"name": "Смерть", "suit": None, "meaning": "Конец, трансформация, новое начало", "future": "Радикальные перемены и обновление"},
    {"name": "Умеренность", "suit": None, "meaning": "Гармония, баланс, терпение", "future": "Поиск баланса и гармонии в жизни"},
    {"name": "Дьявол", "suit": None, "meaning": "Привязанность, искушение, зависимость", "future": "Опасность увязнуть в иллюзиях или зависимостях"},
    {"name": "Башня", "suit": None, "meaning": "Крушение, разрушение, внезапные перемены", "future": "Внезапный кризис и разрушение устоев"},
    {"name": "Звезда", "suit": None, "meaning": "Надежда, вдохновение, духовное руководство", "future": "Вдохновение и вера в лучшее будущее"},
    {"name": "Луна", "suit": None, "meaning": "Иллюзии, подсознание, страхи", "future": "Неясность, страхи и обман в ближайшем будущем"},
    {"name": "Солнце", "suit": None, "meaning": "Радость, успех, энергия", "future": "Успех, радость и ясность в жизни"},
    {"name": "Суд", "suit": None, "meaning": "Возрождение, осознание, кармический суд", "future": "Новый этап, важное осознание и решение"},
    {"name": "Мир", "suit": None, "meaning": "Завершение, целостность, успех", "future": "Завершение цикла и ощущение полноты"},

    # Жезлы
    {"name": "Туз Жезлов", "suit": "Жезлы", "meaning": "Начало дела, вдохновение, энергия", "future": "Старт нового проекта с энтузиазмом"},
    {"name": "Двойка Жезлов", "suit": "Жезлы", "meaning": "Планирование, перспектива, выбор", "future": "Принятие важных решений и планирование"},
    {"name": "Тройка Жезлов", "suit": "Жезлы", "meaning": "Расширение, путешествие, прогресс", "future": "Расширение горизонтов и движение вперед"},
    {"name": "Четверка Жезлов", "suit": "Жезлы", "meaning": "Праздник, стабильность, радость", "future": "Стабильность и повод для празднования"},
    {"name": "Пятерка Жезлов", "suit": "Жезлы", "meaning": "Конфликт, конкуренция, вызов", "future": "Вызовы и конкуренция в делах"},
    {"name": "Шестерка Жезлов", "suit": "Жезлы", "meaning": "Победа, признание, успех", "future": "Успех и признание окружающих"},
    {"name": "Семерка Жезлов", "suit": "Жезлы", "meaning": "Защита, сопротивление, борьба", "future": "Необходимость защищать свои позиции"},
    {"name": "Восьмерка Жезлов", "suit": "Жезлы", "meaning": "Быстрые действия, движение, новости", "future": "Быстрые изменения и новости"},
    {"name": "Девятка Жезлов", "suit": "Жезлы", "meaning": "Оборона, настойчивость, усталость", "future": "Выносливость в сложной ситуации"},
    {"name": "Десятка Жезлов", "suit": "Жезлы", "meaning": "Тяжесть, ответственность, перегрузка", "future": "Перегрузка и ответственность"},
    {"name": "Паж Жезлов", "suit": "Жезлы", "meaning": "Новое начало, сообщение, энтузиазм", "future": "Получение важной новости или начала"},
    {"name": "Рыцарь Жезлов", "suit": "Жезлы", "meaning": "Действие, страсть, авантюра", "future": "Активные действия и приключения"},
    {"name": "Королева Жезлов", "suit": "Жезлы", "meaning": "Уверенность, харизма, творчество", "future": "Уверенность и творческое вдохновение"},
    {"name": "Король Жезлов", "suit": "Жезлы", "meaning": "Лидерство, видение, энергия", "future": "Лидерство и энергичное управление"},

    # Кубки
    {"name": "Туз Кубков", "suit": "Кубки", "meaning": "Начало любви, эмоции, духовность", "future": "Новое эмоциональное начало и радость"},
    {"name": "Двойка Кубков", "suit": "Кубки", "meaning": "Партнерство, союз, гармония", "future": "Гармоничные отношения и сотрудничество"},
    {"name": "Тройка Кубков", "suit": "Кубки", "meaning": "Праздник, дружба, сообщество", "future": "Веселье и поддержка друзей"},
    {"name": "Четверка Кубков", "suit": "Кубки", "meaning": "Размышление, скука, апатия", "future": "Переосмысление и поиск новых возможностей"},
    {"name": "Пятерка Кубков", "suit": "Кубки", "meaning": "Потеря, сожаление, печаль", "future": "Преодоление утрат и обретение надежды"},
    {"name": "Шестерка Кубков", "suit": "Кубки", "meaning": "Ностальгия, воспоминания, детство", "future": "Возвращение к счастливым моментам прошлого"},
    {"name": "Семерка Кубков", "suit": "Кубки", "meaning": "Иллюзии, выбор, мечты", "future": "Необходимость сделать выбор среди возможностей"},
    {"name": "Восьмерка Кубков", "suit": "Кубки", "meaning": "Отказ, уход, поиск", "future": "Поиск нового пути и отказ от прошлого"},
    {"name": "Девятка Кубков", "suit": "Кубки", "meaning": "Исполнение желаний, удовлетворение", "future": "Исполнение желаний и эмоциональное благополучие"},
    {"name": "Десятка Кубков", "suit": "Кубки", "meaning": "Семья, счастье, гармония", "future": "Семейное счастье и полнота жизни"},
    {"name": "Паж Кубков", "suit": "Кубки", "meaning": "Новое чувство, интуиция, новости", "future": "Получение приятных новостей и вдохновения"},
    {"name": "Рыцарь Кубков", "suit": "Кубки", "meaning": "Романтика, мечтательность, приглашение", "future": "Появление романтических возможностей"},
    {"name": "Королева Кубков", "suit": "Кубки", "meaning": "Сочувствие, забота, эмоциональная глубина", "future": "Эмоциональная поддержка и забота"},
    {"name": "Король Кубков", "suit": "Кубки", "meaning": "Баланс эмоций, мудрость, дипломатия", "future": "Мудрое управление чувствами и отношениями"},

    # Мечи
    {"name": "Туз Мечей", "suit": "Мечи", "meaning": "Идея, правда, ясность, решение", "future": "Прозрение и принятие важных решений"},
    {"name": "Двойка Мечей", "suit": "Мечи", "meaning": "Выбор, баланс, сомнения", "future": "Необходимость сделать выбор, найти баланс"},
    {"name": "Тройка Мечей", "suit": "Мечи", "meaning": "Боль, разрыв, страдание", "future": "Эмоциональная боль и трудности"},
    {"name": "Четверка Мечей", "suit": "Мечи", "meaning": "Отдых, восстановление, пауза", "future": "Период отдыха и восстановления сил"},
    {"name": "Пятерка Мечей", "suit": "Мечи", "meaning": "Конфликт, поражение, напряжение", "future": "Конфликты и напряженные ситуации"},
    {"name": "Шестерка Мечей", "suit": "Мечи", "meaning": "Переход, движение, перемена", "future": "Переход к новой фазе жизни"},
    {"name": "Семерка Мечей", "suit": "Мечи", "meaning": "Обман, хитрость, скрытность", "future": "Опасность обмана и недоверия"},
    {"name": "Восьмерка Мечей", "suit": "Мечи", "meaning": "Ограничения, страхи, ловушка", "future": "Чувство ограничения и страха"},
    {"name": "Девятка Мечей", "suit": "Мечи", "meaning": "Тревога, кошмары, беспокойство", "future": "Период тревог и переживаний"},
    {"name": "Десятка Мечей", "suit": "Мечи", "meaning": "Конец, поражение, боль", "future": "Завершение тяжелого периода"},
    {"name": "Паж Мечей", "suit": "Мечи", "meaning": "Наблюдательность, новость, любознательность", "future": "Получение важных новостей и информации"},
    {"name": "Рыцарь Мечей", "suit": "Мечи", "meaning": "Быстрота, решимость, напор", "future": "Быстрые действия и решительные шаги"},
    {"name": "Королева Мечей", "suit": "Мечи", "meaning": "Проницательность, честность, независимость", "future": "Честность и ясность в решениях"},
    {"name": "Король Мечей", "suit": "Мечи", "meaning": "Разум, власть, справедливость", "future": "Власть и справедливое управление"},

    # Пентакли
    {"name": "Туз Пентаклей", "suit": "Пентакли", "meaning": "Начало материального успеха, изобилие", "future": "Новый финансовый или материальный этап"},
    {"name": "Двойка Пентаклей", "suit": "Пентакли", "meaning": "Баланс, адаптация, гибкость", "future": "Необходимость балансировать разные сферы жизни"},
    {"name": "Тройка Пентаклей", "suit": "Пентакли", "meaning": "Командная работа, мастерство, обучение", "future": "Развитие навыков и сотрудничество"},
    {"name": "Четверка Пентаклей", "suit": "Пентакли", "meaning": "Стабильность, сбережение, удержание", "future": "Желание сохранить накопленное, осторожность"},
    {"name": "Пятерка Пентаклей", "suit": "Пентакли", "meaning": "Потери, трудности, нищета", "future": "Временные финансовые трудности и испытания"},
    {"name": "Шестерка Пентаклей", "suit": "Пентакли", "meaning": "Щедрость, помощь, равновесие", "future": "Получение или оказание поддержки"},
    {"name": "Семерка Пентаклей", "suit": "Пентакли", "meaning": "Оценка, ожидание, терпение", "future": "Ожидание плодов своего труда"},
    {"name": "Восьмерка Пентаклей", "suit": "Пентакли", "meaning": "Усердие, обучение, ремесло", "future": "Углубление знаний и развитие навыков"},
    {"name": "Девятка Пентаклей", "suit": "Пентакли", "meaning": "Материальный успех, независимость", "future": "Достижение материального комфорта"},
    {"name": "Десятка Пентаклей", "suit": "Пентакли", "meaning": "Наследие, семья, процветание", "future": "Устойчивое благополучие и семейное счастье"},
    {"name": "Паж Пентаклей", "suit": "Пентакли", "meaning": "Возможности, новости, учеба", "future": "Появление новых возможностей для роста"},
    {"name": "Рыцарь Пентаклей", "suit": "Пентакли", "meaning": "Упорство, ответственность, трудолюбие", "future": "Постепенный, стабильный прогресс"},
    {"name": "Королева Пентаклей", "suit": "Пентакли", "meaning": "Забота, практичность, изобилие", "future": "Забота о доме и материальном благополучии"},
    {"name": "Король Пентаклей", "suit": "Пентакли", "meaning": "Успех, стабильность, власть", "future": "Материальный успех и уверенное лидерство"},
]
async def handle_tarot(update, context):
    card = random.choice(tarot_deck)
    response = f"Ваша карта: {card['name']}\nЗначение: {card['meaning']}\nОписание: {card['future']} "
    await update.message.reply_text(response)
from io import BytesIO


async def credit_middleware(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user:
        user_id = str(update.effective_user.id)
        users = load_users()
        check_credit(user_id, users)
import random
async def unified_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message or not update.message.text:
        return
    chat_id = update.message.chat_id
    message_text = update.message.text
    reply_user = update.message.reply_to_message.from_user if update.message.reply_to_message else None
    chat_key = str(chat_id)
    print(commands_data)
    if str(chat_id) in commands_data:
        print("проверяю")
        for cmd_name, cmd_data in commands_data[str(chat_id)].items():
            trigger = cmd_data.get("trigger")
            if trigger and message_text.startswith(trigger):
                cmd_type = cmd_data.get("type")
                content = cmd_data.get("content")
                print("работаю")

                reply_user = update.message.reply_to_message.from_user if update.message.reply_to_message else None

                if cmd_type == "текстовая" and content:
                    # Просто текст, подставляем user и reply_user, если есть
                    text = content.replace("{user}", update.effective_user.first_name)
                    if reply_user:
                        text = text.replace("{reply_user}", reply_user.first_name)
                    else:
                        text = text.replace("{reply_user}", "")
                    print("отправляю")
                    await update.message.reply_text(text)

                elif cmd_type == "ответ" and content:
                    # Тип "ответ" срабатывает только если есть reply_user
                    if reply_user:
                        text = content.replace("{user}", update.effective_user.first_name)
                        text = text.replace("{reply_user}", reply_user.first_name)
                        print("отправляю ответ")
                        await update.message.reply_text(text)
                    else:
                        # Если reply_user нет — команда не срабатывает
                        print("команда ответ требует reply, но его нет")
                

                elif cmd_type == "изображение" and content:
                    await update.message.reply_photo(content)

                elif cmd_type == "гифка" and content:
                    await update.message.reply_animation(content)

                break
        
    
    chat_id = update.message.chat_id
    message = update.message
    if not message:
        return
    chat_id = str(message.chat.id)
    user = message.from_user
    pasta_db = load_pasta_storage()
    text = update.message.text.lower()
    # Добавить паст
    
    if text.startswith("обнять"):
        # Если ответ на сообщение - берем автора того сообщения
        if message.reply_to_message:
            target_user = message.reply_to_message.from_user
        else:
            # Поиск упоминания через entities
            if message.entities:
                for ent in message.entities:
                    if ent.type == "mention":
                        mention_text = message.text[ent.offset:ent.offset+ent.length].lstrip("@")
                        try:
                            # Попробуем получить user через get_chat_member
                            chat_member = await context.bot.get_chat_member(message.chat_id, mention_text)
                            target_user = chat_member.user
                        except:
                            # Если не получилось - оставим None
                            pass
                        break

        if not target_user:
            await message.reply_text("Укажите пользователя, которого хотите обнять (через @ или ответом на сообщение).")
            return

        sender_name = user.first_name or user.username or "Пользователь"
        target_name = target_user.first_name or target_user.username or "Пользователь 2"

        # Скачиваем аватарки
        
        avatar1_img = await get_user_avatar_or_placeholder(context.bot, user)
        avatar2_img = await get_user_avatar_or_placeholder(context.bot, target_user)

        avatar1_bio = pil_image_to_bytesio(avatar1_img, format="PNG")
        avatar2_bio = pil_image_to_bytesio(avatar2_img, format="PNG")

        input_gif_path = "hug.gif"
        output_gif_path = "output_hug.gif"

        overlay_avatars_on_gif(input_gif_path, avatar1_bio, avatar2_bio, output_gif_path)

        with open(output_gif_path, "rb") as f:
            await message.reply_animation(animation=InputFile(f), caption=f"{sender_name} обнял {target_name}")

        
    
    
    
    
    if text.startswith("добавить пасту"):
        parts = update.message.text.strip().split(maxsplit=3)
        if len(parts) < 4:
            await update.message.reply_text("Использование: добавить пасту <название> <текст>")
            return
        name = parts[2]
        content = parts[3]
        if chat_id not in pasta_db:
            pasta_db[chat_id] = {}
        pasta_db[chat_id][name] = content
        save_pasta_storage(pasta_db)
        await update.message.reply_text(f"Паста '{name}' успешно добавлена.")
        return
    if text.strip() == "пасты":
        if chat_id in pasta_db and pasta_db[chat_id]:
            names = list(pasta_db[chat_id].keys())
            await update.message.reply_text("Список паст:\n" + "\n".join(names))
        else:
            await update.message.reply_text("В этом чате ещё нет сохранённых паст.")
        return
    # Вывести пасту
    if text.startswith("паста"):
        parts = update.message.text.strip().split(maxsplit=1)
        if len(parts) < 2:
            await update.message.reply_text("Использование: паста <название>")
            return
        name = parts[1]
        if chat_id in pasta_db and name in pasta_db[chat_id]:
            await update.message.reply_text(pasta_db[chat_id][name])
        else:
            await update.message.reply_text(f"Паста '{name}' не найдена.")
        return

    # Удалить пасту
    if text.startswith("удалить пасту"):
        parts = update.message.text.strip().split(maxsplit=2)
        if len(parts) < 3:
            await update.message.reply_text("Использование: удалить пасту <название>")
            return
        name = parts[2]
        if chat_id in pasta_db and name in pasta_db[chat_id]:
            del pasta_db[chat_id][name]
            save_pasta_storage(pasta_db)
            await update.message.reply_text(f"Паста '{name}' успешно удалена.")
        else:
            await update.message.reply_text(f"Паста '{name}' не найдена.")
        return
    update_user_stats(
        chat_id=chat_id,
        user_id=str(user.id),
        username=user.username,
        first_name=user.first_name
    )

    
    
    
    now = datetime.now()    
    for season in SEASON_DATES:
            if f"до {season}" in text:
                target = get_next_season_datetime(now, season)
                diff = target - now
                answer = f"До {season} осталось: {format_delta(diff)}"
                await update.message.reply_text(answer)
                return
            
    if text.startswith("+"):
        await handle_set_custom_nick(update, context)
    elif "ферма" in text:
        await handle_farm(update, context)
    elif "построить ферму" in text:
        await handle_build_farm(update, context)
    elif "баланс" in text:
        await handle_balance(update, context)
    elif "статистика" in text:
        await handle_statistics(update, context)
    elif "вероятность" in text:
        chance = random.randint(0, 100)
        response = f"{chance}% {update.message.text}"
        await update.message.reply_text(response)
    elif "рулетка" in text.lower():
        chambers = 6
        bullet_position = random.randint(1, chambers)
        if bullet_position == 1:
            response = "Бах! Ты проиграл! 💥"
        else:
            response = "Щёлк... Ты жив! Удачи в следующий раз."
        await update.message.reply_text(response)
    elif text == "разложи таро":
        await handle_tarot(update, context)
    # Загрузка истории при первом сообщении
    if "history" not in context.chat_data:
        context.chat_data["history"] = load_history(chat_id)
        context.chat_data["message_count"] = 0

    user_input = update.message.text.strip()
    username = update.message.from_user.username or update.message.from_user.first_name or "User"

    history = context.chat_data.get("history", [])
    history.append({"role": username, "content": user_input})
    history = history[-50:]
    context.chat_data["history"] = history
    save_history(chat_id, history)

    print(f"[HISTORY] Messages saved: {len(history)}") 
    context.chat_data["history"] = load_history(chat_id)
    history = context.chat_data["history"]
    count = context.chat_data.get("message_count", 0) + 1
    context.chat_data["message_count"] = count

async def anekdot(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        url = "https://nekdo.ru/random"
        response = requests.get(url)
        response.raise_for_status()

        soup = BeautifulSoup(response.text, "html.parser")

        # На nekdo.ru анекдоты лежат в div с классом 'text'
        anekdot_div = soup.find("div", class_="text")
        if anekdot_div:
            text = anekdot_div.get_text(strip=True)
            await update.message.reply_text(text)
        else:
            await update.message.reply_text("Не удалось найти анекдот.")
    except Exception as e:
        await update.message.reply_text("Ошибка при получении анекдота.")
        logging.error(f"Error fetching anekdot: {e}")

def get_random_gif_url(tag: str = ""):
    url = "https://api.giphy.com/v1/gifs/random"
    params = {
        "api_key": GIPHY_API_KEY,
        "tag": tag,
        "rating": "r"
    }
    response = requests.get(url, params=params)
    data = response.json()

    # Проверка, что data["data"] — словарь
    gif_data = data.get("data", {})
    if isinstance(gif_data, dict):
        gif_url = gif_data.get("images", {}).get("original", {}).get("url")
        return gif_url
    else:
        # Логирование для отладки
        print("Unexpected 'data' format:", gif_data)
        return None
# /gif [tag]
async def gif(update: Update, context: ContextTypes.DEFAULT_TYPE):
    tag = " ".join(context.args)  # собираем аргументы в строку
    gif_url = get_random_gif_url(tag)
    if gif_url:
        await update.message.reply_animation(gif_url, caption=f"🎬 Тег: {tag or 'random'}")
    else:
        await update.message.reply_text("Не удалось найти гифку с этим тегом :(")

async def fetch_json(url):
    async with aiohttp.ClientSession() as session:
        async with session.get(url, timeout=10) as resp:
            resp.raise_for_status()
            return await resp.json()

async def fetch_bytes(url):
    async with aiohttp.ClientSession() as session:
        async with session.get(url, timeout=10) as resp:
            resp.raise_for_status()
            return await resp.read()



INFO_TEXT = (
    "Привет! Я ваш бот.\n"
    "Я могу помочь вам с разными задачами:\n"
    "- Отвечать на команды\n"
    "- Отправлять картинки\n"
    "- И многое другое!\n\n"
    "Спасибо, что используете меня!"
)

async def info(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    # Отправляем фото с подписью
    with open("info_image.jpg", "rb") as img:
        await context.bot.send_photo(chat_id=chat_id, photo=img, caption=INFO_TEXT)
from datetime import datetime, timezone
import traceback
async def meme(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        print("Handler called")
        url = "https://meme-api.com/gimme"

        data = await fetch_json(url)
        print("Response received:", data)

        meme_url = data.get("url")
        title = data.get("title", "Мем")

        print("Meme URL:", meme_url)
        print("Title:", title)

        if meme_url:
            img_bytes = await fetch_bytes(meme_url)

            photo = io.BytesIO(img_bytes)
            photo.name = "meme.jpg"

            target = update.message or (update.callback_query and update.callback_query.message)
            if target:
                await target.reply_photo(photo=photo, caption=title)
            else:
                print("No target message to reply to")
        else:
            target = update.message or (update.callback_query and update.callback_query.message)
            if target:
                await target.reply_text("Не удалось получить мем.")
            print("Meme URL not found in response")
    
    except Exception as e:
        target = update.message or (update.callback_query and update.callback_query.message)
        if target:
            await target.reply_text("Ошибка при получении мема.")
        logging.error("Error fetching meme:\n" + traceback.format_exc())
async def set_currency(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    if not context.args:
        await update.message.reply_text("Укажи смайл, например: !set_currency 💎")
        return

    data = get_chat_info(chat_id)
    symbol = context.args[0]
    data["chats"][str(chat_id)]["currency"] = symbol
    save_data(data)

    await update.message.reply_text(f"Символ валюты для этого чата установлен: {symbol}")

async def balance(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    user_id = update.effective_user.id
    user_name = update.effective_user.first_name

    data = get_chat_info(chat_id)
    balances = data["chats"][str(chat_id)]["balances"]
    currency = data["chats"][str(chat_id)]["currency"]

    balance = balances.get(str(user_id), 0)
    await update.message.reply_text(f"{user_name}, твой баланс: {balance} {currency}")


async def add_money(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    user_id = update.effective_user.id
    user_name = update.effective_user.first_name

    if not context.args or not context.args[0].isdigit():
        await update.message.reply_text("Использование: /add 50")
        return

    amount = int(context.args[0])
    data = get_chat_info(chat_id)
    balances = data["chats"][str(chat_id)]["balances"]

    balances[str(user_id)] = balances.get(str(user_id), 0) + amount
    save_data(data)

    currency = data["chats"][str(chat_id)]["currency"]
    await update.message.reply_text(f"{user_name}, твой баланс пополнен на {amount} {currency}. Теперь у тебя {balances[str(user_id)]} {currency}")
