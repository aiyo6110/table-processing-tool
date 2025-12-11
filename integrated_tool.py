import tkinter as tk
# 尝试导入tkinterdnd2，用于拖放功能
tkinterdnd2_available = False
try:
    from tkinterdnd2 import TkinterDnD, DND_FILES
    tkinterdnd2_available = True
except ImportError:
    pass

from gui_manager import GUIManager
from function_manager import FunctionManager

def main():
    # 使用TkinterDnD创建根窗口（如果可用），否则使用普通tk窗口
    if tkinterdnd2_available:
        root = TkinterDnD.Tk()
    else:
        root = tk.Tk()
    
    # 初始化功能管理器
    function_manager = FunctionManager()
    
    # 初始化GUI管理器
    gui_manager = GUIManager(root, function_manager)
    
    # 运行主循环
    root.mainloop()

if __name__ == "__main__":
    main()