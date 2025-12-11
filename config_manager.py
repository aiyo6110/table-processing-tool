import configparser
import os

class ConfigManager:
    def __init__(self, config_path=None):
        # 确保配置文件创建在脚本所在的目录下
        script_dir = os.path.dirname(os.path.abspath(__file__))
        self.config_path = config_path or os.path.join(script_dir, "config.ini")
        self.config = configparser.ConfigParser()
        self._load_config()
        # 检查配置文件是否存在或者是否为空
        if not self.config.sections():
            # 创建默认配置文件
            self._create_default_config()
            self._load_config()
        # 检查配置文件是否使用旧格式（英文节名），如果是则重新创建
        elif "General" in self.config:
            # 删除旧配置文件
            os.remove(self.config_path)
            # 重新创建默认配置文件
            self.config = configparser.ConfigParser()
            self._create_default_config()
            self._load_config()
    
    def _create_default_config(self):
        """创建默认配置文件"""
        if not os.path.exists(self.config_path):
            self.config["通用设置"] = {
                "窗口标题": "表格处理综合工具",
                "窗口大小": "950x950"
            }
            self.config["客户信息"] = {
                "默认客户地址": ""
            }
            self.config["门板拆单"] = {
                "默认晶钢门颜色": "",
                "默认玻璃门颜色": "",
                "默认柜体颜色": ""
            }
            self.config["截图参数"] = {
                "封边条参数": "3.5"
            }
            self.config["OCR配置"] = {
                "API Key": "ioabyDr7XZVgegqrmFzDqmQw",
                "Secret Key": "faN6gabgI21Hg7G5IoqUTrhAMsXJGxyz"
            }
            self.config["五金单参数"] = {
                "默认订单类型": "工厂单",
                "默认30mm螺丝数量": "30",
                "默认15mm螺丝系数": "1.5",
                "默认玻璃胶数量": "3",
                "默认玻璃胶颜色": "瓷白"
            }
            self.save_config()
    
    def _load_config(self):
        """加载配置文件"""
        self.config.read(self.config_path, encoding="utf-8")
    
    def save_config(self):
        """保存配置文件"""
        with open(self.config_path, "w", encoding="utf-8") as f:
            self.config.write(f)
    
    # 获取配置方法
    def get_general_config(self):
        """获取通用配置"""
        return {
            "window_title": self.config["通用设置"]["窗口标题"],
            "window_geometry": self.config["通用设置"]["窗口大小"]
        }
    
    def get_customer_config(self):
        """获取客户配置"""
        return {
            "default_address": self.config["客户信息"]["默认客户地址"]
        }
    
    def get_panel_order_config(self):
        """获取面板订单配置"""
        return {
            "default_crystal_door_color": self.config["门板拆单"]["默认晶钢门颜色"],
            "default_glass_door_color": self.config["门板拆单"]["默认玻璃门颜色"],
            "default_cabinet_color": self.config["门板拆单"]["默认柜体颜色"]
        }
    
    def get_screenshot_config(self):
        """获取截图配置"""
        return {
            "edge_param": self.config["截图参数"]["封边条参数"]
        }
    
    def get_ocr_config(self):
        """获取OCR配置"""
        return {
            "api_key": self.config["OCR配置"]["API Key"],
            "secret_key": self.config["OCR配置"]["Secret Key"]
        }
    
    def get_hardware_config(self):
        """获取五金单配置"""
        return {
            "default_order_type": self.config["五金单参数"]["默认订单类型"],
            "default_screw_30mm": self.config["五金单参数"]["默认30mm螺丝数量"],
            "default_screw_15mm_factor": self.config["五金单参数"]["默认15mm螺丝系数"],
            "default_glass_glue": self.config["五金单参数"]["默认玻璃胶数量"],
            "default_glass_glue_color": self.config["五金单参数"]["默认玻璃胶颜色"]
        }
    
    # 设置配置方法
    def set_customer_config(self, default_address):
        """设置客户配置"""
        self.config["客户信息"]["默认客户地址"] = default_address
        self.save_config()
    
    def set_panel_order_config(self, default_crystal_door_color, default_glass_door_color, default_cabinet_color):
        """设置面板订单配置"""
        self.config["门板拆单"]["默认晶钢门颜色"] = default_crystal_door_color
        self.config["门板拆单"]["默认玻璃门颜色"] = default_glass_door_color
        self.config["门板拆单"]["默认柜体颜色"] = default_cabinet_color
        self.save_config()
    
    def set_screenshot_config(self, edge_param):
        """设置截图配置"""
        self.config["截图参数"]["封边条参数"] = edge_param
        self.save_config()
    
    def set_ocr_config(self, api_key, secret_key):
        """设置OCR配置"""
        self.config["OCR配置"]["API Key"] = api_key
        self.config["OCR配置"]["Secret Key"] = secret_key
        self.save_config()
    
    def set_hardware_config(self, default_order_type, default_screw_30mm, default_screw_15mm_factor, default_glass_glue, default_glass_glue_color):
        """设置五金单配置"""
        self.config["五金单参数"]["默认订单类型"] = default_order_type
        self.config["五金单参数"]["默认30mm螺丝数量"] = default_screw_30mm
        self.config["五金单参数"]["默认15mm螺丝系数"] = default_screw_15mm_factor
        self.config["五金单参数"]["默认玻璃胶数量"] = default_glass_glue
        self.config["五金单参数"]["默认玻璃胶颜色"] = default_glass_glue_color
        self.save_config()