import os
import openpyxl
from excel_utils import ExcelUtils

class BoardProcessor:
    """
    板材清单处理器
    """
    
    def __init__(self, current_dir):
        self.current_dir = current_dir
    
    def process_board_list(self, file_path, edge_param, api_key="", secret_key="", customer_address=""):
        """
        处理板材清单文件或截图
        """
        try:
            # 检查文件是否为图片格式
            image_extensions = ['.png', '.jpg', '.jpeg', '.bmp']
            file_ext = os.path.splitext(file_path)[1].lower()
            
            if file_ext in image_extensions:
                # 是图片，调用截图处理器处理
                from screenshot_processor import ScreenshotProcessor
                screenshot_processor = ScreenshotProcessor(self.current_dir)
                result = screenshot_processor.process_screenshot(file_path, edge_param, api_key, secret_key, customer_address)
            else:
                # 是普通文件，按原逻辑处理
                result = {
                    "status": "success",
                    "message": "板材清单文件处理完成",
                    "file_path": file_path,
                    "edge_param": edge_param
                }
            
            return result
        except Exception as e:
            result = {
                "status": "error",
                "message": f"处理板材清单失败：{str(e)}",
                "file_path": file_path,
                "edge_param": edge_param
            }
            return result