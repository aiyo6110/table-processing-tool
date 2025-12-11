import tkinter as tk
from tkinter import ttk, messagebox
import os

# 尝试导入tkinterdnd2，用于拖放功能
tkinterdnd2_available = False
try:
    from tkinterdnd2 import TkinterDnD, DND_FILES
    tkinterdnd2_available = True
except ImportError:
    pass

from utils import parse_file_paths, get_file_info
from config_manager import ConfigManager

class GUIManager:
    def __init__(self, root, function_manager):
        self.root = root
        self.function_manager = function_manager
        
        # 初始化配置管理器
        self.config_manager = ConfigManager()
        
        # 加载配置
        general_config = self.config_manager.get_general_config()
        customer_config = self.config_manager.get_customer_config()
        panel_order_config = self.config_manager.get_panel_order_config()
        screenshot_config = self.config_manager.get_screenshot_config()
        ocr_config = self.config_manager.get_ocr_config()
        hardware_config = self.config_manager.get_hardware_config()
        
        # 设置窗口标题和大小
        self.root.title(general_config["window_title"])
        self.root.geometry(general_config["window_geometry"])
        
        # 文件路径变量
        self.file_path = tk.StringVar()
        # 四个功能对应的文件路径变量
        self.file_path_board = tk.StringVar()  # 板材清单
        self.file_path_hardware = tk.StringVar()  # 五金单
        self.file_path_door = tk.StringVar()  # 门板
        self.file_path_sliding = tk.StringVar()  # 移门
        
        # 面板拆单参数变量
        # 晶钢门
        self.crystal_door_color = tk.StringVar(value=panel_order_config["default_crystal_door_color"])
        self.use_crystal_door = tk.BooleanVar(value=False)
        # 玻璃门
        self.glass_door_color = tk.StringVar(value=panel_order_config["default_glass_door_color"])
        self.use_glass_door = tk.BooleanVar(value=False)
        # 柜体
        self.cabinet_color = tk.StringVar(value=panel_order_config["default_cabinet_color"])
        self.use_cabinet = tk.BooleanVar(value=False)
        
        # 截图生成板材清单参数变量
        self.edge_param_var = tk.StringVar(value=screenshot_config["edge_param"])
        # 百度OCR API配置变量
        self.ocr_api_key_var = tk.StringVar(value=ocr_config["api_key"])
        self.ocr_secret_key_var = tk.StringVar(value=ocr_config["secret_key"])
        
        # 客户地址变量
        self.customer_address_var = tk.StringVar(value=customer_config["default_address"])
        
        # 五金单参数变量
        self.order_type_var = tk.StringVar(value=hardware_config["default_order_type"])  # 工厂单/加工单
        self.screw_30mm_var = tk.IntVar(value=int(hardware_config["default_screw_30mm"]))  # 30mm螺丝
        self.screw_15mm_factor_var = tk.DoubleVar(value=float(hardware_config["default_screw_15mm_factor"]))  # 15mm螺丝系数
        self.glass_glue_var = tk.IntVar(value=int(hardware_config["default_glass_glue"]))  # 玻璃胶
        self.glass_glue_color_var = tk.StringVar(value=hardware_config["default_glass_glue_color"])  # 玻璃胶颜色
        
        # 初始化UI
        self.setup_ui()
        # 初始化拖放功能
        self.setup_drag_drop()
        
    def setup_ui(self):
        # 客户地址输入框
        address_frame = tk.Frame(self.root)
        address_frame.pack(pady=10, padx=10, fill=tk.X)
        
        tk.Label(address_frame, text="客户地址:").grid(row=0, column=0, sticky=tk.W, padx=5, pady=5)
        address_entry = tk.Entry(address_frame, textvariable=self.customer_address_var, font=(
            "Arial", 10), width=50)
        address_entry.grid(row=0, column=1, sticky=tk.EW, padx=5, pady=5, columnspan=3)
        
        # 设置列权重，让输入框可以扩展
        address_frame.columnconfigure(1, weight=1)
        address_frame.columnconfigure(2, weight=1)
        address_frame.columnconfigure(3, weight=1)
        
        # 已加载文件显示框
        file_frame = tk.Frame(self.root)
        file_frame.pack(pady=10, padx=10, fill=tk.X)
        
        tk.Label(file_frame, text="已加载文件:").grid(row=0, column=0, sticky=tk.W, padx=5, pady=5)
        
        # 四个功能对应的文件输入框
        # 板材清单
        tk.Label(file_frame, text="柜体:").grid(row=1, column=0, sticky=tk.W, padx=5, pady=2)
        board_entry = tk.Entry(file_frame, textvariable=self.file_path_board, state=tk.DISABLED)
        board_entry.grid(row=1, column=1, sticky=tk.EW, padx=5, pady=2, columnspan=2)
        # 添加清除按钮
        tk.Button(file_frame, text="清除", width=6, command=lambda: self.file_path_board.set("")).grid(row=1, column=3, sticky=tk.W, padx=5, pady=2)
        
        # 五金单
        tk.Label(file_frame, text="五金单:").grid(row=2, column=0, sticky=tk.W, padx=5, pady=2)
        hardware_entry = tk.Entry(file_frame, textvariable=self.file_path_hardware, state=tk.DISABLED)
        hardware_entry.grid(row=2, column=1, sticky=tk.EW, padx=5, pady=2, columnspan=2)
        # 添加清除按钮
        tk.Button(file_frame, text="清除", width=6, command=lambda: self.file_path_hardware.set("")).grid(row=2, column=3, sticky=tk.W, padx=5, pady=2)
        
        # 门板
        tk.Label(file_frame, text="门板:").grid(row=3, column=0, sticky=tk.W, padx=5, pady=2)
        door_entry = tk.Entry(file_frame, textvariable=self.file_path_door, state=tk.DISABLED)
        door_entry.grid(row=3, column=1, sticky=tk.EW, padx=5, pady=2, columnspan=2)
        # 添加清除按钮
        tk.Button(file_frame, text="清除", width=6, command=lambda: self.file_path_door.set("")).grid(row=3, column=3, sticky=tk.W, padx=5, pady=2)
        
        # 移门
        tk.Label(file_frame, text="移门:").grid(row=4, column=0, sticky=tk.W, padx=5, pady=2)
        sliding_entry = tk.Entry(file_frame, textvariable=self.file_path_sliding, state=tk.DISABLED)
        sliding_entry.grid(row=4, column=1, sticky=tk.EW, padx=5, pady=2, columnspan=2)
        # 添加清除按钮
        tk.Button(file_frame, text="清除", width=6, command=lambda: self.file_path_sliding.set("")).grid(row=4, column=3, sticky=tk.W, padx=5, pady=2)
        
        # 设置列权重，让输入框可以扩展
        file_frame.columnconfigure(1, weight=1)
        file_frame.columnconfigure(2, weight=1)
        file_frame.columnconfigure(3, weight=0)
        
        # 选项卡区域
        notebook_frame = tk.LabelFrame(self.root, text="功能选择", padx=5, pady=5)
        notebook_frame.pack(pady=10, padx=10, fill=tk.BOTH, expand=True)
        
        # 创建Notebook控件
        self.notebook = ttk.Notebook(notebook_frame)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # 截图生成板材清单选项卡 → 改为板材清单，排第一
        self.screenshot_tab = tk.Frame(self.notebook)
        self.notebook.add(self.screenshot_tab, text="板材清单")
        self.create_screenshot_tab()
        
        # 五金拆单选项卡 → 改为五金单，排第二
        self.hardware_tab = tk.Frame(self.notebook)
        self.notebook.add(self.hardware_tab, text="五金单")
        self.create_hardware_tab()
        
        # 面板拆单选项卡 → 改为门板，排第三
        self.panel_tab = tk.Frame(self.notebook)
        self.notebook.add(self.panel_tab, text="门板")
        self.create_panel_tab()
        
        # 移门拆单选项卡 → 改为移门，排第四
        self.sliding_tab = tk.Frame(self.notebook)
        self.notebook.add(self.sliding_tab, text="移门")
        self.create_sliding_tab()
        
        # 操作按钮区域
        button_frame = tk.Frame(self.root)
        button_frame.pack(pady=15)
        
        # 开始处理按钮
        self.process_button = tk.Button(button_frame, text="开始处理", command=self.process_file, width=15, height=2, bg="green", fg="white", font=("Arial", 12))
        self.process_button.pack(side=tk.LEFT, padx=10)
        
        # 日志输出框
        log_frame = tk.LabelFrame(self.root, text="处理日志", padx=5, pady=5)
        log_frame.pack(pady=10, padx=10, fill=tk.BOTH, expand=True)
        
        scrollbar = tk.Scrollbar(log_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.log_text = tk.Text(log_frame, height=12, width=90, yscrollcommand=scrollbar.set)
        self.log_text.pack(fill=tk.BOTH, expand=True)
        scrollbar.config(command=self.log_text.yview)
        
        self.log("程序启动成功")
        self.log("请直接拖放文件到窗口")
        
    def log(self, message):
        """添加日志"""
        self.log_text.insert(tk.END, message + "\n")
        self.log_text.see(tk.END)
        self.root.update()
    
    def setup_drag_drop(self):
        global tkinterdnd2_available
        if tkinterdnd2_available:
            try:
                # 检查根窗口是否支持拖放
                if hasattr(self.root, 'drop_target_register'):
                    # 直接使用已导入的模块
                    self.root.drop_target_register(DND_FILES)
                    self.root.dnd_bind('<<Drop>>', self.drop_file)
                    self.log("✓ 拖放功能已启用")
                else:
                    self.log("⚠️ 警告：根窗口不支持拖放功能")
                    # 重置可用标志，避免后续错误
                    tkinterdnd2_available = False
            except Exception as e:
                self.log(f"⚠️ 警告：拖放功能初始化失败：{str(e)}")
                # 重置可用标志，避免后续错误
                tkinterdnd2_available = False
        else:
            self.log("⚠️ 警告：tkinterdnd2 未安装或导入失败，拖放功能不可用")
    
    def drop_file(self, event):
        try:
            # 获取拖放的文件路径
            file_paths_str = event.data
            # 解析多个文件路径
            file_paths = parse_file_paths(file_paths_str)
            
            # 对每个文件进行处理
            for file_path in file_paths:
                if file_path:
                    self.process_dropped_file(file_path)
        except Exception as e:
            self.log(f"⚠️ 拖放失败：{str(e)}")
    
    def process_dropped_file(self, file_path):
        """处理单个拖放的文件"""
        # 获取文件名和扩展名
        filename, file_ext, filename_lower = get_file_info(file_path)
        
        # 根据文件名或文件类型分配到对应的功能
        if any(keyword in filename_lower for keyword in ["面板拆单", "门板"]):
            # 门板功能
            self.file_path_door.set(file_path)
            self.log(f"✓ 已选择门板文件：{filename}")
        elif any(keyword in filename_lower for keyword in ["五金拆单", "五金"]):
            # 五金单功能
            self.file_path_hardware.set(file_path)
            self.log(f"✓ 已选择五金单文件：{filename}")
        elif any(keyword in filename_lower for keyword in ["移门拆单", "移门"]):
            # 移门功能
            self.file_path_sliding.set(file_path)
            self.log(f"✓ 已选择移门文件：{filename}")
        elif any(keyword in filename_lower for keyword in ["柜体拆单", "柜体"]):
            # 柜体功能
            self.file_path_board.set(file_path)
            self.log(f"✓ 已选择柜体文件：{filename}")
        elif file_ext in [".png", ".jpg", ".jpeg", ".bmp"]:
            # 图片文件，分配到板材清单功能
            self.file_path_board.set(file_path)
            self.log(f"✓ 已选择板材清单图片文件：{filename}")
        else:
            # 其他文件，默认分配到板材清单功能
            self.file_path_board.set(file_path)
            self.log(f"✓ 已选择板材清单文件：{filename}")
    
    def select_file(self):
        # 获取当前选中的选项卡
        current_tab = self.notebook.index(self.notebook.select())
        tab_names = ["板材清单", "五金单", "门板", "移门"]
        
        # 根据当前选项卡确定文件类型
        if current_tab == 0:  # 板材清单
            # 允许选择图片文件和Excel文件
            from tkinter import filedialog
            filename = filedialog.askopenfilename(
                filetypes=[("图片文件", "*.png;*.jpg;*.jpeg;*.bmp"), ("Excel文件", "*.xlsx"), ("所有文件", "*.*")]
            )
        else:  # 其他功能
            # 只允许选择Excel文件
            from tkinter import filedialog
            filename = filedialog.askopenfilename(
                filetypes=[("Excel文件", "*.xlsx"), ("所有文件", "*.*")]
            )
        
        if filename:
            # 根据当前选项卡将文件路径设置到对应的变量中
            self.process_dropped_file(filename)
    
    def create_panel_tab(self):
        """创建面板拆单选项卡内容"""
        # 晶钢门选项
        tk.Checkbutton(self.panel_tab, text="晶钢门", variable=self.use_crystal_door).grid(row=0, column=0, sticky=tk.W, pady=5, padx=10)
        tk.Label(self.panel_tab, text="晶钢门颜色:").grid(row=0, column=1, padx=(65, 5), sticky=tk.W, pady=5)
        tk.Entry(self.panel_tab, textvariable=self.crystal_door_color, width=20).grid(row=0, column=2, padx=5, sticky=tk.W, pady=5)
        
        # 玻璃门选项
        tk.Checkbutton(self.panel_tab, text="玻璃门", variable=self.use_glass_door).grid(row=1, column=0, sticky=tk.W, pady=5, padx=10)
        tk.Label(self.panel_tab, text="玻璃门颜色:").grid(row=1, column=1, padx=(65, 5), sticky=tk.W, pady=5)
        tk.Entry(self.panel_tab, textvariable=self.glass_door_color, width=20).grid(row=1, column=2, padx=5, sticky=tk.W, pady=5)
        
        # 柜体选项
        tk.Checkbutton(self.panel_tab, text="柜体", variable=self.use_cabinet).grid(row=2, column=0, sticky=tk.W, pady=5, padx=10)
        tk.Label(self.panel_tab, text="柜体颜色:").grid(row=2, column=1, padx=(65, 5), sticky=tk.W, pady=5)
        tk.Entry(self.panel_tab, textvariable=self.cabinet_color, width=20).grid(row=2, column=2, padx=5, sticky=tk.W, pady=5)
    
    def create_hardware_tab(self):
        """创建五金拆单选项卡内容"""
        # 创建主框架
        main_frame = tk.Frame(self.hardware_tab)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # 使用grid布局，精确控制元素位置
        
        # 第一行：单选按钮 - 工厂单/加工单
        tk.Label(main_frame, text="订单类型:").grid(row=0, column=0, sticky=tk.W, padx=5, pady=5)
        radio_container = tk.Frame(main_frame)
        radio_container.grid(row=0, column=1, columnspan=4, sticky=tk.W, pady=5)
        tk.Radiobutton(radio_container, text="工厂单", variable=self.order_type_var, value="工厂单").pack(side=tk.LEFT, padx=5)
        tk.Radiobutton(radio_container, text="加工单", variable=self.order_type_var, value="加工单").pack(side=tk.LEFT, padx=5)
        
        # 第二行：30mm螺丝输入框 - 保持原有布局
        tk.Label(main_frame, text="30mm螺丝:", width=12, anchor=tk.W).grid(row=1, column=0, sticky=tk.W, padx=5, pady=5)
        tk.Entry(main_frame, textvariable=self.screw_30mm_var, width=10).grid(row=1, column=1, sticky=tk.W, padx=5, pady=5)
        tk.Label(main_frame, text="颗", width=3, anchor=tk.W).grid(row=1, column=2, sticky=tk.W, padx=5, pady=5)
        
        # 第三行：15mm螺丝系数输入框 - 保持原有布局
        tk.Label(main_frame, text="15mm螺丝系数:", width=12, anchor=tk.W).grid(row=2, column=0, sticky=tk.W, padx=5, pady=5)
        tk.Entry(main_frame, textvariable=self.screw_15mm_factor_var, width=10).grid(row=2, column=1, sticky=tk.W, padx=5, pady=5)
        tk.Label(main_frame, text="倍", width=3, anchor=tk.W).grid(row=2, column=2, sticky=tk.W, padx=5, pady=5)
        
        # 第四行：玻璃胶输入框和颜色选择菜单 - 调整布局
        tk.Label(main_frame, text="玻璃胶:", width=12, anchor=tk.W).grid(row=3, column=0, sticky=tk.W, padx=5, pady=5)
        
        # 玻璃胶输入框
        tk.Entry(main_frame, textvariable=self.glass_glue_var, width=10).grid(row=3, column=1, sticky=tk.W, padx=5, pady=5)
        
        # 玻璃胶单位"支"，与上方单位垂直对齐
        tk.Label(main_frame, text="支", width=3, anchor=tk.W).grid(row=3, column=2, sticky=tk.W, padx=5, pady=5)
        
        # 颜色选择栏，位于单位后方4个字符（约20px），保持紧凑
        color_frame = tk.Frame(main_frame)
        color_frame.grid(row=3, column=3, columnspan=2, sticky=tk.W, padx=20, pady=5)
        
        # 颜色标签和选择菜单水平紧凑排列
        tk.Label(color_frame, text="颜色:").pack(side=tk.LEFT, padx=(0, 2))
        glass_glue_color_menu = tk.OptionMenu(color_frame, self.glass_glue_color_var, "瓷白", "透明")
        glass_glue_color_menu.pack(side=tk.LEFT, padx=2)
    
    def create_sliding_tab(self):
        """创建移门拆单选项卡内容"""
        tk.Label(self.sliding_tab, text="移门拆单功能开发中...").pack(pady=10, padx=10, anchor=tk.W)
        # 预留移门参数配置区域
        sliding_param_frame = tk.Frame(self.sliding_tab)
        sliding_param_frame.pack(pady=5, padx=10, anchor=tk.W)
        tk.Label(sliding_param_frame, text="移门颜色:").pack(side=tk.LEFT, padx=(0, 5))
        tk.Entry(sliding_param_frame, width=20).pack(side=tk.LEFT)
    
    def create_screenshot_tab(self):
        """创建截图生成板材清单选项卡内容"""
        # 使用左右布局，左侧为参数和按钮，右侧为预览图
        main_frame = tk.Frame(self.screenshot_tab)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # 左侧：参数和按钮
        left_frame = tk.Frame(main_frame)
        left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # 封边条参数
        screenshot_param_frame = tk.Frame(left_frame)
        screenshot_param_frame.pack(pady=10, padx=10, anchor=tk.W)
        tk.Label(screenshot_param_frame, text="封边条参数: ", font=(
            "Arial", 10)).pack(side=tk.LEFT, padx=(0, 5))
        screenshot_param_entry = tk.Entry(screenshot_param_frame, textvariable=self.edge_param_var, font=(
            "Arial", 10), width=10)
        screenshot_param_entry.pack(side=tk.LEFT)
        tk.Label(screenshot_param_frame, text="(默认3.5)", font=(
            "Arial", 10)).pack(side=tk.LEFT, padx=(5, 0))
        
        # 按钮区域
        button_frame = tk.Frame(left_frame)
        button_frame.pack(pady=15, padx=10, anchor=tk.W)
        
        # 截图按钮
        self.screenshot_button = tk.Button(button_frame, text="截图", command=self.take_screenshot, width=10, height=1, bg="blue", fg="white", font=(
            "Arial", 10))
        self.screenshot_button.pack(side=tk.LEFT, padx=10)
        
        # 更改百度Key按钮
        self.change_key_button = tk.Button(button_frame, text="更改百度Key", command=self.change_ocr_key, width=12, height=1, bg="gray", fg="white", font=(
            "Arial", 10))
        self.change_key_button.pack(side=tk.LEFT, padx=10)
        
        # 右侧：截图预览图
        right_frame = tk.Frame(main_frame, borderwidth=1, relief=tk.SUNKEN)
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # 预览图标题
        preview_title = tk.Label(right_frame, text="截图预览", font=("Arial", 10, "bold"))
        preview_title.pack(pady=5)
        
        # 预览图区域 - 改为扁长的长方形，适应16:9比例
        self.preview_label = tk.Label(right_frame, text="点击截图按钮开始截图", bg="lightgray", width=80, height=15)
        self.preview_label.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # 添加提示文本
        preview_hint = tk.Label(right_frame, text="(点击截图生成预览)", font=("Arial", 8, "italic"))
        preview_hint.pack(pady=5)
    
    def process_file(self):
        """开始处理文件，自动检测所有已加载的文件"""
        # 记录处理开始
        self.log("="*60)
        self.log("开始处理...")
        
        # 获取客户地址
        customer_address = self.customer_address_var.get()
        
        # 定义功能列表，包含功能名称、文件路径变量、处理函数和所需参数
        functions = [
            {
                "name": "板材清单",
                "file_var": self.file_path_board,
                "function": self.function_manager.process_board_list,
                "params": {
                    "edge_param": self.edge_param_var.get(),
                    "api_key": self.ocr_api_key_var.get(),
                    "secret_key": self.ocr_secret_key_var.get(),
                    "customer_address": customer_address
                }
            },
            {
                "name": "五金单",
                "file_var": self.file_path_hardware,
                "function": self.function_manager.process_hardware,
                "params": {
                    "customer_address": customer_address,
                    "order_type": self.order_type_var.get(),
                    "screw_30mm": self.screw_30mm_var.get(),
                    "screw_15mm_factor": self.screw_15mm_factor_var.get(),
                    "glass_glue": self.glass_glue_var.get(),
                    "glass_glue_color": self.glass_glue_color_var.get()
                }
            },
            {
                "name": "门板",
                "file_var": self.file_path_door,
                "function": self.function_manager.process_door_panel,
                "params": {
                    "crystal_door_color": self.crystal_door_color.get(),
                    "use_crystal_door": self.use_crystal_door.get(),
                    "glass_door_color": self.glass_door_color.get(),
                    "use_glass_door": self.use_glass_door.get(),
                    "cabinet_color": self.cabinet_color.get(),
                    "use_cabinet": self.use_cabinet.get()
                }
            },
            {
                "name": "移门",
                "file_var": self.file_path_sliding,
                "function": self.function_manager.process_sliding_door,
                "params": {}
            }
        ]
        
        # 统计成功和失败的数量
        success_count = 0
        failed_count = 0
        
        # 收集输出文件路径
        output_files = []
        
        # 遍历所有功能，处理已加载的文件
        for func_info in functions:
            file_path = func_info["file_var"].get()
            
            # 检查是否有文件
            if not file_path:
                # 对于板材清单，检查是否有截图
                if func_info["name"] == "板材清单" and hasattr(self, 'current_screenshot_path') and self.current_screenshot_path:
                    file_path = self.current_screenshot_path
                else:
                    continue
            
            # 处理文件
            try:
                self.log(f"开始处理：{func_info['name']}")
                self.log(f"选择的文件：{os.path.basename(file_path)}")
                
                # 调用处理函数
                result = func_info["function"](file_path, **func_info["params"])
                
                # 记录结果
                if result["status"] == "success":
                    self.log(f"✓ {result['message']}")
                    success_count += 1
                    # 收集输出文件路径
                    if "output_file" in result:
                        output_files.append(result["output_file"])
                else:
                    self.log(f"❌ {result['message']}")
                    failed_count += 1
            except Exception as e:
                self.log(f"❌ {func_info['name']}处理失败：{str(e)}")
                failed_count += 1
        
        # 处理完成，显示结果
        self.log("="*60)
        if success_count > 0:
            self.log(f"✓ 处理完成！成功：{success_count}，失败：{failed_count}")
            # 只执行一次打开文件夹操作
            if output_files:
                # 使用第一个输出文件的目录
                output_dir = os.path.dirname(os.path.abspath(output_files[0]))
                try:
                    import subprocess
                    subprocess.Popen(f'explorer.exe "{output_dir}"')
                    self.log(f"✓ 已打开输出文件夹：{output_dir}")
                except Exception as e:
                    self.log(f"⚠️ 打开文件夹失败：{str(e)}")
        else:
            self.log("❌ 处理失败：没有找到可处理的文件！")
            messagebox.showerror("错误", "没有找到可处理的文件！")
        self.log("="*60)
    
    def take_screenshot(self):
        """开始截图"""
        try:
            self.log("开始截图...")
            # 获取封边条参数
            edge_param = self.edge_param_var.get()
            # 调用截图功能
            result = self.function_manager.take_screenshot(edge_param)
            
            if result["status"] == "success":
                self.log(f"✓ {result['message']}")
                # 显示截图预览
                self.show_screenshot_preview(result["screenshot_path"])
            elif result["status"] == "cancelled":
                self.log(f"⚠️ {result['message']}")
            else:
                self.log(f"❌ {result['message']}")
        except Exception as e:
            self.log(f"❌ 截图失败：{str(e)}")
    
    def show_screenshot_preview(self, image_path):
        """显示截图预览"""
        try:
            from PIL import Image, ImageTk
            
            # 保存原始图片路径，用于点击预览大图和后续处理
            self.current_screenshot_path = image_path
            
            # 打开图片
            image = Image.open(image_path)
            
            # 调整图片大小以适应预览区域
            preview_width = 480  # 预览区域宽度
            preview_height = 200  # 预览区域高度
            image.thumbnail((preview_width, preview_height), Image.Resampling.LANCZOS)
            
            # 创建 PhotoImage 对象
            photo = ImageTk.PhotoImage(image)
            
            # 更新预览图，并添加点击事件
            self.preview_label.config(image=photo, text="", cursor="hand2")
            self.preview_label.image = photo  # 保存引用，防止垃圾回收
            # 添加点击事件，用于显示大图
            self.preview_label.bind("<Button-1>", self.show_large_preview)
            self.log(f"✓ 截图已准备就绪，可直接点击'开始处理'生成表格")
            self.log(f"✓ 截图预览已更新，点击预览图查看大图")
        except Exception as e:
            self.log(f"⚠️ 预览图显示失败：{str(e)}")
    
    def show_large_preview(self, event=None):
        """显示大图预览，支持滚轮缩放和ESC退出"""
        try:
            from PIL import Image, ImageTk
            
            # 检查是否有当前截图路径
            if hasattr(self, 'current_screenshot_path') and self.current_screenshot_path:
                # 打开原始图片
                self.original_image = Image.open(self.current_screenshot_path)
                self.current_image = self.original_image.copy()
                self.zoom_level = 1.0  # 初始缩放级别
                
                # 创建新窗口
                self.large_preview_window = tk.Toplevel(self.root)
                self.large_preview_window.title("大图预览")
                self.large_preview_window.geometry("800x600")
                
                # 绑定ESC键，实现退出预览
                self.large_preview_window.bind("<Escape>", lambda e: self.large_preview_window.destroy())
                
                # 创建画布，用于显示图片
                self.canvas = tk.Canvas(self.large_preview_window, bg="white")
                self.canvas.pack(fill=tk.BOTH, expand=True)
                
                # 创建滚动条
                h_scrollbar = tk.Scrollbar(self.large_preview_window, orient=tk.HORIZONTAL, command=self.canvas.xview)
                h_scrollbar.pack(side=tk.BOTTOM, fill=tk.X)
                v_scrollbar = tk.Scrollbar(self.large_preview_window, orient=tk.VERTICAL, command=self.canvas.yview)
                v_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
                
                # 配置画布
                self.canvas.configure(xscrollcommand=h_scrollbar.set, yscrollcommand=v_scrollbar.set)
                self.canvas.configure(scrollregion=self.canvas.bbox("all"))
                
                # 绑定滚轮事件，实现缩放
                self.canvas.bind("<MouseWheel>", self.zoom_image)
                # 对于Linux系统，使用不同的事件
                self.canvas.bind("<Button-4>", self.zoom_image)
                self.canvas.bind("<Button-5>", self.zoom_image)
                
                # 初始显示图片
                self.update_preview_image()
                
                # 允许缩放窗口
                self.large_preview_window.resizable(True, True)
                self.log(f"✓ 大图预览已打开，支持滚轮缩放，按ESC退出")
        except Exception as e:
            self.log(f"⚠️ 大图预览失败：{str(e)}")
    
    def zoom_image(self, event):
        """滚轮缩放图片"""
        try:
            # 计算缩放级别
            if event.num == 4 or event.delta > 0:
                # 放大
                self.zoom_level *= 1.1
            elif event.num == 5 or event.delta < 0:
                # 缩小，最小缩放级别为0.1
                self.zoom_level = max(0.1, self.zoom_level / 1.1)
            
            # 更新预览图片
            self.update_preview_image()
        except Exception as e:
            self.log(f"⚠️ 图片缩放失败：{str(e)}")
    
    def update_preview_image(self):
        """更新预览图片"""
        try:
            from PIL import Image, ImageTk
            
            # 计算新的图片大小
            original_width, original_height = self.original_image.size
            new_width = int(original_width * self.zoom_level)
            new_height = int(original_height * self.zoom_level)
            
            # 调整图片大小
            resized_image = self.original_image.resize((new_width, new_height), Image.Resampling.LANCZOS)
            
            # 转换图片为 PhotoImage
            self.photo = ImageTk.PhotoImage(resized_image)
            
            # 清除画布
            self.canvas.delete("all")
            
            # 在画布上显示图片
            self.canvas.create_image(0, 0, anchor=tk.NW, image=self.photo)
            self.canvas.image = self.photo  # 保存引用，防止垃圾回收
            
            # 配置画布的滚动区域
            self.canvas.configure(scrollregion=self.canvas.bbox("all"))
            
            # 调整窗口大小，使窗口跟随图片缩放
            # 计算新窗口大小，最大不超过屏幕大小
            screen_width = self.large_preview_window.winfo_screenwidth()
            screen_height = self.large_preview_window.winfo_screenheight()
            window_width = min(new_width + 20, screen_width - 100)
            window_height = min(new_height + 40, screen_height - 100)
            
            # 设置窗口大小
            self.large_preview_window.geometry(f"{window_width}x{window_height}")
        except Exception as e:
            self.log(f"⚠️ 预览图片更新失败：{str(e)}")
    
    def change_ocr_key(self):
        """更改百度OCR API密钥"""
        try:
            # 创建对话框窗口
            dialog = tk.Toplevel(self.root)
            dialog.title("更改百度OCR API密钥")
            dialog.geometry("400x250")
            dialog.resizable(False, False)
            
            # 确保对话框始终在最前面
            dialog.attributes('-topmost', True)
            
            # 居中显示对话框
            dialog.update_idletasks()
            x = (dialog.winfo_screenwidth() - dialog.winfo_reqwidth()) // 2
            y = (dialog.winfo_screenheight() - dialog.winfo_reqheight()) // 2
            dialog.geometry(f"+{x}+{y}")
            
            # API Key 输入框
            api_key_label = tk.Label(dialog, text="API Key:", font=("Arial", 10))
            api_key_label.pack(pady=(20, 5), padx=20, anchor=tk.W)
            api_key_entry = tk.Entry(dialog, font=("Arial", 10), show="*")
            api_key_entry.pack(fill=tk.X, padx=20, pady=5)
            
            # Secret Key 输入框
            secret_key_label = tk.Label(dialog, text="Secret Key:", font=("Arial", 10))
            secret_key_label.pack(pady=(15, 5), padx=20, anchor=tk.W)
            secret_key_entry = tk.Entry(dialog, font=("Arial", 10), show="*")
            secret_key_entry.pack(fill=tk.X, padx=20, pady=5)
            
            # 按钮框架
            button_frame = tk.Frame(dialog)
            button_frame.pack(pady=20)
            
            # 确定按钮
            def confirm():
                new_api_key = api_key_entry.get().strip()
                new_secret_key = secret_key_entry.get().strip()
                
                if new_api_key and new_secret_key:
                    # 更新API密钥
                    self.ocr_api_key_var.set(new_api_key)
                    self.ocr_secret_key_var.set(new_secret_key)
                    self.log(f"✓ 百度OCR API密钥已更新")
                    dialog.destroy()
                else:
                    messagebox.showerror("错误", "API Key和Secret Key不能为空！")
            
            confirm_button = tk.Button(button_frame, text="确定", command=confirm, width=10, height=1, bg="green", fg="white", font=("Arial", 10))
            confirm_button.pack(side=tk.LEFT, padx=10)
            
            # 取消按钮
            cancel_button = tk.Button(button_frame, text="取消", command=dialog.destroy, width=10, height=1, bg="gray", fg="white", font=("Arial", 10))
            cancel_button.pack(side=tk.LEFT, padx=10)
            
            # 绑定Enter键确认
            dialog.bind('<Return>', lambda event: confirm())
            # 绑定ESC键取消
            dialog.bind('<Escape>', lambda event: dialog.destroy())
            
        except Exception as e:
            self.log(f"⚠️ 更改百度OCR密钥失败：{str(e)}")