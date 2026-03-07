ComfyUI Image Quality Metrics (MSE/PSNR/SSIM/Hash)
这是一个专为 ComfyUI 设计的自定义节点插件，旨在为图像生成工作流提供专业级的质量评估工具。它允许用户在一个节点内同时对比两张图像（通常是“原图/参考图”与“生成图”），并输出四个关键的质量指标。
🌟 核心功能
本插件提供以下四大指标的实时计算：
MSE (Mean Squared Error - 均方误差)
衡量图像像素值的平均平方差。数值越低，表示两张图越相似。
PSNR (Peak Signal-to-Noise Ratio - 峰值信噪比)
基于 MSE 的对数度量，单位为 dB。数值越高，表示图像质量越好，噪声越少。
SSIM (Structural Similarity Index - 结构相似性)
模仿人类视觉系统，评估图像的结构、亮度和对比度相似度。范围 0~1，数值越接近 1，表示结构越相似。
Perceptual Hash Distance (感知哈希汉明距离)
计算 pHash 并得出汉明距离。特别优化：采用手动位运算（XOR + Count Bits）而非库自带的减法操作，彻底解决了某些环境下 imagehash 对象相减返回错误或异常的问题。数值越低（0 为完全相同），表示感知内容越相似。
🛠️ 技术亮点
高稳定性 Hash 算法：针对 imagehash 库在特定版本或极端情况（如全黑/全白图、完全相同图）下直接相减可能失效的问题，本插件实现了底层二进制位运算逻辑。通过将哈希转为十六进制整数进行异或操作，确保汉明距离计算在任何环境下都准确无误。
多版本兼容：自动检测并适配新旧版本的 scikit-image 库（处理 channel_axis vs multichannel 参数差异）。
智能预处理：自动处理图像尺寸不匹配问题（强制 Resize 对齐），并自动剥离 Alpha 通道，仅计算 RGB 色彩信息，避免透明通道干扰评分。
一键报告：除了输出独立的数值外，还生成格式化的文本报告，可直接连接 Save Text 节点保存为 CSV/TXT 日志，便于批量跑图后的数据分析。
📦 依赖项 (Requirements)
安装本插件需要以下 Python 库（通常由 ComfyUI Manager 自动安装）：
scikit-image
imagehash
numpy
Pillow
opencv-python-headless (可选备用)
🔧 使用方法
输入：
image_original: 连接参考图/原图。
image_generated: 连接模型生成的图像。
hash_size: 设置感知哈希的尺寸（默认 8x8，值越大越敏感但计算稍慢）。
输出：
MSE, PSNR, SSIM, HASH_DISTANCE: 数值输出，可用于条件判断（如：若 SSIM < 0.7 则触发重绘）。
REPORT_TEXT: 包含所有数据的文本字符串。
典型工作流：
Load Image (Ref) + KSampler (Gen) -> Image Quality Metrics -> Save Text (Log)。
用于训练 LoH/Dreambooth 时的自动化筛选，或图生图（Img2Img）的重绘幅度测试。
⚠️ 注意事项
图像尺寸：如果两张输入图片尺寸不一致，节点会自动将生成图缩放至与原图一致后再计算。
颜色空间：计算基于 RGB 空间，Alpha 通道将被忽略。
性能：SSIM 和 Hash 计算涉及较复杂的数学运算，在处理 4K 高分辨率图片时可能会有轻微延迟，建议在下采样后或使用缩略图进行快速预筛。
