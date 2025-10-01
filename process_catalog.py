#!/usr/bin/env python3
"""
Универсальный скрипт для обработки страниц каталогов через Gemini API
Использование: python3 process_catalog.py [путь_к_каталогу]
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


def find_catalog_folders():
    """Найти все доступные каталоги"""
    current_dir = Path.cwd()
    catalogs = []
    
    for item in current_dir.iterdir():
        if item.is_dir() and not item.name.startswith('.') and item.name != 'venv':
            # Проверяем есть ли папки с данными
            if (item / '1_original_html').exists() or (item / 'png').exists():
                catalogs.append(item)
    
    return catalogs


def select_catalog():
    """Выбор каталога для обработки"""
    catalogs = find_catalog_folders()
    
    if not catalogs:
        print("❌ Не найдено каталогов с данными!")
        sys.exit(1)
    
    print("\n" + "=" * 70)
    print("📂 ДОСТУПНЫЕ КАТАЛОГИ:")
    print("=" * 70)
    for i, catalog in enumerate(catalogs, 1):
        html_count = len(list((catalog / '1_original_html').glob('page_*.html'))) if (catalog / '1_original_html').exists() else 0
        png_count = len(list((catalog / 'png').glob('page-*.png'))) if (catalog / 'png').exists() else 0
        print(f"  {i}. {catalog.name}")
        print(f"     HTML: {html_count} файлов | PNG: {png_count} файлов")
    
    print("=" * 70)
    choice = input("\nВыбери каталог (номер): ").strip()
    
    try:
        idx = int(choice) - 1
        if 0 <= idx < len(catalogs):
            return catalogs[idx]
    except ValueError:
        pass
    
    print("❌ Неверный выбор!")
    sys.exit(1)


def load_reference_materials(catalog_dir):
    """Загрузка справочных материалов и few-shot примеров"""
    materials = {
        "reference": "",
        "examples": []
    }
    
    # Загрузка справочной страницы
    reference_file = catalog_dir / "Справочные_страницы.md"
    visual_training_file = catalog_dir / "ВИЗУАЛЬНЫЙ_ТРЕНИНГ.md"
    examples_file = catalog_dir / "ПРИМЕРЫ_РАСПОЗНАВАНИЯ.md"
    
    reference_text = ""
    
    if reference_file.exists():
        reference_text += reference_file.read_text(encoding="utf-8") + "\n\n"
        print(f"✅ Загружены справочные материалы")
    else:
        print(f"⚠️  Справочный файл не найден: {reference_file.name}")
    
    if visual_training_file.exists():
        reference_text += visual_training_file.read_text(encoding="utf-8") + "\n\n"
        print(f"✅ Загружен визуальный тренинг")
    else:
        print(f"⚠️  Визуальный тренинг не найден: {visual_training_file.name}")
    
    if examples_file.exists():
        reference_text += examples_file.read_text(encoding="utf-8")
        print(f"✅ Загружены примеры распознавания")
    else:
        print(f"⚠️  Примеры распознавания не найдены: {examples_file.name}")
    
    materials["reference"] = reference_text
    
    # Загрузка few-shot примеров (ищем все page_*.md файлы в корне каталога)
    example_files = sorted(catalog_dir.glob("page_*.md"))[:config.MAX_EXAMPLES]
    
    for example_file in example_files:
        page_num = example_file.stem.split("_")[1]
        html_file = catalog_dir / "1_original_html" / f"page_{page_num}.html"
        
        if html_file.exists():
            example_md = example_file.read_text(encoding="utf-8")
            example_html = html_file.read_text(encoding="utf-8")
            
            # Обрезаем примеры если нужно экономить токены
            if config.TRUNCATE_EXAMPLES:
                example_md = example_md[:1500] + "\n...\n(пример сокращен для экономии токенов)"
            
            materials["examples"].append({
                "page_num": page_num,
                "html": example_html,
                "markdown": example_md
            })
            print(f"✅ Загружен пример: {example_file.name}")
    
    return materials


def clean_markdown(text):
    """Очистка markdown от обёрток и форматирование"""
    # Убираем ```markdown в начале
    if text.startswith("```markdown\n"):
        text = text[12:]
    elif text.startswith("```\n"):
        text = text[4:]
    
    # Убираем ``` в конце
    if text.strip().endswith("```"):
        text = text.strip()[:-3].rstrip() + "\n"
    
    # Убираем лишние пустые строки в конце, оставляем одну
    text = text.rstrip() + "\n"
    
    return text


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
   - Product Table (все колонки с артикулами и размерами) - ОДНА СТРОКА = ОДИН АРТИКУЛ
   - Cutting Conditions Table (если есть) - ВСЕГДА в Flattened формате - ОДНА СТРОКА = ОДИН РЕЖИМ РЕЗАНИЯ

4. **Точность данных:**
   - Все числа копируй ТОЧНО как на изображении
   - Артикулы переписывай БЕЗ ОШИБОК
   - Если видишь "null" или пустую ячейку - пиши именно null
   - Сохраняй единицы измерения (mm, HRC, RPM, и т.д.)

5. **Таблицы - КРИТИЧЕСКИ ВАЖНО:**
   - ВСЕ таблицы в простом формате: ОДНА СТРОКА = ОДИН ОБЪЕКТ
   - Product Table: одна строка = один артикул (Dia., CL, OAL, Shank, Flutes...)
   - Cutting Conditions: ВСЕГДА Flattened формат! (Dia_d, Material_Category, Application, ae_x_d, ap_x_d, Vc, fz_mm_z...)
   - Если видишь ШИРОКУЮ таблицу (fz 4mm, fz 6mm, fz 8mm...) - РАЗВЕРНИ её в Flattened!
   - Diameter Tolerance: ВСЕГДА таблица (не список!)
   - Если таблица продолжается - добавь **page_note:** "Table data is continued on the next page."

**У ТЕБЯ ЕСТЬ ДВА ИСТОЧНИКА ДАННЫХ:**
- **PNG изображение** (основной источник) - используй для визуального анализа, иконок, символов ● ○, структуры таблиц
- **HTML текст** (вспомогательный) - используй для уточнения текста и чисел, если на изображении что-то нечётко

### Входной HTML (для справки):
```
{html_content[:2000]}{"..." if len(html_content) > 2000 else ""}
```

### ТВОЙ MARKDOWN (БЕЗ ОБЁРТОК!):

**КРИТИЧЕСКИ ВАЖНО - ФОРМАТ ВЫВОДА:**
- НЕ добавляй ```markdown в начале
- НЕ добавляй ``` в конце  
- Первая строка должна быть: ---------------------------------------------------------------------------------------------------------
- Последняя строка: пустая строка после последней таблицы

**СТРОГИЙ ФОРМАТ Working Material Suitability:**
```
*   **Working Material Suitability:**
    *   P: ●
    *   M: ○
    *   K: ●
    *   N: null
    *   S: ○
    *   H: ●
```
ВСЕГДА используй ● или ○ или null - НИКАКИХ других вариантов!

Начинай прямо с разделителя:
"""
    
    return prompt


