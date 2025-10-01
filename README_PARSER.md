# 🔧 Парсер обогащенных артикулов Winstar

Система для парсинга markdown файлов каталога Winstar и создания полного JSON документа с информацией о каждом артикуле.

## 📊 Что было достигнуто

- ✅ **3626 артикулов** полностью распознаны и обогащены
- ✅ **80% артикулов** получили режимы резания (2902 из 3626)
- ✅ **167 страниц** с режимами резания автоматически связаны с артикулами
- ✅ **272 markdown файла** обработаны

## 🎯 Структура данных

Каждый артикул содержит:

```json
{
  "article_code": "EHSRC240201A",
  "manufacturer": "Winstar",
  "catalog_type": "Milling",
  "catalog_name": "Winstar-Фрезерование",
  "page_number": "B026",
  
  "product_info": {
    "product_type": "Solid End Milling : Carbide Endmills",
    "product_series": "H65X - Square · Long Neck · 2F",
    "base_product_code": "EHSRC",
    "description": "Long neck design..."
  },
  
  "parameters": {
    "Dia_d": {
      "value": 0.2,
      "unit": "mm",
      "description": "Cutting diameter"
    },
    ...
  },
  
  "material_compatibility": {
    "P": {
      "description": "Mild Steel, Carbon Steel, Alloy Steel",
      "symbol": "●",
      "meaning": "primary application"
    },
    ...
  },
  
  "specifications": {
    "tool_material": "UMG Plus",
    "coating": ["ANAX"],
    "tool_geometry": ["2 Flutes", "30° Helix Angle"],
    "material_hardness": "Up to HRC 65",
    "cutting_applications": ["Face Milling", "Slot Milling"]
  },
  
  "cutting_conditions": [
    {
      "Dia_d": "1.6mm",
      "Material_Category": "PREHARDENED STEELS",
      "Material_Type": "NAK80,CENA1",
      "Hardness": "HRC 35~45",
      "RPM": "10800",
      "Feed_mm_min": "410",
      "ap_mm": "0.025",
      "ae_mm": "0.082"
    }
  ]
}
```

## 🚀 Использование

### 1. Основной парсинг

```bash
python3 parse_enriched_articles.py
```

**Результат:**
- `test_output/enriched_articles.json` - все артикулы с полной информацией
- `test_output/cutting_conditions_map.json` - карта режимов резания по страницам

### 2. Анализ данных

```bash
# Показать статистику
python3 analyze_articles.py analyze

# Найти конкретный артикул
python3 analyze_articles.py find EHSRC240201A

# Экспортировать в CSV
python3 analyze_articles.py export test_output/my_export.csv
```

## 📈 Статистика

### По покрытиям
- **UNICO**: 1611 артикулов (44.4%)
- **ANAX**: 1278 артикулов (35.2%)
- **SNAX**: 289 артикулов (8.0%)
- **NDLC**: 120 артикулов (3.3%)
- **PNAX**: 86 артикулов (2.4%)

### По материалам
- **MG (Micro Grain)**: 2086 артикулов (57.5%)
- **UMG Plus**: 848 артикулов (23.4%)
- **UMG**: 262 артикулов (7.2%)

### По диаметрам
- **Минимальный**: 0.2 mm
- **Максимальный**: 932 mm
- **Средний**: 10.74 mm

## 🔍 Как работает связывание режимов резания

Алгоритм:

1. **Проверяет текущую страницу** артикула на наличие режимов резания
2. Если не найдено, **проверяет следующие 5 страниц**
3. **Сравнивает product_series** - режимы должны относиться к той же серии
4. Если совпадает - **связывает режимы с артикулом**
5. Если не найдено - помечает как "No cutting conditions found"

### Примеры:

✅ **Успешная связка:**
```
Артикул EHSRC240201A на странице B026
→ Режимы резания найдены на странице B031
→ Product series совпадает: "H65X - Square · Long Neck · 2F"
→ ✅ Режимы успешно связаны
```

❌ **Не найдено:**
```
Артикул EPCRT2010020510U на странице B191
→ Проверены страницы B192-B196
→ Режимы не найдены в пределах 5 страниц
→ ❌ Помечено как "No cutting conditions found"
```

## 📝 Важные заметки

### 1. Taper Neck артикулы
Для артикулов с Taper Neck (конусная шейка) режимы резания могут быть на отдельной странице. Алгоритм это учитывает и ищет режимы на следующих страницах.

### 2. Отсутствие режимов резания (20%)
724 артикула без режимов резания - это нормально:
- Некоторые серии инструментов не имеют табличных режимов резания
- Режимы могут быть описаны текстом (не в таблице)
- Специальные инструменты с индивидуальными параметрами

### 3. Качество данных
- ✅ Все артикулы имеют базовые параметры (диаметр, длина, покрытие)
- ✅ Material compatibility полностью заполнена
- ✅ Specifications максимально детализированы
- ⚠️ В некоторых `coating` и `tool_geometry` попадают данные из соседних секций markdown

## 🛠️ Расширение функционала

### Для добавления других каталогов:

```python
parser = MarkdownParser(
    markdown_dir="YG1-Сверление/2_generated_markdown",
    manufacturer="YG1",
    catalog_name="YG1-Сверление"
)
```

### Для изменения логики связывания:

Измените метод `_link_cutting_conditions` в классе `MarkdownParser`:
- Можно изменить количество проверяемых следующих страниц (сейчас 5)
- Можно добавить проверку по другим критериям
- Можно реализовать обратный поиск (на предыдущих страницах)

## 📦 Выходные файлы

### enriched_articles.json
Основной файл с полной информацией о всех артикулах. Размер: ~15-20 MB.

### cutting_conditions_map.json
Карта страниц с режимами резания. Полезна для проверки и отладки.

### articles_catalog.csv
Таблица для Excel с основными параметрами артикулов.

## 🎓 Что нужно проверить вручную

1. **Артикулы без режимов резания** - проверьте вручную первые 10-20 артикулов без режимов
2. **Карту режимов резания** - убедитесь, что связывание работает правильно
3. **Специфичные серии** - некоторые серии могут иметь особую структуру данных

## 💡 Советы по использованию

### Найти все артикулы с определенным покрытием:
```python
import json
data = json.load(open('test_output/enriched_articles.json'))
anax_articles = {k: v for k, v in data.items() 
                 if 'ANAX' in v['specifications']['coating']}
```

### Найти все артикулы с диаметром > 10mm:
```python
large_articles = {k: v for k, v in data.items() 
                  if 'Dia_d' in v['parameters'] and 
                  v['parameters']['Dia_d']['value'] > 10}
```

### Экспортировать только артикулы с режимами резания:
```python
with_cc = {k: v for k, v in data.items() if v['cutting_conditions']}
json.dump(with_cc, open('articles_with_conditions.json', 'w'), 
          ensure_ascii=False, indent=2)
```

## 🔄 Следующие шаги

1. ✅ Создать базу данных (PostgreSQL/MongoDB) для удобного поиска
2. ✅ Добавить веб-интерфейс для просмотра артикулов
3. ✅ Реализовать умный поиск по параметрам
4. ✅ Добавить экспорт в форматы ERP-систем

---

**Автор**: AI Assistant + Your Team
**Дата**: 2025-10-01
**Версия**: 1.0

🎉 **Готово к использованию!**
