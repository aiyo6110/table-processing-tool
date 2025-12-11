import openpyxl
from openpyxl.styles import Border, Side, Alignment, numbers

class ExcelUtils:
    """
    通用Excel处理工具类
    """
    
    @staticmethod
    def get_border_style():
        """
        获取边框样式
        """
        return Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )
    
    @staticmethod
    def get_center_alignment():
        """
        获取居中对齐样式
        """
        return Alignment(
            horizontal='center',
            vertical='center'
        )
    
    @staticmethod
    def get_left_alignment():
        """
        获取左对齐样式
        """
        return Alignment(
            horizontal='left',
            vertical='center'
        )
    
    @staticmethod
    def get_number_format():
        """
        获取数字格式
        """
        return numbers.FORMAT_NUMBER
    
    @staticmethod
    def adjust_column_widths(sheet):
        """
        调整列宽，适合显示所有文字和A4纸打印
        """
        for column in sheet.columns:
            max_length = 0
            column_letter = openpyxl.utils.get_column_letter(column[0].column)
            
            for cell in column:
                if cell.value:
                    cell_length = len(str(cell.value))
                    if cell_length > max_length:
                        max_length = cell_length
            
            # 设置列宽，增加余量，确保内容不拥挤
            adjusted_width = min(max_length + 5, 40)  # 最大宽度调整为40，增加余量到5
            sheet.column_dimensions[column_letter].width = adjusted_width
    
    @staticmethod
    def extract_project_address(sheet):
        """
        提取项目地址
        """
        for row in sheet.iter_rows(max_row=10):
            for cell in row:
                if cell.value and isinstance(cell.value, str):
                    if "项目地址" in cell.value:
                        # 提取项目地址内容，去掉"项目地址："前缀
                        address = cell.value.split("项目地址：")[-1].strip()
                        return address
        return "未找到项目地址"
    
    @staticmethod
    def find_header_row(sheet):
        """
        找到名称、规格行
        """
        for row in sheet.iter_rows():
            cell_values = [cell.value for cell in row if cell.value]
            if "名称" in cell_values and "规格" in cell_values:
                return row[0].row
        return 5  # 默认第5行
    
    @staticmethod
    def process_merged_cells(sheet):
        """
        处理合并单元格，将内容填充到取消合并后的所有单元格
        """
        # 记录所有合并单元格的内容
        merged_cell_data = []
        for merged_range in sheet.merged_cells.ranges.copy():
            top_left_cell = sheet.cell(row=merged_range.min_row, column=merged_range.min_col)
            merged_cell_data.append({
                'min_row': merged_range.min_row,
                'max_row': merged_range.max_row,
                'min_col': merged_range.min_col,
                'max_col': merged_range.max_col,
                'value': top_left_cell.value
            })
        
        # 取消所有合并单元格
        for merged_range in sheet.merged_cells.ranges.copy():
            sheet.unmerge_cells(str(merged_range))
        
        # 将内容填充到取消合并后的所有单元格中
        for data in merged_cell_data:
            for row in range(data['min_row'], data['max_row'] + 1):
                for col in range(data['min_col'], data['max_col'] + 1):
                    sheet.cell(row=row, column=col).value = data['value']
    
    @staticmethod
    def set_cell_style(cell, border=None, alignment=None, number_format=None):
        """
        设置单元格样式
        """
        if border:
            cell.border = border
        if alignment:
            cell.alignment = alignment
        if number_format:
            cell.number_format = number_format