def get_page_files(catalog_dir, page_num):
    """Получить пути к HTML и PNG файлам для страницы"""
    html_file = catalog_dir / "1_original_html" / f"page_{page_num}.html"
    png_file = catalog_dir / "png" / f"page-{page_num:03d}.png"
    
    return html_file, png_file


def process_page(model, catalog_dir, page_num, reference_materials):
    """Обработка одной страницы"""
    html_file, png_file = get_page_files(catalog_dir, page_num)
    
    # Проверка существующего результата
    output_dir = catalog_dir / "2_generated_markdown"
    output_file = output_dir / f"page_{page_num}.md"
    
    if config.SKIP_EXISTING and output_file.exists():
        print(f"⏭️  Страница {page_num} уже обработана, пропускаем")
        return "skipped"
    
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
        
        # Очистка результата от обёрток (если Gemini всё равно добавил)
        markdown_result = clean_markdown(markdown_result)
        
        # Сохранение результата
        output_dir.mkdir(exist_ok=True)
        output_file.write_text(markdown_result, encoding="utf-8")
        
        print(f"✅ Страница {page_num} обработана успешно!")
        print(f"   Результат: {output_file.relative_to(Path.cwd())}")
        
        return True
        
    except Exception as e:
        print(f"❌ Ошибка при обработке страницы {page_num}: {e}")
        return False


def main():
    """Главная функция"""
    print("=" * 70)
    print("🚀 ОБРАБОТКА КАТАЛОГА ЧЕРЕЗ GEMINI API")
    print("=" * 70)
    
    # Выбор каталога
    if len(sys.argv) > 1:
        catalog_dir = Path(sys.argv[1])
        if not catalog_dir.exists():
            print(f"❌ Каталог не найден: {catalog_dir}")
            sys.exit(1)
    else:
        catalog_dir = select_catalog()
    
    print(f"\n📂 Выбран каталог: {catalog_dir.name}")
    
    # Инициализация
    model = init_gemini()
    reference_materials = load_reference_materials(catalog_dir)
    
    # Проверка наличия справочных материалов
    if not reference_materials["reference"]:
        print("⚠️  ВНИМАНИЕ: Справочные материалы не загружены!")
        print("   Рекомендуется создать файл Справочные_страницы.md в каталоге")
    
    if not reference_materials["examples"]:
        print("⚠️  ВНИМАНИЕ: Few-shot примеры не загружены!")
        print("   Рекомендуется создать примеры page_*.md для улучшения качества")
    
    # Получаем список всех доступных страниц
    html_files = sorted((catalog_dir / "1_original_html").glob("page_*.html"))
    available_pages = [int(f.stem.split("_")[1]) for f in html_files]
    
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
        pages_to_process = [p for p in range(start, end + 1) if p in available_pages]
    
    elif choice == "3":
        pages_to_process = available_pages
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
    skip_count = 0
    
    for i, page_num in enumerate(pages_to_process, 1):
        print(f"\n[{i}/{len(pages_to_process)}]", end=" ")
        
        result = process_page(model, catalog_dir, page_num, reference_materials)
        if result == "skipped":
            skip_count += 1
        elif result:
            success_count += 1
        else:
            fail_count += 1
        
        # Пауза между запросами (чтобы не превысить rate limit)
        if result != "skipped" and i < len(pages_to_process):
            time.sleep(config.REQUEST_DELAY)
    
    # Итоги
    print("\n" + "=" * 70)
    print("📊 ИТОГИ ОБРАБОТКИ")
    print("=" * 70)
    print(f"✅ Успешно обработано: {success_count}")
    print(f"⏭️  Пропущено (уже есть): {skip_count}")
    print(f"❌ Ошибок: {fail_count}")
    print(f"📁 Результаты: {catalog_dir.name}/2_generated_markdown/")
    print("=" * 70)


if __name__ == "__main__":
    main()