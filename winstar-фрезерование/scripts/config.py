"""
Конфигурация для обработки страниц каталога
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# Загрузка переменных окружения
load_dotenv()

# Базовая директория проекта
BASE_DIR = Path(__file__).parent.parent
ROOT_DIR = BASE_DIR.parent

# API ключ
GEMINI_API_KEY = os.getenv("LLM_API_KEY")

# Директории
HTML_DIR = BASE_DIR / "1_original_html"
PNG_DIR = BASE_DIR / "png"
OUTPUT_DIR = BASE_DIR / "2_generated_markdown"
EXAMPLES_DIR = BASE_DIR
REFERENCE_FILE = BASE_DIR / "Справочные_страницы.md"

# Gemini настройки
GEMINI_MODEL = "gemini-2.0-flash-exp"  # или "gemini-1.5-pro" для более качественных результатов
GEMINI_TEMPERATURE = 0.1  # Низкая температура для более точных результатов
GEMINI_MAX_TOKENS = 8000

# Few-shot примеры (страницы которые уже обработаны вручную)
FEW_SHOT_PAGES = [27, 32, 59]  # Номера страниц с готовыми примерами