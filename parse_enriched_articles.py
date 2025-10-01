#!/usr/bin/env python3
"""
Парсер для обогащения артикулов из markdown файлов
Создает JSON документ с полной информацией о каждом артикуле, включая режимы резания
"""

import json
import re
import os
from pathlib import Path
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict


@dataclass
class ArticleParameter:
    """Параметр артикула"""
    value: Any
    unit: Optional[str]
    description: str


@dataclass
class MaterialCompatibility:
    """Совместимость с материалом"""
    description: str
    symbol: Optional[str]
    meaning: str


class MarkdownParser:
    """Парсер markdown файлов с данными о продуктах"""
    
    # Карта символов материалов
    MATERIAL_DESCRIPTIONS = {
        'P': 'Mild Steel, Carbon Steel, Alloy Steel',
        'M': 'Stainless Steel',
        'K': 'Cast Iron, Ductile Cast Iron',
        'N': 'Aluminum',
        'S': 'Heat Resistant Alloy',
        'H': 'Hardened Material'
    }
    
    SYMBOL_MEANINGS = {
        '●': 'primary application',
        '○': 'secondary application',
        None: 'not applicable'
    }
    
    def __init__(self, markdown_dir: str, manufacturer: str = "Winstar", catalog_name: str = "Winstar-Фрезерование"):
        self.markdown_dir = Path(markdown_dir)
        self.manufacturer = manufacturer
        self.catalog_name = catalog_name
        self.catalog_type = self._extract_catalog_type(catalog_name)
        
    def _extract_catalog_type(self, catalog_name: str) -> str:
        """Извлекает тип каталога из названия"""
        if "фрез" in catalog_name.lower() or "mill" in catalog_name.lower():
            return "Milling"
        elif "сверл" in catalog_name.lower() or "drill" in catalog_name.lower():
            return "Drilling"
        elif "резьб" in catalog_name.lower() or "thread" in catalog_name.lower():
            return "Threading"
        else:
            return "Unknown"
    
    def parse_all_pages(self) -> Dict[str, Any]:
        """Парсит все страницы и создает карту артикулов"""
        articles_map = {}
        cutting_conditions_map = {}
        coating_details_map = {}
        
        # Сначала собираем все данные
        md_files = sorted(self.markdown_dir.glob("page_*.md"))
        
        print(f"📚 Найдено {len(md_files)} файлов markdown")
        
        for md_file in md_files:
            page_data = self.parse_page(md_file)
            
            if page_data:
                page_num = page_data.get('page_number')
                
                # Добавляем артикулы
                if 'articles' in page_data:
                    for article_code, article_data in page_data['articles'].items():
                        articles_map[article_code] = article_data
                
                # Сохраняем режимы резания с привязкой к странице
                if 'cutting_conditions' in page_data and page_data['cutting_conditions']:
                    cutting_conditions_map[page_num] = {
                        'product_series': page_data.get('product_series'),
                        'conditions': page_data['cutting_conditions']
                    }
                
                # Сохраняем детали покрытий
                if 'coating_details' in page_data and page_data['coating_details']:
                    coating_details_map.update(page_data['coating_details'])
        
        print(f"✅ Найдено {len(articles_map)} артикулов")
        print(f"✅ Найдено {len(cutting_conditions_map)} страниц с режимами резания")
        print(f"✅ Найдено {len(coating_details_map)} типов покрытий")
        
        # Теперь связываем артикулы с режимами резания и деталями покрытий
        articles_with_conditions = self._link_cutting_conditions(
            articles_map, 
            cutting_conditions_map
        )
        
        articles_enriched = self._enrich_with_coating_details(
            articles_with_conditions,
            coating_details_map
        )
        
        return articles_enriched
    
    def parse_page(self, md_file: Path) -> Optional[Dict]:
        """Парсит одну страницу markdown"""
        with open(md_file, 'r', encoding='utf-8') as f:
            content = f.read()
        
        page_data = {}
        
        # Извлекаем общую информацию
        general_info = self._extract_general_info(content)
        if not general_info:
            return None
        
        page_data.update(general_info)
        
        # Извлекаем атрибуты и спецификации
        attributes = self._extract_attributes(content)
        page_data.update(attributes)
        
        # Извлекаем таблицу продуктов
        products_table = self._extract_products_table(content)
        
        # Извлекаем режимы резания
        cutting_conditions = self._extract_cutting_conditions(content)
        
        if cutting_conditions:
            page_data['cutting_conditions'] = cutting_conditions
        
        # Извлекаем детали покрытий (для страниц типа "Coating Introduction")
        coating_details = self._extract_coating_details(content)
        
        if coating_details:
            page_data['coating_details'] = coating_details
        
        # Создаем артикулы
        if products_table:
            articles = self._create_articles_from_table(
                products_table, 
                page_data
            )
            page_data['articles'] = articles
        
        return page_data
    
    def _extract_general_info(self, content: str) -> Optional[Dict]:
        """Извлекает общую информацию о странице"""
        info = {}
        
        # Product type
        match = re.search(r'\*\s+\*\*product_type:\*\*\s+(.+?)$', content, re.MULTILINE)
        if match:
            info['product_type'] = match.group(1).strip()
        
        # Product series
        match = re.search(r'\*\s+\*\*product_series:\*\*\s+(.+?)$', content, re.MULTILINE)
        if match:
            info['product_series'] = match.group(1).strip()
        
        # Base product code
        match = re.search(r'\*\s+\*\*base_product_code:\*\*\s+(.+?)$', content, re.MULTILINE)
        if match:
            info['base_product_code'] = match.group(1).strip()
        
        # Page number
        match = re.search(r'\*\s+\*\*page_number:\*\*\s+(.+?)$', content, re.MULTILINE)
        if match:
            info['page_number'] = match.group(1).strip()
        
        # Description
        desc_match = re.search(
            r'\*\s+\*\*Description:\*\*\s*\n((?:\s+\*\s+.+\n?)+)', 
            content, 
            re.MULTILINE
        )
        if desc_match:
            desc_lines = desc_match.group(1).strip().split('\n')
            descriptions = [line.strip().lstrip('*').strip() for line in desc_lines]
            info['description'] = ' '.join(descriptions)
        
        return info if info else None
    
    def _extract_attributes(self, content: str) -> Dict:
        """Извлекает атрибуты и спецификации"""
        attributes = {}
        
        # Working Material Suitability
        material_match = re.search(
            r'\*\s+\*\*Working Material Suitability:\*\*\s*\n((?:\s+\*\s+[A-Z]:.+\n?)+)',
            content,
            re.MULTILINE
        )
        if material_match:
            materials = {}
            for line in material_match.group(1).strip().split('\n'):
                m = re.match(r'\s+\*\s+([A-Z]):\s+(.+)', line)
                if m:
                    mat_code = m.group(1)
                    symbol = m.group(2).strip()
                    
                    # Преобразуем null в None
                    if symbol.lower() == 'null':
                        symbol = None
                    
                    materials[mat_code] = MaterialCompatibility(
                        description=self.MATERIAL_DESCRIPTIONS.get(mat_code, ''),
                        symbol=symbol,
                        meaning=self.SYMBOL_MEANINGS.get(symbol, 'not applicable')
                    )
            attributes['material_compatibility'] = materials
        
        # Tool Material - только одна строка
        match = re.search(r'\*\s+\*\*Tool Material:\*\*\s*\n\s+\*\s+([^\n]+)', content, re.MULTILINE)
        if match:
            attributes['tool_material'] = match.group(1).strip()
        
        # Coating - останавливаемся на следующей секции **
        coating_match = re.search(
            r'\*\s+\*\*Coating:\*\*\s*\n((?:\s+\*\s+(?!\*\*)[^\n]+\n?)+?)(?=\n\*\s+\*\*|\Z)',
            content,
            re.MULTILINE | re.DOTALL
        )
        if coating_match:
            coatings = []
            for line in coating_match.group(1).strip().split('\n'):
                coating = line.strip().lstrip('*').strip()
                if coating and not coating.startswith('**'):
                    coatings.append(coating)
            attributes['coating'] = coatings
        
        # Tool Geometry - останавливаемся на следующей секции **
        geometry_match = re.search(
            r'\*\s+\*\*Tool Geometry:\*\*\s*\n((?:\s+\*\s+(?!\*\*)[^\n]+\n?)+?)(?=\n\*\s+\*\*|\Z)',
            content,
            re.MULTILINE | re.DOTALL
        )
        if geometry_match:
            geometries = []
            for line in geometry_match.group(1).strip().split('\n'):
                geom = line.strip().lstrip('*').strip()
                if geom and not geom.startswith('**'):
                    geometries.append(geom)
            attributes['tool_geometry'] = geometries
        
        # Material Hardness - только одна строка
        match = re.search(r'\*\s+\*\*Material Hardness:\*\*\s*\n\s+\*\s+([^\n]+)', content, re.MULTILINE)
        if match:
            attributes['material_hardness'] = match.group(1).strip()
        
        # Cutting Application - останавливаемся на следующей секции **
        cutting_match = re.search(
            r'\*\s+\*\*Cutting Application:\*\*\s*\n((?:\s+\*\s+(?!\*\*)[^\n]+\n?)+?)(?=\n\*\s+\*\*|\Z)',
            content,
            re.MULTILINE | re.DOTALL
        )
        if cutting_match:
            applications = []
            for line in cutting_match.group(1).strip().split('\n'):
                app = line.strip().lstrip('*').strip()
                if app and not app.startswith('**'):
                    applications.append(app)
            attributes['cutting_applications'] = applications
        
        # Tolerances - извлекаем таблицу допусков
        attributes['tolerances'] = self._extract_tolerances(content)
        
        return attributes
    
    def _extract_tolerances(self, content: str) -> Dict:
        """Извлекает таблицы допусков"""
        tolerances = {}
        
        # Diameter Tolerance
        dia_tol_match = re.search(
            r'\*\s+\*\*Diameter Tolerance.*?:\*\*\s*\n(\|.+?\|)\n(\|:?-+.+?\|)\n((?:\|.+?\n)+)',
            content,
            re.DOTALL
        )
        if dia_tol_match:
            tolerances['diameter'] = self._parse_tolerance_table(dia_tol_match)
        
        # Radius Tolerance
        rad_tol_match = re.search(
            r'\*\s+\*\*Radius Tolerance.*?:\*\*\s*\n(\|.+?\|)\n(\|:?-+.+?\|)\n((?:\|.+?\n)+)',
            content,
            re.DOTALL
        )
        if rad_tol_match:
            tolerances['radius'] = self._parse_tolerance_table(rad_tol_match)
        
        # R Tolerance (alternative format)
        r_tol_match = re.search(
            r'\*\s+\*\*R Tolerance:\*\*\s*\n(\|.+?\|)\n(\|:?-+.+?\|)\n((?:\|.+?\n)+)',
            content,
            re.DOTALL
        )
        if r_tol_match:
            tolerances['R'] = self._parse_tolerance_table(r_tol_match)
        
        return tolerances
    
    def _parse_tolerance_table(self, match) -> List[Dict]:
        """Парсит таблицу допусков"""
        header_line = match.group(1)
        data_lines = match.group(3).strip().split('\n')
        
        headers = [h.strip() for h in header_line.split('|')[1:-1]]
        
        rows = []
        for line in data_lines:
            if line.startswith('|'):
                cells = [c.strip() for c in line.split('|')[1:-1]]
                if len(cells) == len(headers):
                    row_dict = dict(zip(headers, cells))
                    rows.append(row_dict)
        
        return rows
    
    def _extract_products_table(self, content: str) -> Optional[List[Dict]]:
        """Извлекает таблицу продуктов"""
        # Ищем таблицу продуктов
        table_match = re.search(
            r'### Product Table ###.*?\n\n(\|.+?\|)\n(\|:?-+.+?\|)\n((?:\|.+?\n)+)',
            content,
            re.DOTALL
        )
        
        if not table_match:
            return None
        
        header_line = table_match.group(1)
        data_lines = table_match.group(3).strip().split('\n')
        
        # Парсим заголовки
        headers = [h.strip() for h in header_line.split('|')[1:-1]]
        
        # Парсим данные
        rows = []
        for line in data_lines:
            if line.startswith('|') and '|' in line[1:]:
                cells = [c.strip() for c in line.split('|')[1:-1]]
                if len(cells) == len(headers):
                    row_dict = dict(zip(headers, cells))
                    rows.append(row_dict)
        
        return rows if rows else None
    
    def _extract_cutting_conditions(self, content: str) -> Optional[List[Dict]]:
        """Извлекает таблицу режимов резания"""
        # Ищем таблицу режимов резания
        table_match = re.search(
            r'### Cutting Conditions Table.*?\n\n(\|.+?\|)\n(\|:?-+.+?\|)\n((?:\|.+?\n)+)',
            content,
            re.DOTALL
        )
        
        if not table_match:
            return None
        
        header_line = table_match.group(1)
        data_lines = table_match.group(3).strip().split('\n')
        
        # Парсим заголовки
        headers = [h.strip() for h in header_line.split('|')[1:-1]]
        
        # Парсим данные
        rows = []
        for line in data_lines:
            if line.startswith('|') and '|' in line[1:]:
                cells = [c.strip() for c in line.split('|')[1:-1]]
                if len(cells) == len(headers):
                    row_dict = dict(zip(headers, cells))
                    # Преобразуем null в None
                    for key, value in row_dict.items():
                        if value.lower() == 'null':
                            row_dict[key] = None
                    rows.append(row_dict)
        
        return rows if rows else None
    
    def _extract_coating_details(self, content: str) -> Optional[Dict]:
        """Извлекает детали покрытий из таблицы Coating Properties Table"""
        # Ищем таблицу покрытий
        table_match = re.search(
            r'### Coating Properties Table ###.*?\n\n(\|.+?\|)\n(\|:?-+.+?\|)\n((?:\|.+?\n)+)',
            content,
            re.DOTALL
        )
        
        if not table_match:
            return None
        
        header_line = table_match.group(1)
        data_lines = table_match.group(3).strip().split('\n')
        
        # Парсим заголовки
        headers = [h.strip() for h in header_line.split('|')[1:-1]]
        
        coating_details = {}
        
        # Парсим данные
        for line in data_lines:
            if line.startswith('|') and '|' in line[1:]:
                cells = [c.strip() for c in line.split('|')[1:-1]]
                if len(cells) == len(headers):
                    row_dict = dict(zip(headers, cells))
                    
                    coating_type = row_dict.get('Coating Type', '')
                    if coating_type:
                        # Преобразуем символы материалов
                        material_compatibility = {}
                        for mat_code in ['P', 'M', 'K', 'N', 'S', 'H']:
                            symbol = row_dict.get(mat_code, '')
                            if symbol.lower() == 'null':
                                symbol = None
                            elif symbol == '●':
                                symbol = '●'
                            elif symbol == '○':
                                symbol = '○'
                            
                            material_compatibility[mat_code] = {
                                'symbol': symbol,
                                'meaning': self.SYMBOL_MEANINGS.get(symbol, 'not applicable'),
                                'description': self.MATERIAL_DESCRIPTIONS.get(mat_code, '')
                            }
                        
                        coating_details[coating_type] = {
                            'coating_type': coating_type,
                            'color': row_dict.get('Color', ''),
                            'deposition_method': row_dict.get('Coating', ''),
                            'elements': row_dict.get('Coating Elements', ''),
                            'material_compatibility': material_compatibility
                        }
        
        return coating_details if coating_details else None
    
    def _create_articles_from_table(self, table_rows: List[Dict], page_data: Dict) -> Dict[str, Dict]:
        """Создает артикулы из таблицы продуктов"""
        articles = {}
        
        for row in table_rows:
            # Определяем код артикула
            article_code = None
            
            # Ищем любую колонку с "Order" в названии
            for key in row.keys():
                if 'order' in key.lower() and row[key]:
                    article_code = row[key]
                    break
            
            if not article_code:
                continue
            
            # Создаем структуру артикула
            article = {
                'article_code': article_code,
                'manufacturer': self.manufacturer,
                'catalog_type': self.catalog_type,
                'catalog_name': self.catalog_name,
                'page_number': page_data.get('page_number', ''),
                
                'product_info': {
                    'product_type': page_data.get('product_type', ''),
                    'product_series': page_data.get('product_series', ''),
                    'base_product_code': page_data.get('base_product_code', ''),
                    'description': page_data.get('description', '')
                },
                
                'parameters': self._extract_parameters_from_row(row),
                
                'material_compatibility': {
                    k: asdict(v) for k, v in page_data.get('material_compatibility', {}).items()
                },
                
                'specifications': {
                    'tool_material': page_data.get('tool_material', ''),
                    'coating': page_data.get('coating', []),
                    'tool_geometry': page_data.get('tool_geometry', []),
                    'material_hardness': page_data.get('material_hardness', ''),
                    'cutting_applications': page_data.get('cutting_applications', []),
                    'tolerances': page_data.get('tolerances', {})
                },
                
                'cutting_conditions': [],
                'cutting_conditions_note': 'No cutting conditions found for this article'
            }
            
            articles[article_code] = article
        
        return articles
    
    def _extract_parameters_from_row(self, row: Dict) -> Dict[str, Dict]:
        """Извлекает параметры из строки таблицы"""
        parameters = {}
        
        # Карта названий колонок к описаниям
        param_map = {
            'Dia. (d)': ('Dia_d', 'mm', 'Cutting diameter'),
            'Dia_d': ('Dia_d', 'mm', 'Cutting diameter'),
            'Radius (R)': ('Radius_R', 'mm', 'Corner radius'),
            'CL (L1)': ('CL_L1', 'mm', 'Cutting length'),
            'CL_L1': ('CL_L1', 'mm', 'Cutting length'),
            'EFF-L (L2)': ('EFF_L_L2', 'mm', 'Effective length'),
            'OAL (L)': ('OAL_L', 'mm', 'Overall length'),
            'OAL_L': ('OAL_L', 'mm', 'Overall length'),
            'Shank (D)': ('Shank_D', 'mm', 'Shank diameter'),
            'Shank_D': ('Shank_D', 'mm', 'Shank diameter'),
            'Shank (D) (h6)': ('Shank_D', 'mm', 'Shank diameter (h6 tolerance)'),
            'Flutes (Z)': ('Flutes_Z', 'qty', 'Number of flutes'),
            'Flutes_Z': ('Flutes_Z', 'qty', 'Number of flutes'),
            'Neck Dia. (d1)': ('Neck_Dia_d1', 'mm', 'Neck diameter'),
            'Neck dia. (d1)': ('Neck_Dia_d1', 'mm', 'Neck diameter'),
            'ND (d1)': ('ND_d1', 'mm', 'Neck diameter'),
            'θ': ('Taper_angle', 'degrees', 'Taper angle'),
            'Chamfer_C': ('Chamfer_C', 'mm', 'Chamfer size'),
        }
        
        for col_name, (param_name, unit, description) in param_map.items():
            if col_name in row and row[col_name]:
                value = row[col_name]
                
                # Пытаемся преобразовать в число
                try:
                    # Убираем единицы измерения из значения
                    clean_value = re.sub(r'[^\d.-]', '', value)
                    if clean_value:
                        value = float(clean_value) if '.' in clean_value else int(clean_value)
                except:
                    pass
                
                parameters[param_name] = {
                    'value': value,
                    'unit': unit,
                    'description': description
                }
        
        return parameters
    
    def _link_cutting_conditions(
        self, 
        articles_map: Dict[str, Dict], 
        cutting_conditions_map: Dict[str, Dict]
    ) -> Dict[str, Dict]:
        """Связывает артикулы с режимами резания по диаметру"""
        
        print("\n🔗 Связываем артикулы с режимами резания (по диаметру)...")
        
        # Создаем карту страниц для быстрого поиска
        page_to_articles = {}
        for article_code, article in articles_map.items():
            page_num = article['page_number']
            if page_num not in page_to_articles:
                page_to_articles[page_num] = []
            page_to_articles[page_num].append(article_code)
        
        # Теперь ищем режимы резания для каждого артикула
        for page_num, article_codes in page_to_articles.items():
            # Сначала пытаемся найти режимы на текущей странице или следующих
            cutting_conditions_page = None
            cutting_conditions_data = None
            
            # Проверяем текущую страницу
            if page_num in cutting_conditions_map:
                cutting_conditions_page = page_num
                cutting_conditions_data = cutting_conditions_map[page_num]
            else:
                # Ищем на следующих 5 страницах
                try:
                    if page_num.startswith('B'):
                        page_int = int(page_num[1:])
                        page_prefix = 'B'
                    else:
                        page_int = int(page_num)
                        page_prefix = ''
                    
                    for offset in range(1, 6):
                        next_page = f"{page_prefix}{page_int + offset:03d}"
                        
                        if next_page in cutting_conditions_map:
                            # Проверяем, что product_series совпадает
                            article_series = articles_map[article_codes[0]]['product_info']['product_series']
                            conditions_series = cutting_conditions_map[next_page]['product_series']
                            
                            if article_series == conditions_series:
                                cutting_conditions_page = next_page
                                cutting_conditions_data = cutting_conditions_map[next_page]
                                break
                except:
                    pass
            
            # Если нашли режимы резания, привязываем их к артикулам по диаметру
            if cutting_conditions_data:
                all_conditions = cutting_conditions_data['conditions']
                
                # Для каждого артикула ищем его режимы по диаметру
                for article_code in article_codes:
                    article = articles_map[article_code]
                    
                    # Получаем диаметр артикула
                    article_diameter = None
                    if 'Dia_d' in article['parameters']:
                        dia_value = article['parameters']['Dia_d']['value']
                        article_diameter = dia_value
                    elif 'Radius_R' in article['parameters']:
                        # Для радиусных инструментов используем радиус * 2
                        radius_value = article['parameters']['Radius_R']['value']
                        if isinstance(radius_value, (int, float)):
                            article_diameter = radius_value * 2
                        elif isinstance(radius_value, str):
                            # Извлекаем число из строки типа "0.5R"
                            match = re.search(r'([\d.]+)', radius_value)
                            if match:
                                article_diameter = float(match.group(1)) * 2
                    
                    if article_diameter is not None:
                        # Фильтруем режимы резания для этого диаметра
                        matching_conditions = []
                        
                        for condition in all_conditions:
                            # Извлекаем диаметр из режима резания
                            dia_str = condition.get('Dia_d', '')
                            if dia_str:
                                # Извлекаем число из строки типа "4mm" или "4.0mm"
                                match = re.search(r'([\d.]+)', str(dia_str))
                                if match:
                                    condition_diameter = float(match.group(1))
                                    
                                    # Сравниваем с небольшой погрешностью
                                    if abs(condition_diameter - article_diameter) < 0.01:
                                        matching_conditions.append(condition)
                        
                        # Если точного совпадения нет, ищем ближайший диаметр
                        if not matching_conditions:
                            closest_conditions = []
                            min_diff = float('inf')
                            
                            for condition in all_conditions:
                                dia_str = condition.get('Dia_d', '')
                                if dia_str:
                                    match = re.search(r'([\d.]+)', str(dia_str))
                                    if match:
                                        condition_diameter = float(match.group(1))
                                        diff = abs(condition_diameter - article_diameter)
                                        
                                        if diff < min_diff:
                                            min_diff = diff
                                            closest_conditions = [condition]
                                        elif diff == min_diff:
                                            closest_conditions.append(condition)
                            
                            # Если разница не слишком большая (в пределах 2мм), используем ближайший
                            if closest_conditions and min_diff <= 2.0:
                                matching_conditions = closest_conditions
                        
                        if matching_conditions:
                            article['cutting_conditions'] = matching_conditions
                            article['cutting_conditions_note'] = f'Found {len(matching_conditions)} conditions on page: {cutting_conditions_page}'
                        else:
                            article['cutting_conditions_note'] = f'No conditions for diameter {article_diameter}mm on page: {cutting_conditions_page}'
                    else:
                        article['cutting_conditions_note'] = 'Could not determine article diameter'
            else:
                # Режимы резания не найдены вообще
                for article_code in article_codes:
                    articles_map[article_code]['cutting_conditions_note'] = 'No cutting conditions found within 5 pages'
        
        # Статистика
        with_conditions = sum(1 for a in articles_map.values() if a['cutting_conditions'])
        print(f"✅ Артикулов с режимами резания: {with_conditions}/{len(articles_map)}")
        
        return articles_map
    
    def _enrich_with_coating_details(
        self, 
        articles_map: Dict[str, Dict], 
        coating_details_map: Dict[str, Dict]
    ) -> Dict[str, Dict]:
        """Обогащает артикулы деталями покрытий"""
        
        print("\n🎨 Обогащаем артикулы деталями покрытий...")
        
        enriched_count = 0
        
        for article_code, article in articles_map.items():
            # Получаем список покрытий артикула
            coatings = article.get('specifications', {}).get('coating', [])
            
            if coatings:
                enriched_coatings = []
                
                for coating_name in coatings:
                    # Ищем детали покрытия с гибким сопоставлением
                    coating_details = None
                    matched_coating_key = None
                    
                    # Сначала пробуем точное совпадение
                    if coating_name in coating_details_map:
                        coating_details = coating_details_map[coating_name]
                        matched_coating_key = coating_name
                    else:
                        # Пробуем найти покрытие по частичному совпадению
                        for coating_key in coating_details_map.keys():
                            if coating_key in coating_name or coating_name in coating_key:
                                coating_details = coating_details_map[coating_key]
                                matched_coating_key = coating_key
                                break
                        
                        # Если не нашли, пробуем найти по первым символам
                        if not coating_details:
                            for coating_key in coating_details_map.keys():
                                # Извлекаем основное название покрытия (до скобок)
                                main_coating = coating_name.split('(')[0].strip()
                                if main_coating == coating_key:
                                    coating_details = coating_details_map[coating_key]
                                    matched_coating_key = coating_key
                                    break
                    
                    enriched_coatings.append({
                        'name': coating_name,
                        'details': coating_details,
                        'matched_key': matched_coating_key
                    })
                    
                    if coating_details:
                        enriched_count += 1
                
                # Обновляем информацию о покрытиях
                article['specifications']['coating_enriched'] = enriched_coatings
        
        print(f"✅ Обогащено покрытий: {enriched_count}")
        
        return articles_map


