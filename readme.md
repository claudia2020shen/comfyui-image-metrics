# ComfyUI Image Quality Metrics (MSE/PSNR/SSIM/Hash)

一个专为 **ComfyUI** 设计的高级图像质量评估节点。它能够在单次执行中计算 **MSE**, **PSNR**, **SSIM** 和 **感知哈希汉明距离 (Perceptual Hash Distance)**，为图像生成工作流提供量化的质量反馈。

## 🌟 核心亮点

*   **全能指标集成**: 一个节点输出四大核心指标，无需串联多个节点。
*   **🛡️ 修复版 Hash 算法**: 针对 `imagehash` 库在某些版本或环境下直接相减 (`hash1 - hash2`) 导致返回对象、0 或异常的问题，本插件采用了**底层位运算重构**。通过将哈希转换为整数并进行异或 (XOR) 和位计数，确保汉明距离计算在任何情况下都**绝对稳定且准确**。
*   **智能兼容**: 自动适配新旧版本的 `scikit-image` (处理 `channel_axis` 与 `multichannel` 参数差异)。
*   **自动化友好**: 输出格式化的文本报告，可直接连接 `Save Text` 节点记录日志，便于批量跑图后的数据分析与筛选。
*   **预处理增强**: 自动处理尺寸不匹配（Resize 对齐）和 Alpha 通道剥离，专注于 RGB 内容对比。

---

## 📊 指标说明

| 指标 | 全称 | 含义 | 理想值 |
| :--- | :--- | :--- | :--- |
| **MSE** | Mean Squared Error | 均方误差，像素级差异的平均平方值 | **越低越好** (0 为完全相同) |
| **PSNR** | Peak Signal-to-Noise Ratio | 峰值信噪比，基于 MSE 的对数度量 (dB) | **越高越好** (通常 >30dB 为佳) |
| **SSIM** | Structural Similarity | 结构相似性，模拟人眼对结构/亮度/对比度的感知 | **越接近 1 越好** |
| **Hash Dist** | Perceptual Hash Distance | 感知哈希汉明距离，衡量视觉感知的差异位数 | **越低越好** (0 为视觉极似) |

---

## 🚀 安装方法

### 方法 A: 使用 ComfyUI Manager (推荐)

1.  打开 ComfyUI Manager。
2.  点击 **"Install Missing Custom Nodes"** 或在搜索栏搜索 `Image Quality Metrics`。
3.  找到本插件并点击 **Install**。
4.  Manager 会自动安装所需的 Python 依赖 (`scikit-image`, `imagehash` 等)。
5.  **重启 ComfyUI**。

### 方法 B: 手动安装

1.  进入 ComfyUI 的自定义节点目录：
    ```bash
    cd ComfyUI/custom_nodes/
    ```
2.  克隆本仓库（或下载解压）：
    ```bash
    git clone https://github.com/claudia2020shen/comfyui-image-metrics.git
    # 或者如果是本地文件夹，确保结构正确
    ```
3.  安装依赖项：
    *   **标准环境**:
        ```bash
        pip install -r ComfyUI/custom_nodes/comfyui-image-metrics/requirements.txt
        ```
    *   **Windows 便携版 (Embedded Python)**:
        ```cmd
        .\python_embeded\python.exe -m pip install -r .\custom_nodes\comfyui-image-metrics\requirements.txt
        ```
4.  **重启 ComfyUI**。

---

## 🔧 依赖项 (Requirements)

本插件依赖以下库（已在 `requirements.txt` 中列出）：

*   `scikit-image>=0.19.0` (用于 MSE, PSNR, SSIM)
*   `imagehash>=4.3.1` (用于 Perceptual Hash)
*   `numpy`
*   `Pillow`
*   `opencv-python-headless` (可选备用)

---

## 💡 使用方法

### 节点位置
在 ComfyUI 菜单中搜索：`Image Quality Metrics` 或 `Analysis` 类别下查找。

### 输入参数
*   **`image_original`**: 参考图像（Ground Truth / Original）。
*   **`image_generated`**: 生成图像（Output / Result）。
*   **`hash_size`**: (整数) 感知哈希的尺寸，默认为 `8`。
    *   范围: 4 ~ 64。
    *   值越小计算越快，对细节变化越不敏感；值越大越敏感。

### 输出
*   **`MSE`** (Float): 均方误差值。
*   **`PSNR`** (Float): 峰值信噪比 (dB)。
*   **`SSIM`** (Float): 结构相似性指数 (0~1)。
*   **`HASH_DISTANCE`** (Int): 汉明距离 (比特位差异数)。
*   **`REPORT_TEXT`** (String): 包含所有指标的格式化文本报告。

### 典型工作流示例
1.  加载一张原图 (`Load Image`)。
2.  通过 KSampler 生成一张新图。
3.  将两张图连接到 **`Image Quality Metrics`** 节点。
4.  将 `REPORT_TEXT` 输出连接到 **`Save Text`** 节点，设置文件路径为 `logs/metrics.txt` (开启 "append" 模式)。
5.  *(可选)* 将 `SSIM` 输出连接到 **`If Condition`** 节点，如果 SSIM < 0.7，则触发重新生成或发送通知。

---

## 🛠️ 技术细节：为什么我们要修复 Hash 计算？

在使用 `imagehash` 库时，常见的做法是直接相减来获取汉明距离：
```python
# ❌ 不推荐的做法 (可能在某些版本/环境下出错)
distance = hash1 - hash2 
