import os
import sys
import tkinter as tk
import json
import math
import re
import pandas as pd
from utils import get_exe_dir
import openpyxl

# 导入模块化组件
from excel_utils import ExcelUtils
from hardware_processor import HardwareProcessor
from board_processor import BoardProcessor
from screenshot_processor import ScreenshotProcessor

# 添加百度OCR支持
sys.path.append(os.path.join(os.path.dirname(__file__), '板材清单生成器'))
from baidu_ocr import BaiduOCR

class FunctionManager:
    def __init__(self):
        self.current_dir = get_exe_dir()
        # 初始化各功能处理器
        self.excel_utils = ExcelUtils()
        self.hardware_processor = HardwareProcessor(self.current_dir)
        self.board_processor = BoardProcessor(self.current_dir)
        self.screenshot_processor = ScreenshotProcessor(self.current_dir)
        # 不在这里初始化OCR，而是在需要时动态初始化
        self.ocr = None
        
    def process_door_panel(self, file_path, crystal_door_color, use_crystal_door, 
                          glass_door_color, use_glass_door, 
                          cabinet_color, use_cabinet):
        """
        处理门板文件
        """
        result = {
            "status": "success",
            "message": "门板文件处理完成",
            "file_path": file_path
        }
        return result
    
    def process_hardware(self, file_path, customer_address="", order_type="工厂单", screw_30mm=30, screw_15mm_factor=1.5, glass_glue=3, glass_glue_color="瓷白"):
        """
        处理五金单文件
        """
        return self.hardware_processor.process_hardware(file_path, customer_address, order_type, screw_30mm, screw_15mm_factor, glass_glue, glass_glue_color)
    
    def process_sliding_door(self, file_path):
        """
        处理移门文件
        """
        result = {
            "status": "success",
            "message": "移门文件处理完成",
            "file_path": file_path
        }
        return result
    
    def process_board_list(self, file_path, edge_param, api_key="", secret_key="", customer_address=""):
        """
        处理板材清单文件或截图
        """
        return self.board_processor.process_board_list(file_path, edge_param, api_key, secret_key, customer_address)
    
    def take_screenshot(self, edge_param):
        """
        执行截图操作
        """
        try:
            # 导入pyautogui库，实现截图功能
            import pyautogui
            
            # 创建临时窗口用于选择截图区域
            screenshot_root = tk.Tk()
            screenshot_root.attributes('-fullscreen', True)
            screenshot_root.attributes('-alpha', 0.3)
            screenshot_root.attributes('-topmost', True)
            screenshot_root.configure(bg='black')
            
            # 定义变量
            start_x, start_y = 0, 0
            end_x, end_y = 0, 0
            rect_id = None
            cancelled = False
            
            # 创建画布
            canvas = tk.Canvas(screenshot_root, cursor='cross', bg='black')
            canvas.pack(fill=tk.BOTH, expand=True)
            
            # 鼠标按下事件
            def on_mouse_down(event):
                nonlocal start_x, start_y, rect_id
                start_x = event.x_root
                start_y = event.y_root
                rect_id = canvas.create_rectangle(0, 0, 0, 0, outline='red', width=2, fill='white')
                # 阻止事件传播
                return 'break'
            
            # 鼠标移动事件
            def on_mouse_move(event):
                nonlocal end_x, end_y, rect_id
                end_x = event.x_root
                end_y = event.y_root
                if rect_id:
                    canvas.coords(rect_id, start_x, start_y, end_x, end_y)
                # 阻止事件传播
                return 'break'
            
            # 鼠标释放事件
            def on_mouse_up(event):
                nonlocal end_x, end_y
                end_x = event.x_root
                end_y = event.y_root
                screenshot_root.quit()
                # 阻止事件传播
                return 'break'
            
            # 鼠标右键事件 - 退出截图
            def on_mouse_right(event):
                nonlocal cancelled
                cancelled = True
                # 获取焦点，防止事件传播
                event.widget.focus_set()
                # 使用quit()退出mainloop，而不是直接destroy()
                screenshot_root.quit()
                # 阻止事件传播
                return 'break'
            
            # ESC键事件 - 退出截图
            def on_escape(event):
                nonlocal cancelled
                cancelled = True
                # 使用quit()退出mainloop，而不是直接destroy()
                screenshot_root.quit()
                # 阻止事件传播
                return 'break'
            
            # 绑定事件
            canvas.bind('<Button-1>', on_mouse_down)
            canvas.bind('<B1-Motion>', on_mouse_move)
            canvas.bind('<ButtonRelease-1>', on_mouse_up)
            canvas.bind('<Button-3>', on_mouse_right)  # 鼠标右键
            screenshot_root.bind('<Escape>', on_escape)  # ESC键，只绑定到当前窗口
            
            # 显示选择窗口
            try:
                screenshot_root.mainloop()
            except tk.TclError:
                # 捕获窗口被销毁时的错误
                pass
            
            # 统一销毁截图窗口
            try:
                screenshot_root.destroy()
            except tk.TclError:
                # 窗口已被销毁，忽略
                pass
            
            # 如果用户取消了截图，直接返回
            if cancelled:
                result = {
                    "status": "cancelled",
                    "message": "截图已取消",
                    "edge_param": edge_param
                }
                return result
            
            # 计算截图区域
            left = min(start_x, end_x)
            top = min(start_y, end_y)
            width = abs(end_x - start_x)
            height = abs(end_y - start_y)
            
            # 确保选择了有效的区域
            if width < 50 or height < 50:
                result = {
                    "status": "error",
                    "message": "截图区域太小，请重新选择",
                    "edge_param": edge_param
                }
                return result
            
            # 截取选择的区域
            screenshot = pyautogui.screenshot(region=(left, top, width, height))
            
            # 保存截图
            screenshot_path = os.path.join(self.current_dir, "screenshot_temp.png")
            screenshot.save(screenshot_path)
            
            result = {
                "status": "success",
                "message": "截图完成",
                "edge_param": edge_param,
                "screenshot_path": screenshot_path
            }
            return result
        except ImportError:
            result = {
                "status": "error",
                "message": "pyautogui库未安装，无法执行截图功能",
                "edge_param": edge_param
            }
            return result
        except Exception as e:
            result = {
                "status": "error",
                "message": f"截图失败：{str(e)}",
                "edge_param": edge_param
            }
            return result
