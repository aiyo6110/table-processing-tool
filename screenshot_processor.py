import os
import sys
import json
import math
import re
from datetime import datetime
import openpyxl
from excel_utils import ExcelUtils

# 添加百度OCR支持
sys.path.append(os.path.join(os.path.dirname(__file__), '板材清单生成器'))
from baidu_ocr import BaiduOCR

class ScreenshotProcessor:
    """
    截图处理器，用于处理板材清单截图
    """
    
    def __init__(self, current_dir):
        self.current_dir = current_dir
        self.ocr = None
        self.current_api_key = None
        self.current_secret_key = None
    
    def process_screenshot(self, screenshot_path, edge_param, api_key="", secret_key="", customer_address=""):
        """
        处理截图文件，调用OCR识别表格
        """
        try:
            # 初始化OCR（如果未初始化或API密钥已变更）
            if not self.ocr or not self.current_api_key or self.current_api_key != api_key:
                if not api_key or not secret_key:
                    return {
                        "status": "error",
                        "message": "百度OCR API密钥未配置，请在GUI中输入有效的API Key和Secret Key",
                        "file_path": screenshot_path,
                        "edge_param": edge_param
                    }
                
                # 保存当前API密钥
                self.current_api_key = api_key
                self.current_secret_key = secret_key
                
                # 初始化OCR
                self.ocr = BaiduOCR(api_key=api_key, secret_key=secret_key)
                print(f"百度OCR已初始化")
            
            # 调用百度OCR识别表格
            print(f"开始识别表格：{screenshot_path}")
            ocr_result = self.ocr.recognize_table(screenshot_path)
            
            if not ocr_result:
                return {
                    "status": "error",
                    "message": "OCR表格识别失败",
                    "file_path": screenshot_path,
                    "edge_param": edge_param
                }
            
            # 解析OCR结果，生成结构化表格数据
            table_data = self._parse_ocr_result(ocr_result, screenshot_path, edge_param)
            
            # 生成Excel文件，使用客户地址作为文件名
            if customer_address:
                # 清理文件名，移除可能的非法字符
                safe_filename = re.sub(r'[\\/:*?"<>|]', '', customer_address)
                # 限制文件名长度
                if len(safe_filename) > 50:
                    safe_filename = safe_filename[:50] + "..."
                excel_file_path = os.path.join(self.current_dir, f"{safe_filename}.xlsx")
            else:
                # 如果没有客户地址，使用默认文件名
                excel_file_path = os.path.join(self.current_dir, "领料单.xlsx")
            
            # 生成Excel文件
            self._generate_excel(table_data, excel_file_path, customer_address)
            
            # 生成最终结果
            result = {
                "status": "success",
                "message": "截图表格识别完成，Excel文件已生成",
                "file_path": screenshot_path,
                "edge_param": edge_param,
                "customer_address": customer_address,
                "ocr_result": ocr_result,
                "table_data": table_data,
                "output_file": excel_file_path
            }
            
            return result
        except Exception as e:
            return {
                "status": "error",
                "message": f"处理截图失败：{str(e)}",
                "file_path": screenshot_path,
                "edge_param": edge_param
            }
    
    def _parse_ocr_result(self, ocr_result, image_path, edge_param):
        """
        解析百度OCR API的表格识别结果
        """
        # 初始化数据列表
        plate_data = []
        
        # 检查是否有表格识别结果
        tables_result = ocr_result.get("tables_result", [])
        
        if not tables_result:
            # 兼容旧版本API返回格式
            tables_result = ocr_result.get("words_result", [])
        
        if not tables_result:
            return []
        
        # 遍历所有表格
        for table in tables_result:
            # 获取表格主体数据
            body_cells = table.get('body', [])
            
            # 将单元格按行分组
            rows = {}
            for cell in body_cells:
                row_key = cell['row_start']
                if row_key not in rows:
                    rows[row_key] = []
                rows[row_key].append(cell)
            
            # 对每行的单元格按列排序
            sorted_rows = []
            
            for row_key in sorted(rows.keys()):
                row_cells = rows[row_key]
                # 按列起始索引排序
                sorted_cells = sorted(row_cells, key=lambda x: x['col_start'])
                # 提取单元格文字内容
                row_texts = []
                for cell in sorted_cells:
                    cell_text = cell.get('words', '')
                    if cell_text:
                        row_texts.append(cell_text)
                
                # 跳过空行
                if row_texts:
                    sorted_rows.append(row_texts)
            
            # 遍历行数据，提取板材信息
            # 用于去重的集合
            extracted_data = set()
            
            for row_idx, row_texts in enumerate(sorted_rows):
                # 跳过空行
                if all(text == "" for text in row_texts):
                    continue
                
                # 跳过表头行
                row_text = " ".join(row_texts)
                if "序号" in row_text or "颜色" in row_text or "材质" in row_text:
                    continue
                
                # 识别板材数据行 - 包含材质关键词、板厚信息、颜色信息或数量信息时识别
                material_keywords = [
                    "颗粒板", "多层", "多层实木", "欧松板", "装饰板", "PB", 
                    "实木", "多层板", "标准大板"
                ]
                
                # 检查是否包含板厚信息（5、9、18）
                has_thickness = any(thickness in row_text for thickness in ["5", "9", "18"])
                # 检查是否包含材质关键词
                has_material = any(keyword in row_text for keyword in material_keywords)
                # 检查是否包含数量信息（1-1000之间的数字）
                has_quantity = any(text.isdigit() and 1 <= int(text) <= 1000 for text in row_texts)
                # 包含板厚信息、材质关键词或数量信息时识别为板材数据行
                material_found = has_thickness or has_material or has_quantity
                
                # 找出具体匹配的关键词
                matching_keywords = [keyword for keyword in material_keywords if keyword in row_text]
                
                if material_found:
                    # 完全重写的板材数据提取逻辑 - 基于实际表格结构和示例数据
                    color = ""
                    material = ""
                    thickness = ""
                    quantity = ""
                    
                    # 1. 动态提取颜色名称 - 基于表格结构：标准大板 → 颜色 → 材质 → 板厚
                    color = ""
                    material = ""
                    
                    # 材质关键词列表
                    material_keywords = [
                        "颗粒板", "多层", "多层实木", "欧松板", "装饰板", "PB", 
                        "实木", "多层板", "匹配材料", "匹配"
                    ]
                    
                    # 可能的板厚列表
                    possible_thickness = ["5", "9", "18"]
                    
                    # 基于表格结构的颜色提取逻辑
                    if row_texts:
                        # 情况1：当前行包含"标准大板"关键词
                        if "标准大板" in row_text:
                            # 遍历行内文本，找到"标准大板"后的下一个非关键词、非数字文本作为颜色
                            standard大板_found = False
                            for i, text in enumerate(row_texts):
                                text_stripped = text.strip()
                                if not text_stripped:
                                    continue
                                    
                                if "标准大板" in text_stripped:
                                    standard大板_found = True
                                    # 如果标准大板和颜色在同一单元格
                                    if len(row_texts) > i + 1:
                                        next_text = row_texts[i+1].strip()
                                        if next_text and not next_text.isdigit() and next_text not in material_keywords and next_text not in possible_thickness:
                                            color = next_text
                                            # 颜色后面跟着材质
                                            if len(row_texts) > i + 2:
                                                material_candidate = row_texts[i+2].strip()
                                                if material_candidate in material_keywords:
                                                    material = material_candidate
                                        break
                                    continue
                                        
                                if standard大板_found:
                                    # 找到标准大板后的第一个非关键词、非数字文本作为颜色
                                    if not text_stripped.isdigit() and text_stripped not in material_keywords and text_stripped not in possible_thickness:
                                        color = text_stripped
                                        # 颜色后面跟着材质
                                        if len(row_texts) > i + 1:
                                            material_candidate = row_texts[i+1].strip()
                                            if material_candidate in material_keywords:
                                                material = material_candidate
                                        break
                        
                        # 情况2：当前行是数据行，从上一行继承颜色信息
                        elif row_idx > 0 and row_idx < len(sorted_rows):
                            # 遍历前面的数据行，找到最近的颜色信息
                            for prev_idx in range(row_idx-1, -1, -1):
                                prev_row = sorted_rows[prev_idx]
                                prev_row_text = ' '.join(prev_row)
                                
                                # 如果前面的行包含标准大板和颜色信息
                                if "标准大板" in prev_row_text:
                                    # 从前面的行提取颜色信息
                                    for i, text in enumerate(prev_row):
                                        text_stripped = text.strip()
                                        if "标准大板" in text_stripped and i + 1 < len(prev_row):
                                            color_candidate = prev_row[i+1].strip()
                                            if color_candidate and not color_candidate.isdigit() and color_candidate not in material_keywords and color_candidate not in possible_thickness:
                                                color = color_candidate
                                                break
                                    if color:
                                        break
                    
                    # 情况3：遍历行内文本，基于位置提取颜色
                    if not color and row_texts:
                        # 遍历行内文本，找到符合颜色位置的文本
                        for i, text in enumerate(row_texts):
                            text_stripped = text.strip()
                            if not text_stripped:
                                continue
                                
                            # 跳过数字、材质关键词、板厚
                            if text_stripped.isdigit() or text_stripped in material_keywords or text_stripped in possible_thickness:
                                continue
                                
                            # 跳过特殊字符和关键词
                            if text_stripped in ["×", "□", "厚度", "长", "宽", "数量", "单价", "余料条码", "所在余料库", "库存"]:
                                continue
                                
                            # 提取颜色
                            color = text_stripped
                            break
                    
                    # 清理颜色文本，移除可能的乱码和特殊字符
                    if color:
                        color = color.strip()
                        # 移除可能的乱码字符（比如方框符号）
                        color = re.sub(r'[\u25A0-\u25FF]+', '', color)  # 移除方框符号
                        color = re.sub(r'\s+', ' ', color)  # 合并多个空格
                        color = re.sub(r'[\x00-\x1F\x7F]+', '', color)  # 移除控制字符
                    
                    # 提取材质 - 注意顺序，更具体的关键词先检查
                    # 首先从匹配的关键词中选择最具体的材质
                    for keyword in sorted(matching_keywords, key=lambda x: -len(x)):  # 长关键词优先
                        if keyword in ["颗粒板", "多层实木", "欧松板", "装饰板", "PB", "多层板", "实木"]:
                            material = keyword
                            break
                    
                    # 如果没有找到具体材质，尝试从行文本中提取
                    if not material:
                        if "颗粒板" in row_text:
                            material = "颗粒板"
                        elif "欧松板" in row_text:
                            material = "欧松板"
                        elif "香杉木" in row_text:
                            material = "香杉木"
                        elif "装饰板" in row_text:
                            material = "装饰板"
                        elif "PB" in row_text:
                            material = "PB"
                        elif "多层实木" in row_text:
                            material = "多层实木"
                        elif "多层板" in row_text:
                            material = "多层板"
                        elif "多层" in row_text:
                            material = "多层板"
                        elif "实木" in row_text:
                            material = "实木"
                        # 添加更多材质识别
                        elif "尤加橡木" in row_text:
                            material = "多层实木"  # 假设尤加橡木是多层实木
                        elif "象牙白" in row_text:
                            material = "多层板"  # 假设象牙白是多层板
                        elif "杂板子" in row_text:
                            material = "多层板"  # 假设杂板子是多层板
                    
                    # 如果仍然没有找到材质，根据板厚推断材质
                    if not material:
                        # 提取板厚信息
                        thickness_match = re.search(r'(5|9|18)', row_text)
                        if thickness_match:
                            material = "多层板"  # 默认材质为多层板
                    
                    # 如果仍然没有找到材质，使用默认材质
                    if not material:
                        material = "多层板"
                    
                    # 提取数字 - 优化板厚识别逻辑
                    valid_numbers = []
                    
                    # 定义可能的板厚列表
                    possible_thickness = ["5", "9", "18"]
                    
                    # 首先从行内文本中提取所有可能的板厚和数量
                    for text in row_texts:
                        text_stripped = text.strip()
                        # 跳过空文本和特殊字符
                        if not text_stripped or text_stripped in ["×", "□"]:
                            continue
                        # 检查是否是板厚
                        if text_stripped in possible_thickness:
                            valid_numbers.append(text_stripped)
                        # 检查是否是数量
                        elif text_stripped.isdigit() and 1 <= int(text_stripped) <= 1000:
                            valid_numbers.append(text_stripped)
                    
                    # 如果行文本包含多个板厚信息（如多行合并的情况），提取所有板厚
                    if len(valid_numbers) > 2:
                        # 保留板厚和最后一个数量
                        thickness_values = [num for num in valid_numbers if num in possible_thickness]
                        quantity_values = [num for num in valid_numbers if num not in possible_thickness]
                        valid_numbers = thickness_values + (quantity_values[-1:] if quantity_values else [])
                    
                    # 如果没有从行内文本提取到有效数字，尝试从行文本中使用正则提取
                    if not valid_numbers:
                        # 提取所有可能的板厚 - 匹配完整的数字
                        thickness_matches = re.findall(r'\b(5|9|18)\b', row_text)
                        # 提取所有可能的数量 - 匹配1-1000之间的完整数字
                        quantity_matches = re.findall(r'\b(\d{1,3})\b', row_text)
                        valid_quantities = [q for q in quantity_matches if 1 <= int(q) <= 1000]
                        
                        # 组合板厚和数量
                        for thickness_val in thickness_matches:
                            valid_numbers.append(thickness_val)
                        for quantity_val in valid_quantities:
                            if quantity_val not in valid_numbers:
                                valid_numbers.append(quantity_val)
                    
                    # 如果仍然没有提取到数字，尝试从行文本中提取任何板厚信息
                    if not valid_numbers:
                        thickness_match = re.search(r'(5|9|18)', row_text)
                        if thickness_match:
                            valid_numbers.append(thickness_match.group(0))
                    
                    # 处理有效的数字 - 优化板厚识别逻辑
                    thickness = "9"  # 默认板厚为9
                    quantity = "1"  # 默认数量为1
                    
                    # 定义可能的板厚列表
                    possible_thickness = ["5", "9", "18"]
                    
                    if valid_numbers:
                        # 复制有效数字列表，避免修改原列表
                        numbers = valid_numbers.copy()
                        
                        # 首先查找板厚 - 遍历所有有效数字，找到第一个匹配的板厚
                        found_thickness = False
                        for i, num in enumerate(numbers):
                            if num in possible_thickness:
                                thickness = num
                                found_thickness = True
                                # 从列表中移除已识别的板厚，避免重复识别
                                numbers.pop(i)
                                break
                        
                        # 然后查找数量 - 遍历剩余的有效数字，找到第一个匹配的数量
                        found_quantity = False
                        for num in numbers:
                            if 1 <= int(num) <= 1000:
                                quantity = num
                                found_quantity = True
                                break
                        
                        # 如果没有找到数量，但找到了板厚，检查是否还有其他数字
                        if found_thickness and not found_quantity:
                            # 如果原列表中有多个相同的板厚数字，比如两个9，那么第二个9应该是数量
                            count = valid_numbers.count(thickness)
                            if count > 1:
                                quantity = thickness
                            else:
                                quantity = "1"
                        # 如果只有一个有效数字，根据上下文判断
                        elif len(valid_numbers) == 1:
                            num = valid_numbers[0]
                            if num in possible_thickness:
                                thickness = num
                                quantity = "1"
                            else:
                                quantity = num
                                thickness = "9"
                    
                    # 确保所有字段都有值，特别是材质不能为空
                    if not material:
                        continue
                    
                    # 生成数据唯一标识符，用于去重
                    # 去除row_idx，确保相同颜色、材质、厚度和数量的数据被正确去重
                    data_key = f"{color}_{material}_{thickness}_{quantity}"
                    
                    # 检查是否已经提取过相同的数据
                    if data_key in extracted_data:
                        continue
                    
                    # 添加到去重集合
                    extracted_data.add(data_key)
                
                    # 保存提取结果
                    plate_data.append([color, material, thickness, quantity, "张"])
        
        # 收集18厚度的数量，按颜色分组
        plate_total_count = {}
        for item in plate_data:
            color, material, thickness, quantity, unit = item
            if thickness == "18":  # 只统计18厚度的板材
                if color in plate_total_count:
                    plate_total_count[color] += int(quantity)
                else:
                    plate_total_count[color] = int(quantity)
        
        # 生成封边条数据 - 改进：使用所有板厚的数量总和
        edge_data = []
        
        # 获取封边条参数
        try:
            edge_param_val = float(edge_param)
        except ValueError:
            edge_param_val = 3.5
        
        # 如果没有按颜色分组的数据，使用总和
        if not plate_total_count:
            # 计算所有板材的总数量
            total_quantity = sum(int(item[3]) for item in plate_data)
            if total_quantity > 0:
                edge_quantity = str(math.ceil(total_quantity / edge_param_val))
                edge_data.append(["", "封边条", "", edge_quantity, "卷"])
        else:
            # 按颜色生成封边条数据
            for color, total_quantity in plate_total_count.items():
                # 计算封边条数量：总数量 / edge_param，向上取整
                edge_quantity = str(math.ceil(total_quantity / edge_param_val))
                # 单位改为卷
                edge_data.append([color, "封边条", "", edge_quantity, "卷"])
        
        # 只返回板材数据，不包含封边条数据和空行
        # 合并数据并添加序号
        all_data = []
        
        # 只添加板材数据
        for idx, item in enumerate(plate_data, 1):
            all_data.append([idx] + item)
        
        return all_data
    
    def _generate_excel(self, data, output_path, customer_address=""):
        """
        使用模板生成Excel文件
        """
        try:
            from openpyxl import load_workbook
            from openpyxl.styles import Alignment, Border, Side
            
            # 检查输出文件是否存在
            if os.path.exists(output_path):
                # 使用已有的表格文件
                workbook = load_workbook(output_path)
            else:
                # 使用模板文件
                template_path = os.path.join(self.current_dir, "test.xlsx")
                if not os.path.exists(template_path):
                    print(f"模板文件不存在：{template_path}")
                    return
                workbook = load_workbook(template_path)
            
            # 选择工作表 - 材料清单
            sheet_names = workbook.sheetnames
            worksheet = None
            for sheet_name in sheet_names:
                if "材料清单" in sheet_name or "Sheet1" in sheet_name:
                    worksheet = workbook[sheet_name]
                    break
            
            if not worksheet:
                print("未找到材料清单工作表")
                return
            
            # 设置边框样式
            border = ExcelUtils.get_border_style()
            
            # 设置对齐方式
            center_alignment = ExcelUtils.get_center_alignment()
            left_alignment = ExcelUtils.get_left_alignment()
            
            # 填充客户地址
            # 客户：后方加上GUI中输入的客户地址
            if customer_address:
                # 在地址前加上"客户："
                customer_text = f"客户：{customer_address}"
                # 处理合并单元格，找到合并区域的第一个单元格
                # 先检查单元格是否在合并区域中
                customer_coordinate = f'B{2}'  # B2单元格
                merged_range = None
                
                # 遍历所有合并区域，检查目标单元格是否在合并区域中
                for merged_cell_range in worksheet.merged_cells.ranges:
                    if customer_coordinate in merged_cell_range:
                        merged_range = merged_cell_range
                        break
                
                if merged_range:
                    # 如果是合并区域，获取第一个单元格
                    merged_cell = worksheet.cell(merged_range.min_row, merged_range.min_col)
                    merged_cell.value = customer_text
                    merged_cell.alignment = left_alignment
                else:
                    # 不是合并区域，直接设置值
                    customer_cell = worksheet.cell(row=2, column=2)
                    customer_cell.value = customer_text
                    customer_cell.alignment = left_alignment
            
            # 填充当前日期（格式：12.09）
            current_date = datetime.now().strftime("%m.%d")
            date_coordinate = f'H{2}'  # H2单元格
            merged_range = None
            
            # 遍历所有合并区域，检查目标单元格是否在合并区域中
            for merged_cell_range in worksheet.merged_cells.ranges:
                if date_coordinate in merged_cell_range:
                    merged_range = merged_cell_range
                    break
            
            if merged_range:
                # 如果是合并区域，获取第一个单元格
                merged_cell = worksheet.cell(merged_range.min_row, merged_range.min_col)
                merged_cell.value = current_date
                merged_cell.alignment = left_alignment
            else:
                # 不是合并区域，直接设置值
                date_cell = worksheet.cell(row=2, column=8)
                date_cell.value = current_date
                date_cell.alignment = left_alignment
            
            # 确定数据起始行（模板中表头行下方）
            start_row = 4  # 假设表头在第3行，数据从第4行开始
            current_row = start_row
            
            # 清除序号行以下的所有数据行（如果有）
            max_row = worksheet.max_row
            if max_row >= start_row:
                # 删除从start_row到max_row的所有行
                worksheet.delete_rows(start_row, max_row - start_row + 1)
            
            # 材质规格转换：2440→48尺，2700-2750→49尺
            def get_material_spec(length):
                try:
                    length = float(length)
                    if 2700 <= length <= 2750:
                        return "49尺"
                    elif length == 2440:
                        return "48尺"
                    else:
                        return f"{int(length)}mm"
                except ValueError:
                    return ""
            
            # 材质规格：默认使用48尺
            material_spec = "48尺"
            
            # 分组处理数据：颜色和材质相同的行合并
            grouped_data = {}
            edge_data = []
            
            # 分组处理数据：按颜色分组
            color_groups = {}
            edge_by_color = {}
            
            # 分离板材数据和封边条数据，并按颜色分组
            for item in data:
                if len(item) < 6:
                    continue
                _, color, material, thickness, quantity, unit = item
                # 跳过封边条数据和空行（空行的color为空）
                if material == "封边条" or not color:
                    # 只处理封边条数据，空行跳过
                    if material == "封边条":
                        # 按颜色存储封边条数据
                        if color not in edge_by_color:
                            edge_by_color[color] = 0
                        # 确保quantity是有效的数字
                        try:
                            edge_by_color[color] += int(quantity)
                        except (ValueError, TypeError):
                            pass
                else:
                    # 按颜色存储板材数据
                    if color not in color_groups:
                        color_groups[color] = []
                    # 确保quantity是有效的数字
                    try:
                        quantity = int(quantity)
                        color_groups[color].append((material, thickness, quantity, unit))
                    except (ValueError, TypeError):
                        pass
            
            # 初始化序号
            serial_number = 1
            
            # 记录已处理的颜色，确保每个颜色只处理一次
            processed_colors = set()
            
            # 填充数据：按颜色分组，同一颜色只显示一行
            for color, plate_items in color_groups.items():
                # 如果该颜色已经处理过，跳过
                if color in processed_colors:
                    continue
                # 标记该颜色为已处理
                processed_colors.add(color)
                # 合并同一颜色下的所有材质数据
                total_thickness_data = {
                    "18": 0,
                    "9": 0,
                    "5": 0
                }
                # 获取主材质（有18板厚的材质）
                main_material = ""
                
                for material, thickness, quantity, unit in plate_items:
                    # 累加不同材质的厚度数据
                    if thickness in total_thickness_data:
                        total_thickness_data[thickness] += quantity
                    # 记录主材质（有18板厚的材质）
                    if thickness == "18" and not main_material:
                        main_material = material
                
                # 如果没有找到有18板厚的材质，使用第一个材质作为主材质
                if not main_material and plate_items:
                    main_material = plate_items[0][0]
                
                # 检查是否有数据
                has_data = False
                for thickness in ["18", "9", "5"]:
                    if total_thickness_data[thickness] > 0:
                        has_data = True
                        break
                
                if has_data:
                    # 填充序号 - 序号列是第1列（A列）
                    worksheet.cell(row=current_row, column=1, value=serial_number).alignment = center_alignment
                    serial_number += 1
                    
                    # 填充颜色 - 颜色列是第3列（C列）
                    worksheet.cell(row=current_row, column=3, value=color).alignment = center_alignment
                    
                    # 填充18厘数据 - 18厘列是第4列（D列）
                    if total_thickness_data["18"] > 0:
                        worksheet.cell(row=current_row, column=4, value=total_thickness_data["18"]).alignment = center_alignment
                    # 填充9厘数据 - 9厘列是第5列（E列）
                    if total_thickness_data["9"] > 0:
                        worksheet.cell(row=current_row, column=5, value=total_thickness_data["9"]).alignment = center_alignment
                    # 填充5厘数据 - 5厘列是第6列（F列）
                    if total_thickness_data["5"] > 0:
                        worksheet.cell(row=current_row, column=6, value=total_thickness_data["5"]).alignment = center_alignment
                    
                    # 填充封边条数据到G列（封边条）
                    if color in edge_by_color and edge_by_color[color] > 0:
                        worksheet.cell(row=current_row, column=7, value=edge_by_color[color]).alignment = center_alignment
                    
                    # 填充材质+规格到H列（材质多层、欧松），只有当有18板厚时才填充
                    if total_thickness_data["18"] > 0:
                        material_str = f"{main_material} {material_spec}"
                        worksheet.cell(row=current_row, column=8, value=material_str).alignment = center_alignment
                    
                    # 设置边框 - 从序号列（第1列）到备注列（第9列）
                    for col in range(1, 10):  # 序号到备注列
                        cell = worksheet.cell(row=current_row, column=col)
                        cell.border = border
                    
                    # 下一行
                    current_row += 1
            
            # 设置行高：从序号行往下，有内容的行高都设置为25
            max_row = worksheet.max_row
            for row in range(3, max_row + 1):  # 从第3行（序号行）开始
                # 检查该行是否有内容
                has_content = False
                for col in range(1, 10):  # 检查前9列
                    cell = worksheet.cell(row=row, column=col)
                    if cell.value is not None and cell.value != "":
                        has_content = True
                        break
                # 如果有内容，设置行高为25
                if has_content:
                    worksheet.row_dimensions[row].height = 25
            
            # 保存文件
            workbook.save(output_path)
            
        except Exception as e:
            print(f"生成Excel文件失败：{str(e)}")