"""
Конфигурация для обработки каталогов через Gemini API
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# Загрузка переменных окружения
load_dotenv()

# API ключ
GEMINI_API_KEY = os.getenv("LLM_API_KEY")

# Gemini настройки
GEMINI_MODEL = "gemini-2.5-flash"
GEMINI_TEMPERATURE = 0.1  # Низкая температура для точности
GEMINI_MAX_TOKENS = 64000

# Few-shot настройки
MAX_EXAMPLES = 2  # Сколько примеров использовать (меньше = дешевле, больше = качественнее)
TRUNCATE_EXAMPLES = True  # Обрезать примеры до первых 1500 символов

# Параллельная обработка
CONCURRENT_REQUESTS = 5  # Сколько страниц обрабатывать одновременно (1-10)
REQUEST_DELAY = 2  # Пауза между запросами (для последовательной обработки)

# Обработка существующих файлов
SKIP_EXISTING = True  # True = пропускать уже обработанные файлы, False = перезаписывать