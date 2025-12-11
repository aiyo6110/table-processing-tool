import os
import openpyxl
from excel_utils import ExcelUtils

class HardwareProcessor:
    """
    五金单处理器
    """
    
    def __init__(self, current_dir):
        self.current_dir = current_dir
    
    def process_hardware(self, file_path, customer_address="", order_type="工厂单", screw_30mm=30, screw_15mm_factor=1.5, glass_glue=3, glass_glue_color="瓷白"):
        """
        处理五金单文件
        """
        try:
            # 确定输出文件路径
            output_path = os.path.join(self.current_dir, f"{customer_address}.xlsx") if customer_address else None
            project_address = ""
            
            # 如果没有客户地址，提取项目地址用于生成文件名
            if not output_path:
                # 先加载输入文件获取项目地址
                temp_workbook = openpyxl.load_workbook(file_path)
                temp_sheet = temp_workbook.active
                project_address = ExcelUtils.extract_project_address(temp_sheet)
                temp_workbook.close()
                output_path = os.path.join(self.current_dir, f"{project_address}.xlsx")
            
            # 检查输出文件是否存在
            if os.path.exists(output_path):
                # 使用已有的表格文件
                workbook = openpyxl.load_workbook(output_path)
            else:
                # 使用模板文件
                template_path = os.path.join(self.current_dir, "test.xlsx")
                if not os.path.exists(template_path):
                    return {
                        "status": "error",
                        "message": f"模板文件不存在：{template_path}",
                        "file_path": file_path
                    }
                workbook = openpyxl.load_workbook(template_path)
            
            # 选择五金单工作表
            hardware_sheet = None
            for sheet_name in workbook.sheetnames:
                if "五金单" in sheet_name:
                    hardware_sheet = workbook[sheet_name]
                    break
            
            if not hardware_sheet:
                # 如果没有五金单工作表，创建一个
                hardware_sheet = workbook.create_sheet(title="五金单")
            
            # 处理输入的五金单表格
            input_workbook = openpyxl.load_workbook(file_path)
            input_sheet = input_workbook.active
            
            # 提取项目地址（如果之前没有提取）
            if not project_address:
                project_address = ExcelUtils.extract_project_address(input_sheet)
            
            # 找到名称、规格行
            header_row = ExcelUtils.find_header_row(input_sheet)
            
            # 处理合并单元格
            ExcelUtils.process_merged_cells(input_sheet)
            
            # 提取五金数据
            hardware_data = []
            for row in input_sheet.iter_rows(min_row=header_row + 1):
                row_data = [cell.value for cell in row]
                # 跳过空行
                if any(cell_value for cell_value in row_data):
                    hardware_data.append(row_data)
            
            # 计算15mm螺丝数量
            # 初始化计数器
            drawer_slides = 0
            hinges = 0
            clothes_rail_holders = 0
            handles = 0
            
            # 遍历五金数据，统计各种配件数量
            for row_data in hardware_data:
                if len(row_data) >= 5:  # 确保有足够的列
                    name = row_data[0] if row_data[0] else ""
                    quantity = row_data[3] if row_data[3] else 0  # 数量在第4列（索引3）
                    
                    # 尝试将数量转换为数字
                    if isinstance(quantity, str):
                        try:
                            quantity = int(quantity)
                        except ValueError:
                            try:
                                quantity = float(quantity)
                            except ValueError:
                                quantity = 0
                    
                    # 统计各种配件数量
                    if isinstance(name, str):
                        name_lower = name.lower()
                        if "抽屉滑轨" in name_lower or "滑轨" in name_lower:
                            drawer_slides += quantity
                        elif "铰链" in name_lower:
                            hinges += quantity
                        elif "衣通座" in name_lower:
                            clothes_rail_holders += quantity
                        elif "拉手" in name_lower or "把手" in name_lower:
                            handles += quantity
            
            # 计算15mm螺丝数量
            screw_15mm = (drawer_slides * 8 + hinges * 6 + clothes_rail_holders * 2 + handles * 2) * screw_15mm_factor
            
            # 创建样式
            border = ExcelUtils.get_border_style()
            center_alignment = ExcelUtils.get_center_alignment()
            number_format = ExcelUtils.get_number_format()
            
            # 先清除五金单工作表中的所有内容
            # 第一步：先删除所有合并单元格，避免处理只读的合并单元格
            for merged_cell in hardware_sheet.merged_cells.ranges.copy():
                hardware_sheet.unmerge_cells(str(merged_cell))
            
            # 第二步：获取工作表的最大行数和列数
            max_row = hardware_sheet.max_row
            max_col = hardware_sheet.max_column
            
            # 第三步：清除所有单元格内容
            for row in range(1, max_row + 1):
                for col in range(1, max_col + 1):
                    hardware_sheet.cell(row=row, column=col).value = None
            
            # 设置五金单表头
            hardware_sheet.cell(row=1, column=1).value = f"{project_address} 五金单"
            # 合并第一行
            hardware_sheet.merge_cells(start_row=1, start_column=1, end_row=1, end_column=6)
            
            # 设置抬头行行高为35
            hardware_sheet.row_dimensions[1].height = 35
            
            # 为合并后的第一行（抬头行）添加边框、居中对齐、字体加粗和字号14
            merged_header_cell = hardware_sheet.cell(row=1, column=1)
            ExcelUtils.set_cell_style(merged_header_cell, border=border, alignment=center_alignment)
            
            # 设置字体样式：加粗、字号14
            font = openpyxl.styles.Font(bold=True, size=14)
            merged_header_cell.font = font
            
            # 设置第二行表头
            hardware_sheet.cell(row=2, column=1).value = "名称"
            hardware_sheet.cell(row=2, column=2).value = "规格"
            hardware_sheet.cell(row=2, column=3).value = "颜色"
            hardware_sheet.cell(row=2, column=4).value = "数量/块"
            hardware_sheet.cell(row=2, column=5).value = "单位"
            hardware_sheet.cell(row=2, column=6).value = "备注"
            
            # 为第二行表头添加边框和居中对齐
            for col in range(1, 7):
                header_cell = hardware_sheet.cell(row=2, column=col)
                ExcelUtils.set_cell_style(header_cell, border=border, alignment=center_alignment)
            
            # 在名称、规格行下方加入"工厂拣配"行
            # 插入一行
            hardware_sheet.insert_rows(3, 1)
            # 合并单元格
            hardware_sheet.merge_cells(start_row=3, start_column=1, end_row=3, end_column=6)
            # 设置内容
            factory_pick_cell = hardware_sheet.cell(row=3, column=1)
            factory_pick_cell.value = "工厂拣配"
            # 设置字体：加粗、字号12、居中
            factory_pick_cell.font = openpyxl.styles.Font(bold=True, size=12)
            factory_pick_cell.alignment = openpyxl.styles.Alignment(horizontal='center', vertical='center')
            # 设置边框
            ExcelUtils.set_cell_style(factory_pick_cell, border=border, alignment=center_alignment)
            
            # 清除表头行以下的所有数据行（如果有）
            max_row = hardware_sheet.max_row
            data_start_row = 4  # 数据从第4行开始（第3行是工厂拣配）
            if max_row >= data_start_row:
                # 删除从data_start_row到max_row的所有行
                hardware_sheet.delete_rows(data_start_row, max_row - data_start_row + 1)
            
            # 填充五金数据，并记录连接件的位置
            connector_row = 0
            for i, data in enumerate(hardware_data, start=4):
                for j, value in enumerate(data, start=1):
                    if j <= 6:  # 只填充前6列
                        hardware_sheet.cell(row=i, column=j).value = value
                
                # 检查当前行是否为连接件
                if len(data) > 0 and isinstance(data[0], str):
                    if "连接件" in data[0]:
                        connector_row = i
            
            # 如果没有找到连接件，默认放在最后一行
            if connector_row == 0:
                connector_row = hardware_sheet.max_row
            
            # 在连接件下方插入两行新行：15mm螺丝和30mm螺丝
            # 先插入两行空行
            hardware_sheet.insert_rows(connector_row + 1, 2)
            
            # 添加15mm螺丝行
            hardware_sheet.cell(row=connector_row + 1, column=1).value = "15mm螺丝"
            hardware_sheet.cell(row=connector_row + 1, column=4).value = round(screw_15mm)
            hardware_sheet.cell(row=connector_row + 1, column=5).value = "颗"
            
            # 添加30mm螺丝行
            hardware_sheet.cell(row=connector_row + 2, column=1).value = "30mm螺丝"
            hardware_sheet.cell(row=connector_row + 2, column=4).value = screw_30mm
            hardware_sheet.cell(row=connector_row + 2, column=5).value = "颗"
            
            # 加工单特殊处理
            if order_type == "加工单":
                # 找到30mm螺丝行
                screw_30mm_row = connector_row + 2
                # 在30mm螺丝行下方插入一行
                hardware_sheet.insert_rows(screw_30mm_row + 1, 1)
                # 合并单元格
                hardware_sheet.merge_cells(start_row=screw_30mm_row + 1, start_column=1, end_row=screw_30mm_row + 1, end_column=6)
                # 设置内容
                store_pick_cell = hardware_sheet.cell(row=screw_30mm_row + 1, column=1)
                store_pick_cell.value = "店面拣配"
                # 设置字体：加粗、字号12、居中
                store_pick_cell.font = openpyxl.styles.Font(bold=True, size=12)
                store_pick_cell.alignment = openpyxl.styles.Alignment(horizontal='center', vertical='center')
                # 设置边框
                ExcelUtils.set_cell_style(store_pick_cell, border=border, alignment=center_alignment)
                
                # 设置背景颜色：白色，背景1，深色15%（RGB: #F2F2F2）
                light_gray_fill = openpyxl.styles.PatternFill(start_color='F2F2F2', end_color='F2F2F2', fill_type='solid')
            
            # 添加玻璃胶信息（使用GUI用户输入）- 放在最后一行
            # 先插入一行
            hardware_sheet.insert_rows(hardware_sheet.max_row + 1, 1)
            # 设置玻璃胶信息
            glass_glue_row = hardware_sheet.max_row
            hardware_sheet.cell(row=glass_glue_row, column=1).value = "玻璃胶"
            hardware_sheet.cell(row=glass_glue_row, column=2).value = f"{glass_glue_color}玻璃胶"
            hardware_sheet.cell(row=glass_glue_row, column=3).value = glass_glue_color
            hardware_sheet.cell(row=glass_glue_row, column=4).value = glass_glue
            hardware_sheet.cell(row=glass_glue_row, column=5).value = "支"
            
            # 处理背景颜色 - 只有加工单时填充，填充颜色为D9D9D9
            if order_type == "加工单":
                # 设置加工单背景颜色为D9D9D9
                gray_fill = openpyxl.styles.PatternFill(start_color='D9D9D9', end_color='D9D9D9', fill_type='solid')
                # 获取所有行
                max_data_row = hardware_sheet.max_row
                # 从"店面简配"行开始向下设置背景色
                for row in range(screw_30mm_row + 1, max_data_row + 1):
                    # 检查该行是否有内容
                    has_content = False
                    for col in range(1, 7):
                        cell = hardware_sheet.cell(row=row, column=col)
                        if cell.value is not None and cell.value != "":
                            has_content = True
                            break
                    
                    # 如果有内容，设置背景色
                    if has_content:
                        for col in range(1, 7):
                            cell = hardware_sheet.cell(row=row, column=col)
                            cell.fill = gray_fill
            
            # 设置行高为25
            for row in range(1, hardware_sheet.max_row + 1):
                hardware_sheet.row_dimensions[row].height = 25
            
            # 调整列宽
            ExcelUtils.adjust_column_widths(hardware_sheet)
            
            # 为所有数据单元格添加样式
            for row in range(2, hardware_sheet.max_row + 1):  # 从第2行（表头行）开始
                for col in range(1, 7):  # 前6列
                    cell = hardware_sheet.cell(row=row, column=col)
                    # 转换数字格式
                    if isinstance(cell.value, str):
                        try:
                            # 尝试转换为整数
                            cell.value = int(cell.value)
                            ExcelUtils.set_cell_style(cell, border=border, alignment=center_alignment, number_format=number_format)
                        except ValueError:
                            try:
                                # 尝试转换为浮点数
                                cell.value = float(cell.value)
                                ExcelUtils.set_cell_style(cell, border=border, alignment=center_alignment, number_format=number_format)
                            except ValueError:
                                # 不是数字，保持原样
                                ExcelUtils.set_cell_style(cell, border=border, alignment=center_alignment)
                    elif isinstance(cell.value, (int, float)):
                        # 已经是数字，设置数字格式
                        ExcelUtils.set_cell_style(cell, border=border, alignment=center_alignment, number_format=number_format)
                    else:
                        # 其他类型，只设置边框和居中对齐
                        ExcelUtils.set_cell_style(cell, border=border, alignment=center_alignment)
            
            # 保存文件
            workbook.save(output_path)
            
            # 关闭工作簿
            workbook.close()
            input_workbook.close()
            
            result = {
                "status": "success",
                "message": "五金单文件处理完成",
                "file_path": file_path,
                "output_file": output_path
            }
            return result
        except Exception as e:
            result = {
                "status": "error",
                "message": f"处理五金单失败：{str(e)}",
                "file_path": file_path
            }
            return result