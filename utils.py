import os
import sys
import shlex

def parse_file_paths(file_paths_str):
    """
    解析拖放的文件路径，支持多个文件和包含空格的文件名
    """
    if not file_paths_str:
        return []
    
    # 处理文件路径格式
    if file_paths_str.startswith('{') and file_paths_str.endswith('}'):
        file_paths_str = file_paths_str[1:-1]
    file_paths_str = file_paths_str.strip()
    
    if not file_paths_str:
        return []
    
    # 解析多个文件路径
    return shlex.split(file_paths_str)

def get_file_info(file_path):
    """
    获取文件信息，包括文件名、扩展名和小写文件名
    """
    filename = os.path.basename(file_path)
    file_ext = os.path.splitext(filename)[1].lower()
    filename_lower = filename.lower()
    return filename, file_ext, filename_lower

def get_exe_dir():
    """
    获取可执行文件所在目录
    """
    if getattr(sys, 'frozen', False):
        # 打包成exe后的路径
        return os.path.dirname(sys.executable)
    else:
        # 开发环境下的路径
        return os.path.dirname(os.path.abspath(__file__))