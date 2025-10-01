#!/usr/bin/env python3
"""
Скрипт для обработки страниц каталога через Gemini API
"""
import sys
import time
from pathlib import Path
import google.generativeai as genai
from PIL import Image
import config


def init_gemini():
    """Инициализация Gemini API"""
    if not config.GEMINI_API_KEY:
        print("❌ Ошибка: LLM_API_KEY не найден в .env файле!")
        sys.exit(1)
    
    genai.configure(api_key=config.GEMINI_API_KEY)
    model = genai.GenerativeModel(config.GEMINI_MODEL)
    print(f"✅ Gemini API инициализирован (модель: {config.GEMINI_MODEL})")
    return model


def load_reference_materials():
    """Загрузка справочных материалов и few-shot примеров"""
    materials = {
        "reference": "",
        "examples": []
    }
    
    # Загрузка справочной страницы
    if config.REFERENCE_FILE.exists():
        materials["reference"] = config.REFERENCE_FILE.read_text(encoding="utf-8")
        print(f"✅ Загружены справочные материалы: {config.REFERENCE_FILE.name}")
    else:
        print(f"⚠️  Справочный файл не найден: {config.REFERENCE_FILE}")
    
    # Загрузка few-shot примеров
    for page_num in config.FEW_SHOT_PAGES:
        example_file = config.EXAMPLES_DIR / f"page_{page_num}.md"
        html_file = config.HTML_DIR / f"page_{page_num}.html"
        
        if example_file.exists() and html_file.exists():
            example_md = example_file.read_text(encoding="utf-8")
            example_html = html_file.read_text(encoding="utf-8")
            
            materials["examples"].append({
                "page_num": page_num,
                "html": example_html,
                "markdown": example_md
            })
            print(f"✅ Загружен пример: page_{page_num}.md")
    
    return materials


def build_prompt(html_content, reference_materials):
    """Построение промпта для Gemini с few-shot примерами"""
    
    prompt = f"""Ты - эксперт по обработке технических каталогов инструментов. Твоя задача - преобразовать страницу каталога в структурированный Markdown.

# СПРАВОЧНАЯ ИНФОРМАЦИЯ

{reference_materials["reference"]}

# FEW-SHOT ПРИМЕРЫ

Вот примеры того, как нужно обрабатывать страницы:

"""
    
    # Добавляем few-shot примеры
    for i, example in enumerate(reference_materials["examples"], 1):
        prompt += f"""
## Пример {i}: Страница {example['page_num']}

### Ожидаемый результат:
```markdown
{example['markdown']}
```

---
"""
    
    prompt += f"""

# ТВОЯ ЗАДАЧА

Теперь обработай следующую страницу точно так же, как в примерах выше.

**КРИТИЧЕСКИ ВАЖНО - СИМВОЛЫ И ИКОНКИ:**
1. **Материалы P M K N S H:**
   - Символ ● (черный круг) = материал ПОДХОДИТ
   - Символ ○ (белый круг) = материал подходит ЧАСТИЧНО
   - Пустая ячейка или прочерк = null (не подходит)
   - ВНИМАТЕЛЬНО смотри на изображение - эти символы могут быть плохо видны в HTML!

2. **Иконки на изображении:**
   - Используй ВИЗУАЛЬНЫЙ СЛОВАРЬ из справочной информации
   - Расшифруй все иконки: геометрия инструмента, типы обработки, покрытия
   - Примеры: иконка с "30°" = 30° Helix Angle, иконка с "2" в шестеренке = 2 Flutes

3. **Структура документа:**
   - General Information (product_type, product_series, base_product_code, page_number, Description)
   - Attributes & Specifications (Working Material Suitability, Tool Material, Coating, Tool Geometry, Material Hardness, Cutting Application, Diameter Tolerance)
   - Product Table (все колонки с артикулами и размерами)
   - Cutting Conditions Table (если есть) - в flattened формате

4. **Точность данных:**
   - Все числа копируй ТОЧНО как на изображении
   - Артикулы переписывай БЕЗ ОШИБОК
   - Если видишь "null" или пустую ячейку - пиши именно null
   - Сохраняй единицы измерения (mm, HRC, RPM, и т.д.)

5. **Таблицы:**
   - Используй Markdown формат с выравниванием через :---
   - Заголовки должны точно соответствовать колонкам на изображении
   - Если таблица продолжается на следующей странице - добавь **page_note:** "Table data is continued on the next page."

**У ТЕБЯ ЕСТЬ ДВА ИСТОЧНИКА ДАННЫХ:**
- **PNG изображение** (основной источник) - используй для визуального анализа, иконок, символов ● ○, структуры таблиц
- **HTML текст** (вспомогательный) - используй для уточнения текста и чисел, если на изображении что-то нечётко

### Входной HTML (для справки):
```
{html_content[:2000]}{"..." if len(html_content) > 2000 else ""}
```

### ТВОЙ СТРУКТУРИРОВАННЫЙ MARKDOWN:
"""
    
    return prompt


