import os
import subprocess
import json
from PIL import Image, ImageDraw, ImageFont
from io import BytesIO
from config import ASCII_CHARS
ASCII_CHARS = "@%#*+=-:. "

        
def image_to_ascii(image: Image.Image, width: int = 80) -> str:
    # Масштабируем изображение по ширине
    aspect_ratio = image.height / image.width
    new_height = int(aspect_ratio * width * 0.55)
    image = image.resize((width, new_height))

    # Переводим в оттенки серого
    grayscale = image.convert("L")
    
    # Преобразуем каждый пиксель в символ
    pixels = grayscale.getdata()
    ascii_str = "".join(ASCII_CHARS[pixel * len(ASCII_CHARS) // 256] for pixel in pixels)

    # Форматируем в строки
    ascii_lines = [ascii_str[i:i+width] for i in range(0, len(ascii_str), width)]
    return "\n".join(ascii_lines)
import re
def escape_markdown_v2(text: str) -> str:
    return re.sub(r'([\\`*_{}\[\]()#+\-.!])', r'\\\1', text)
# Хендлер команды /ascii
async def ascii_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message.reply_to_message or not update.message.reply_to_message.photo:
        await update.message.reply_text("Ответь на картинку командой /ascii.")
        return

    photo = update.message.reply_to_message.photo[-1]  # Самое большое изображение
    file = await photo.get_file()
    img_bytes = await file.download_as_bytearray()
    image = Image.open(BytesIO(img_bytes))

    ascii_art = image_to_ascii(image)
    
    MAX_LENGTH = 4000

    for i in range(0, len(ascii_art), MAX_LENGTH):
        part = ascii_art[i:i+MAX_LENGTH]
        part = escape_markdown_v2(part)
        await update.message.reply_text(f"```\n{part}\n```", parse_mode="MarkdownV2")
def draw_meme_webm_sticker(input_path, top_text, bottom_text, output_path=None):
    if output_path is None:
        base, _ = os.path.splitext(input_path)
        output_path = f"{base}_meme.gif"

    fontfile = "impact.ttf"  # путь к шрифту Impact
    width, height = get_media_size(input_path)

    # Делаем размер шрифта пропорциональным высоте (например, 1/10)
    fontsize_top = calculate_fontsize(width, height, top_text)
    fontsize_bottom = calculate_fontsize(width, height, bottom_text)
    drawtext_top = (
        f"drawtext=fontfile='{fontfile}':text='{top_text}':"
        f"fontcolor=white:fontsize={fontsize_top}:borderw=2:bordercolor=black:"
        "x=(w-text_w)/2:y=10"
    )
    drawtext_bottom = (
        f"drawtext=fontfile='{fontfile}':text='{bottom_text}':"
        f"fontcolor=white:fontsize={fontsize_bottom}:borderw=2:bordercolor=black:"
        "x=(w-text_w)/2:y=h-text_h-10"
    )

    vf_filter = f"{drawtext_top},{drawtext_bottom}"

    # Временные пути для палитры
    palette_path = "palette.png"

    # 1. Генерация палитры
    subprocess.run([
        "ffmpeg", "-i", input_path,
        "-vf", f"{vf_filter},palettegen",
        "-y", palette_path
    ], check=True)

    # 2. Генерация GIF с палитрой
    subprocess.run([
        "ffmpeg", "-i", input_path, "-i", palette_path,
        "-filter_complex", f"{vf_filter}[v];[v][1:v]paletteuse",
        "-y", output_path
    ], check=True)

    # Удалить временную палитру
    os.remove(palette_path)

    return output_path
async def random_cat_pic(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        # Получаем случайную картинку кота
        resp = requests.get("https://api.thecatapi.com/v1/images/search", timeout=5)
        resp.raise_for_status()
        data = resp.json()

        if data and "url" in data[0]:
            cat_url = data[0]["url"]
            await update.message.reply_photo(cat_url)
        else:
            await update.message.reply_text("😿 Не удалось найти кота...")
    except Exception as e:
        await update.message.reply_text(f"Ошибка: {e}")
def draw_meme(input_path, top_text, bottom_text):
    from PIL import Image, ImageDraw, ImageFont

    img = Image.open(input_path).convert("RGBA")
    draw = ImageDraw.Draw(img)

    font_path = "impact.ttf"  # Путь к шрифту

    def get_font_for_text(text, max_width, base_size):
        """Подбирает размер шрифта, чтобы текст влезал в max_width"""
        font_size = base_size
        while font_size > 10:  # Минимальный размер
            font = ImageFont.truetype(font_path, font_size)
            bbox = draw.textbbox((0, 0), text, font=font)
            text_width = bbox[2] - bbox[0]
            if text_width <= max_width:
                return font
            font_size -= 1
        return ImageFont.truetype(font_path, 10)

    def draw_text(text, position, font):
        x, y = position
        outline_range = max(2, font.size // 15)  # Толщина обводки зависит от размера шрифта
        for dx in range(-outline_range, outline_range + 1):
            for dy in range(-outline_range, outline_range + 1):
                draw.text((x + dx, y + dy), text, font=font, fill="black")
        draw.text((x, y), text, font=font, fill="white")

    # Подбираем шрифт для верхнего и нижнего текста
    max_text_width = img.width * 0.95  # Чуть меньше ширины изображения
    base_font_size = img.width // 10   # Базовый размер шрифта

    font_top = get_font_for_text(top_text, max_text_width, base_font_size)
    font_bottom = get_font_for_text(bottom_text, max_text_width, base_font_size)

    # Рисуем верхний текст
    bbox = draw.textbbox((0, 0), top_text, font=font_top)
    w = bbox[2] - bbox[0]
    h = bbox[3] - bbox[1]
    draw_text(top_text, ((img.width - w) / 2, 10), font_top)

    # Рисуем нижний текст
    bbox = draw.textbbox((0, 0), bottom_text, font=font_bottom)
    w = bbox[2] - bbox[0]
    h = bbox[3] - bbox[1]
    padding_bottom = 20
    draw_text(bottom_text, ((img.width - w) / 2, img.height - h - padding_bottom), font_bottom)

    output_path = input_path.rsplit(".", 1)[0] + "_meme.png"
    img.save(output_path)
    return output_path

def get_media_size(path):
    """Возвращает (width, height) изображения или видео через ffprobe"""
    result = subprocess.run([
        "ffprobe", "-v", "error",
        "-select_streams", "v:0",
        "-show_entries", "stream=width,height",
        "-of", "json",
        path
    ], capture_output=True, text=True, check=True)
    info = json.loads(result.stdout)
    w = info["streams"][0]["width"]
    h = info["streams"][0]["height"]
    return w, h
def calculate_fontsize(width, height, text, max_width_ratio=0.9):
    """Вычисляет размер шрифта с учётом высоты кадра и длины текста"""
    # Базовый размер шрифта (10% от высоты)
    base_size = height / 10

    # Примерная ширина символа (Impact шире, чем обычный шрифт)
    char_width = base_size * 0.6  

    # Максимальная ширина текста, чтобы умещался в кадр
    max_text_width = width * max_width_ratio

    # Если текст слишком длинный, уменьшаем размер шрифта
    text_pixel_width = len(text) * char_width
    if text_pixel_width > max_text_width:
        scale_factor = max_text_width / text_pixel_width
        base_size *= scale_factor

    return max(12, int(base_size))  # Минимум 12px
import subprocess
def draw_meme_video_ffmpeg(input_path, top_text, bottom_text, output_path=None):
    if output_path is None:
        base, ext = os.path.splitext(input_path)
        output_path = f"{base}_meme{ext}"

    fontfile = "impact.ttf"  # путь к шрифту Impact
    width, height = get_media_size(input_path)

    # Делаем размер шрифта пропорциональным высоте (например, 1/10)
    fontsize_top = calculate_fontsize(width, height, top_text)
    fontsize_bottom = calculate_fontsize(width, height, bottom_text)
    drawtext_top = (
        f"drawtext=fontfile='{fontfile}':text='{top_text}':"
        f"fontcolor=white:fontsize={fontsize_top}:borderw=2:bordercolor=black:"
        "x=(w-text_w)/2:y=10"
    )
    drawtext_bottom = (
        f"drawtext=fontfile='{fontfile}':text='{bottom_text}':"
        f"fontcolor=white:fontsize={fontsize_bottom}:borderw=2:bordercolor=black:"
        "x=(w-text_w)/2:y=h-text_h-10"
    )

    vf_filter = f"{drawtext_top},{drawtext_bottom}"

    # Используем копирование кодеков видео и аудио (если поддерживается)
    # Если нужно, можно перекодировать - тут вариант с копированием аудио, перекодированием видео в libx264 для лучшей совместимости
    cmd = [
        "ffmpeg", "-i", input_path,
        "-vf", vf_filter,
        "-c:a", "copy",  # копируем аудио без изменений
        "-c:v", "libx264", "-preset", "fast", "-crf", "23",
        "-y", output_path
    ]

    subprocess.run(cmd, check=True)
    return output_path
def draw_meme_ffmpeg(input_path, top_text, bottom_text, output_path=None):
    if output_path is None:
        output_path = input_path.rsplit('.', 1)[0] + '_meme.gif'

    fontfile = "impact.ttf"  # Путь к шрифту Impact
    # Получаем размеры входного медиа
    width, height = get_media_size(input_path)

    # Делаем размер шрифта пропорциональным высоте (например, 1/10)
    fontsize_top = calculate_fontsize(width, height, top_text)
    fontsize_bottom = calculate_fontsize(width, height, bottom_text)
    drawtext_top = (
        f"drawtext=fontfile={fontfile}:text='{top_text}':"
        f"fontcolor=white:fontsize={fontsize_top}:borderw=2:bordercolor=black:"
        "x=(w-text_w)/2:y=10"
    )
    drawtext_bottom = (
        f"drawtext=fontfile={fontfile}:text='{bottom_text}':"
        f"fontcolor=white:fontsize={fontsize_bottom}:borderw=2:bordercolor=black:"
        "x=(w-text_w)/2:y=h-text_h-10"
    )

    # Фильтр без fps, просто текст и масштабирование
    vf_filter_palette = f"{drawtext_top},{drawtext_bottom}"

    palette_path = "palette.png"

    # Создаем палитру
    subprocess.run([
        "ffmpeg", "-i", input_path,
        "-vf", vf_filter_palette + ",palettegen",
        "-y", palette_path
    ], check=True)

    # Создаем GIF с палитрой, применяем те же фильтры
    vf_filter_use = vf_filter_palette

    subprocess.run([
        "ffmpeg", "-i", input_path,
        "-i", palette_path,
        "-filter_complex", f"{vf_filter_use}[x];[x][1:v]paletteuse",
        "-y", output_path
    ], check=True)

    return output_path

# Функция для скачивания аватарки пользователя
def generate_placeholder_avatar(name: str, size=128):
    img = Image.new("RGBA", (size, size), (200, 200, 200, 255))  # светло-серый фон
    draw = ImageDraw.Draw(img)

    # Круг
    draw.ellipse((0, 0, size, size), fill=(150, 150, 150, 255))

    # Инициал(ы)
    initials = "".join([part[0].upper() for part in name.split() if part])[:2]
    font_size = int(size * 0.5)

    try:
        font = ImageFont.truetype("arial.ttf", font_size)
    except IOError:
        font = ImageFont.load_default()

    bbox = draw.textbbox((0, 0), initials, font=font)
    w = bbox[2] - bbox[0]
    h = bbox[3] - bbox[1]

    draw.text(((size - w) / 2, (size - h) / 2), initials, font=font, fill=(255, 255, 255, 255))

    return img

# Модифицированная функция загрузки аватарки
async def get_user_avatar_or_placeholder(bot, user):
    photos = await bot.get_user_profile_photos(user.id, limit=1)
    if photos.total_count > 0:
        file_id = photos.photos[0][-1].file_id
        file = await bot.get_file(file_id)
        bio = BytesIO()
        await file.download_to_memory(out=bio)
        bio.seek(0)
        return Image.open(bio).convert("RGBA")
    else:
        # Если фото нет — делаем заготовку по имени
        name = user.first_name or user.username or "?"
        return generate_placeholder_avatar(name)

# Создание круглой маски для аватарки

def make_circle_avatar(avatar_image, size):
    avatar_image = avatar_image.resize((size, size), Image.Resampling.LANCZOS)
    mask = Image.new("L", (size, size), 0)
    draw = ImageDraw.Draw(mask)
    draw.ellipse((0, 0, size, size), fill=255)
    avatar_image.putalpha(mask)
    return avatar_image

# Наложение аватарок на гифку
def overlay_avatars_on_gif(gif_path, avatar1_bio, avatar2_bio, output_path):
    from PIL import Image  # на всякий случай
    
    # avatar1_bio и avatar2_bio — BytesIO, открываем
    avatar1 = Image.open(avatar1_bio).convert("RGBA")
    avatar2 = Image.open(avatar2_bio).convert("RGBA")

    size_avatar = 64
    avatar1 = make_circle_avatar(avatar1, size_avatar)
    avatar2 = make_circle_avatar(avatar2, size_avatar)

    gif = imageio.mimread(gif_path)
    frames = []

    for frame in gif:
        pil_frame = Image.fromarray(frame).convert("RGBA")
        pil_frame.paste(avatar1, (145,15), avatar1)
        pil_frame.paste(avatar2, (200, 15), avatar2)
        frames.append(pil_frame)

    frames[0].save(output_path, save_all=True, append_images=frames[1:], loop=0, duration=100)



def pil_image_to_bytesio(img: Image.Image, format="PNG") -> BytesIO:
    bio = BytesIO()
    img.save(bio, format=format)
    bio.seek(0)
    return bio