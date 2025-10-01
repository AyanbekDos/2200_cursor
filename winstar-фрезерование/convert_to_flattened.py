#!/usr/bin/env python3
"""
Скрипт для преобразования таблиц Cutting Conditions в единый flattened формат.
Обрабатывает файлы page_84.md и page_108.md (page_27, page_32, page_59 уже в нужном формате).
"""

import re
from pathlib import Path


def parse_material_column(material_text):
    """
    Разбирает колонку Working_Material на Material_Category и Material_Type.
    
    Примеры:
    - "Carbon steel (S45C, S55C)" → ("Carbon steel", "S45C,S55C")
    - "Alloy steel / Tool steel (SK, SCM, SKD)" → ("Alloy steel/Tool steel", "SK,SCM,SKD")
    - "Super alloy" → ("Super alloy", "null")
    - "Hardened steel (HRC 40 ~ 50)" → ("Hardened steel", "HRC 40 ~ 50")
    """
    material_text = material_text.strip()
    
    # Проверяем наличие скобок с материалами
    match = re.match(r'^(.+?)\s*\(([^)]+)\)\s*$', material_text)
    if match:
        category = match.group(1).strip()
        material_type = match.group(2).strip().replace(', ', ',').replace(' ', ',')
        return category, material_type
    else:
        # Нет скобок - значит это общая категория без конкретных марок
        return material_text, "null"


def convert_table_page_84_108(file_path):
    """
    Конвертирует таблицу в файлах page_84.md и page_108.md.
    Формат входной таблицы:
    | Working_Material | Cutting_Application | Aexd/aexd | Apxd/apxd | Vc_m_min | fz_Dia_mm | fz_mm_z |
    
    Формат выходной таблицы:
    | Dia_d | Material_Category | Material_Type | Cutting_Application | ae_x_d | ap_x_d | Vc_m_min | fz_mm_z |
    """
    print(f"\n📄 Обрабатываю файл: {file_path.name}")
    
    with open(file_path, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    
    new_lines = []
    in_cutting_conditions = False
    table_started = False
    converted_rows = []
    
    for i, line in enumerate(lines):
        # Ищем начало секции Cutting Conditions
        if '### Cutting Conditions Table (Flattened) ###' in line:
            in_cutting_conditions = True
            new_lines.append(line)
            print(f"  ✓ Найдена секция Cutting Conditions на строке {i+1}")
            continue
        
        # Если мы в секции и встретили таблицу
        if in_cutting_conditions and line.strip().startswith('||'):
            if not table_started:
                # Это заголовок таблицы
                if 'Working_Material' in line:
                    # Заменяем заголовок на новый формат
                    new_header = "|| Dia_d | Material_Category | Material_Type | Cutting_Application | ae_x_d | ap_x_d | Vc_m_min | fz_mm_z |\n"
                    new_lines.append(new_header)
                    print(f"  ✓ Заменён заголовок таблицы")
                    table_started = True
                else:
                    new_lines.append(line)
                continue
            elif line.strip().startswith('||:'):
                # Это строка с выравниванием
                new_alignment = "||:------|:------------------|:--------------|:--------------------|:-------|:-------|:---------|:--------|\n"
                new_lines.append(new_alignment)
                continue
            else:
                # Это строка данных - парсим её
                # Формат: || Working_Material | Cutting_Application | Aexd | Apxd | Vc_m_min | fz_Dia_mm | fz_mm_z |
                parts = line.split('|')
                # Убираем пустые элементы в начале (от ||)
                parts = [p.strip() for p in parts if p.strip()]
                
                if len(parts) >= 7:
                    working_material = parts[0]
                    cutting_app = parts[1]
                    aexd = parts[2]
                    apxd = parts[3]
                    vc = parts[4]
                    fz_dia = parts[5]  # Например: "4mm"
                    fz_value = parts[6]
                    
                    # Разбираем Working_Material
                    mat_category, mat_type = parse_material_column(working_material)
                    
                    # Извлекаем диаметр из fz_Dia_mm
                    dia_d = fz_dia.strip()
                    
                    # Формируем новую строку
                    new_row = f"|| {dia_d} | {mat_category} | {mat_type} | {cutting_app} | {aexd} | {apxd} | {vc} | {fz_value} |\n"
                    new_lines.append(new_row)
                    converted_rows.append(dia_d)
                    continue
        
        # Если встретили пустую строку или разделитель после таблицы - заканчиваем
        if in_cutting_conditions and table_started and (line.strip() == '' or line.strip().startswith('**')):
            in_cutting_conditions = False
            table_started = False
            print(f"  ✓ Конвертировано {len(converted_rows)} строк")
        
        new_lines.append(line)
    
    # Записываем результат
    with open(file_path, 'w', encoding='utf-8') as f:
        f.writelines(new_lines)
    
    print(f"  ✅ Файл {file_path.name} успешно обновлён!")


def main():
    """Основная функция"""
    base_dir = Path(__file__).parent
    
    print("=" * 70)
    print("🔧 КОНВЕРТАЦИЯ ТАБЛИЦ В FLATTENED ФОРМАТ")
    print("=" * 70)
    
    # Файлы для обработки
    files_to_process = [
        base_dir / "page_84.md",
        base_dir / "page_108.md"
    ]
    
    print("\n📋 Файлы для обработки:")
    for f in files_to_process:
        status = "✓ существует" if f.exists() else "✗ НЕ НАЙДЕН"
        print(f"  - {f.name}: {status}")
    
    print("\n" + "=" * 70)
    
    # Обрабатываем каждый файл
    processed = 0
    for file_path in files_to_process:
        if file_path.exists():
            try:
                convert_table_page_84_108(file_path)
                processed += 1
            except Exception as e:
                print(f"  ❌ ОШИБКА при обработке {file_path.name}: {e}")
        else:
            print(f"\n📄 Файл {file_path.name}: НЕ НАЙДЕН, пропускаю")
    
    print("\n" + "=" * 70)
    print(f"✅ ГОТОВО! Обработано файлов: {processed}/{len(files_to_process)}")
    print("=" * 70)
    
    # Информация о других файлах
    print("\n📝 ПРИМЕЧАНИЕ:")
    print("  - page_27.md: не содержит таблицы Cutting Conditions")
    print("  - page_32.md: уже в правильном формате ✓")
    print("  - page_59.md: уже в правильном формате ✓")
    print()


if __name__ == "__main__":
    main()