def get_page_files(page_num):
    """Получить пути к HTML и PNG файлам для страницы"""
    html_file = config.HTML_DIR / f"page_{page_num}.html"
    png_file = config.PNG_DIR / f"page-{page_num:03d}.png"
    
    return html_file, png_file


def process_page(model, page_num, reference_materials):
    """Обработка одной страницы"""
    html_file, png_file = get_page_files(page_num)
    
    # Проверка наличия файлов
    if not html_file.exists():
        print(f"❌ HTML файл не найден: {html_file}")
        return False
    
    if not png_file.exists():
        print(f"❌ PNG файл не найден: {png_file}")
        return False
    
    print(f"\n🔄 Обработка страницы {page_num}...")
    print(f"   HTML: {html_file.name}")
    print(f"   PNG: {png_file.name}")
    
    # Чтение HTML
    html_content = html_file.read_text(encoding="utf-8")
    
    # Загрузка изображения
    image = Image.open(png_file)
    
    # Построение промпта
    prompt = build_prompt(html_content, reference_materials)
    
    # Отправка запроса к Gemini
    try:
        response = model.generate_content(
            [prompt, image],
            generation_config={
                "temperature": config.GEMINI_TEMPERATURE,
                "max_output_tokens": config.GEMINI_MAX_TOKENS,
            }
        )
        
        markdown_result = response.text
        
        # Сохранение результата
        config.OUTPUT_DIR.mkdir(exist_ok=True)
        output_file = config.OUTPUT_DIR / f"page_{page_num}.md"
        output_file.write_text(markdown_result, encoding="utf-8")
        
        print(f"✅ Страница {page_num} обработана успешно!")
        print(f"   Результат: {output_file}")
        
        return True
        
    except Exception as e:
        print(f"❌ Ошибка при обработке страницы {page_num}: {e}")
        return False


def main():
    """Главная функция"""
    print("=" * 70)
    print("🚀 ОБРАБОТКА СТРАНИЦ КАТАЛОГА ЧЕРЕЗ GEMINI API")
    print("=" * 70)
    
    # Инициализация
    model = init_gemini()
    reference_materials = load_reference_materials()
    
    # Проверка наличия справочных материалов
    if not reference_materials["reference"]:
        print("⚠️  ВНИМАНИЕ: Справочные материалы не загружены!")
    
    if not reference_materials["examples"]:
        print("⚠️  ВНИМАНИЕ: Few-shot примеры не загружены!")
        print("   Рекомендуется добавить примеры для улучшения качества обработки")
    
    # Запрос режима работы
    print("\n" + "=" * 70)
    print("РЕЖИМ РАБОТЫ:")
    print("  1 - Обработать одну страницу (тестовый режим)")
    print("  2 - Обработать диапазон страниц")
    print("  3 - Обработать все страницы")
    print("=" * 70)
    
    choice = input("\nВыбери режим (1/2/3): ").strip()
    
    pages_to_process = []
    
    if choice == "1":
        page_num = int(input("Введи номер страницы: "))
        pages_to_process = [page_num]
    
    elif choice == "2":
        start = int(input("Начальная страница: "))
        end = int(input("Конечная страница: "))
        pages_to_process = list(range(start, end + 1))
    
    elif choice == "3":
        # Получаем все HTML файлы
        html_files = sorted(config.HTML_DIR.glob("page_*.html"))
        pages_to_process = [
            int(f.stem.split("_")[1]) 
            for f in html_files
        ]
        print(f"\nНайдено страниц: {len(pages_to_process)}")
    
    else:
        print("❌ Неверный выбор!")
        sys.exit(1)
    
    # Обработка страниц
    print(f"\n📋 Будет обработано страниц: {len(pages_to_process)}")
    confirm = input("Продолжить? (y/n): ").strip().lower()
    
    if confirm != 'y':
        print("❌ Отменено пользователем")
        sys.exit(0)
    
    print("\n" + "=" * 70)
    print("⚙️  НАЧАЛО ОБРАБОТКИ")
    print("=" * 70)
    
    success_count = 0
    fail_count = 0
    
    for i, page_num in enumerate(pages_to_process, 1):
        print(f"\n[{i}/{len(pages_to_process)}]", end=" ")
        
        if process_page(model, page_num, reference_materials):
            success_count += 1
        else:
            fail_count += 1
        
        # Пауза между запросами (чтобы не превысить rate limit)
        if i < len(pages_to_process):
            time.sleep(2)  # 2 секунды между запросами
    
    # Итоги
    print("\n" + "=" * 70)
    print("📊 ИТОГИ ОБРАБОТКИ")
    print("=" * 70)
    print(f"✅ Успешно обработано: {success_count}")
    print(f"❌ Ошибок: {fail_count}")
    print(f"📁 Результаты сохранены в: {config.OUTPUT_DIR}")
    print("=" * 70)


if __name__ == "__main__":
    main()