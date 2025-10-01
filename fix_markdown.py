#!/usr/bin/env python3
"""
Скрипт для исправления markdown файлов:
1. Удаляет ```markdown обёртку
2. Убирает лишние пробелы
3. Проверяет формат
"""
import sys
from pathlib import Path
import re


def fix_markdown_file(file_path):
    """Исправить один markdown файл"""
    content = file_path.read_text(encoding="utf-8")
    original_content = content
    
    changes = []
    
    # 1. Удалить ```markdown в начале и ``` в конце
    if content.startswith("```markdown\n"):
        content = content[12:]  # Убираем ```markdown\n
        changes.append("Удалена обёртка ```markdown")
    
    if content.strip().endswith("```"):
        content = content.strip()[:-3].rstrip() + "\n"
        changes.append("Удалена закрывающая ```")
    
    # 2. Убрать лишние пустые строки в конце
    content = content.rstrip() + "\n"
    
    # 3. Проверка формата
    issues = []
    
    # Проверка что есть обязательные секции
    required_sections = [
        "### General Information ###",
        "### Attributes & Specifications ###",
        "### Product Table ###"
    ]
    
    for section in required_sections:
        if section not in content:
            issues.append(f"Отсутствует секция: {section}")
    
    # Проверка формата Working Material Suitability
    if "*   **Working Material Suitability:**" in content:
        # Должно быть в формате списка с отступами
        pattern = r"\*   \*\*Working Material Suitability:\*\*\n(    \*   [PMKNSH]: [●○null]+\n)+"
        if not re.search(pattern, content):
            issues.append("Неправильный формат Working Material Suitability")
    
    # Сохранить если были изменения
    if content != original_content:
        file_path.write_text(content, encoding="utf-8")
        return True, changes, issues
    
    return False, [], issues


def main():
    if len(sys.argv) < 2:
        print("Использование: python3 fix_markdown.py <путь_к_каталогу>")
        print("Пример: python3 fix_markdown.py winstar-фрезерование")
        sys.exit(1)
    
    catalog_dir = Path(sys.argv[1])
    md_dir = catalog_dir / "2_generated_markdown"
    
    if not md_dir.exists():
        print(f"❌ Папка не найдена: {md_dir}")
        sys.exit(1)
    
    md_files = sorted(md_dir.glob("page_*.md"))
    
    if not md_files:
        print(f"❌ Не найдено файлов в {md_dir}")
        sys.exit(1)
    
    print("=" * 70)
    print(f"🔧 ИСПРАВЛЕНИЕ MARKDOWN ФАЙЛОВ")
    print("=" * 70)
    print(f"📂 Каталог: {catalog_dir.name}")
    print(f"📄 Файлов: {len(md_files)}")
    print()
    
    confirm = input("Продолжить? (y/n): ").strip().lower()
    if confirm != 'y':
        print("❌ Отменено")
        sys.exit(0)
    
    print("\n" + "=" * 70)
    
    fixed_count = 0
    issues_count = 0
    
    for md_file in md_files:
        was_fixed, changes, issues = fix_markdown_file(md_file)
        
        if was_fixed or issues:
            print(f"\n📄 {md_file.name}:")
            
            if changes:
                fixed_count += 1
                for change in changes:
                    print(f"   ✅ {change}")
            
            if issues:
                issues_count += 1
                for issue in issues:
                    print(f"   ⚠️  {issue}")
    
    print("\n" + "=" * 70)
    print("📊 ИТОГИ")
    print("=" * 70)
    print(f"✅ Исправлено файлов: {fixed_count}")
    print(f"⚠️  Файлов с проблемами: {issues_count}")
    print(f"📁 Проверено всего: {len(md_files)}")
    print("=" * 70)


if __name__ == "__main__":
    main()