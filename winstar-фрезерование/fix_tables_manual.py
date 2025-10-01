#!/usr/bin/env python3
"""
Ручное исправление таблиц page_84.md и page_108.md.
Переименовываем колонки и разделяем Working_Material на две колонки.
"""

import re
from pathlib import Path


def parse_material(text):
    """Разбирает Working_Material на категорию и тип"""
    text = text.strip()
    match = re.match(r'^(.+?)\s*\(([^)]+)\)\s*$', text)
    if match:
        category = match.group(1).strip()
        mat_type = match.group(2).strip().replace(', ', ',')
        return category, mat_type
    return text, "null"


def fix_page_84():
    """Исправляет page_84.md"""
    file_path = Path("/home/imort/2200_cursor/winstar-фрезерование/page_84.md")
    print(f"\n📄 Обработка {file_path.name}...")
    
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Заменяем заголовок таблицы (с тремя ||| в начале)
    content = re.sub(
        r'\|\|\| Dia_d \| Material_Category \| Material_Type \| Cutting_Application \| ae_x_d \| ap_x_d \| Vc_m_min \| fz_mm_z \|',
        '|| Dia_d | Material_Category | Material_Type | Cutting_Application | ae_x_d | ap_x_d | Vc_m_min | fz_mm_z |',
        content
    )
    
    # Заменяем строку выравнивания (с тремя ||| в начале)
    content = re.sub(
        r'\|\|\|:------|:------------------|:--------------|:--------------------|:-------|:-------|:---------|:--------|',
        '||:------|:------------------|:--------------|:--------------------|:-------|:-------|:---------|:--------|',
        content
    )
    
    # Теперь обрабатываем строки данных
    lines = content.split('\n')
    result_lines = []
    
    for line in lines:
        # Ищем строки таблицы с данными (начинаются с || и содержат Working_Material)
        if line.strip().startswith('||') and ('Carbon steel' in line or 'Alloy steel' in line or 
                                                'Stainless steel' in line or 'Super alloy' in line):
            # Парсим строку
            parts = [p.strip() for p in line.split('|') if p.strip()]
            if len(parts) >= 7:
                working_mat = parts[0]
                cutting_app = parts[1]
                aexd = parts[2]
                apxd = parts[3]
                vc = parts[4]
                dia = parts[5]
                fz = parts[6]
                
                # Разбираем Working_Material
                mat_cat, mat_type = parse_material(working_mat)
                
                # Формируем новую строку
                new_line = f"|| {dia} | {mat_cat} | {mat_type} | {cutting_app} | {aexd} | {apxd} | {vc} | {fz} |"
                result_lines.append(new_line)
                continue
        
        result_lines.append(line)
    
    # Записываем результат
    with open(file_path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(result_lines))
    
    print(f"  ✅ Готово!")


def fix_page_108():
    """Исправляет page_108.md"""
    file_path = Path("/home/imort/2200_cursor/winstar-фрезерование/page_108.md")
    print(f"\n📄 Обработка {file_path.name}...")
    
    with open(file_path, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    
    result_lines = []
    in_table = False
    
    for line in lines:
        # Ищем заголовок таблицы
        if '|| Working_Material' in line and 'Cutting_Application' in line:
            # Заменяем заголовок
            result_lines.append('|| Dia_d | Material_Category | Material_Type | Cutting_Application | ae_x_d | ap_x_d | Vc_m_min | fz_mm_z |\n')
            in_table = True
            continue
        
        # Ищем строку выравнивания
        if in_table and line.strip().startswith('||:') and 'Working_Material' not in line:
            result_lines.append('||:------|:------------------|:--------------|:--------------------|:-------|:-------|:---------|:--------|\n')
            continue
        
        # Ищем строки данных
        if in_table and line.strip().startswith('||') and not line.strip().startswith('||:'):
            # Парсим строку
            parts = [p.strip() for p in line.split('|') if p.strip()]
            if len(parts) >= 7:
                working_mat = parts[0]
                cutting_app = parts[1]
                aexd = parts[2]
                apxd = parts[3]
                vc = parts[4]
                dia = parts[5]
                fz = parts[6]
                
                # Разбираем Working_Material
                mat_cat, mat_type = parse_material(working_mat)
                
                # Формируем новую строку
                new_line = f"|| {dia} | {mat_cat} | {mat_type} | {cutting_app} | {aexd} | {apxd} | {vc} | {fz} |\n"
                result_lines.append(new_line)
                continue
        
        # Если встретили пустую строку или note - выходим из таблицы
        if in_table and (line.strip() == '' or line.strip().startswith('**')):
            in_table = False
        
        result_lines.append(line)
    
    # Записываем результат
    with open(file_path, 'w', encoding='utf-8') as f:
        f.writelines(result_lines)
    
    print(f"  ✅ Готово!")


def main():
    print("=" * 70)
    print("🔧 РУЧНОЕ ИСПРАВЛЕНИЕ ТАБЛИЦ")
    print("=" * 70)
    
    fix_page_84()
    fix_page_108()
    
    print("\n" + "=" * 70)
    print("✅ ВСЕ ГОТОВО!")
    print("=" * 70)


if __name__ == "__main__":
    main()