def main():
    """Основная функция"""
    
    # Путь к markdown файлам
    markdown_dir = "winstar-фрезерование/2_generated_markdown"
    
    if not os.path.exists(markdown_dir):
        print(f"❌ Директория не найдена: {markdown_dir}")
        return
    
    print("🚀 Запуск парсера артикулов...\n")
    
    # Создаем парсер
    parser = MarkdownParser(
        markdown_dir=markdown_dir,
        manufacturer="Winstar",
        catalog_name="Winstar-Фрезерование"
    )
    
    # Парсим все страницы
    articles = parser.parse_all_pages()
    
    # Сохраняем результат
    output_file = "test_output/enriched_articles.json"
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(articles, f, ensure_ascii=False, indent=2)
    
    print(f"\n💾 Результат сохранен в: {output_file}")
    
    # Создаем также карту режимов резания для проверки
    cutting_conditions_pages = {}
    for article_code, article in articles.items():
        if article['cutting_conditions']:
            page = article['page_number']
            series = article['product_info']['product_series']
            if page not in cutting_conditions_pages:
                cutting_conditions_pages[page] = {
                    'page': page,
                    'series': series,
                    'articles_count': 0
                }
            cutting_conditions_pages[page]['articles_count'] += 1
    
    map_file = "test_output/cutting_conditions_map.json"
    with open(map_file, 'w', encoding='utf-8') as f:
        json.dump(cutting_conditions_pages, f, ensure_ascii=False, indent=2)
    
    print(f"🗺️  Карта режимов резания сохранена в: {map_file}")
    
    # Статистика
    print("\n📊 СТАТИСТИКА:")
    print(f"   Всего артикулов: {len(articles)}")
    print(f"   С режимами резания: {sum(1 for a in articles.values() if a['cutting_conditions'])}")
    print(f"   Без режимов резания: {sum(1 for a in articles.values() if not a['cutting_conditions'])}")
    
    # Примеры артикулов
    print("\n🔍 ПРИМЕРЫ АРТИКУЛОВ:")
    for i, (article_code, article) in enumerate(list(articles.items())[:3]):
        print(f"\n   {i+1}. {article_code}")
        print(f"      Страница: {article['page_number']}")
        print(f"      Серия: {article['product_info']['product_series']}")
        print(f"      Режимы резания: {'✅ Есть' if article['cutting_conditions'] else '❌ Нет'}")


if __name__ == "__main__":
    main()
