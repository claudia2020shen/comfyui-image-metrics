# 从同目录下的 image_metrics_node.py 文件中导入节点类和映射字典
from .image_metrics_node import ImageQualityMetricsNode, NODE_CLASS_MAPPINGS, NODE_DISPLAY_NAME_MAPPINGS

# ComfyUI 要求在全局作用域中直接存在这两个字典变量
# 这里的引用确保了当 ComfyUI 读取 __init__.py 时，能立刻找到它们
__all__ = ['NODE_CLASS_MAPPINGS', 'NODE_DISPLAY_NAME_MAPPINGS']

# 可选：打印加载成功信息，方便调试
print("Loaded: Image Quality Metrics (MSE/PSNR/SSIM/Hash) Node")
