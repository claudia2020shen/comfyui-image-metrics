import numpy as np
import torch
import cv2 # 可选，用于更底层的处理，这里主要用 skimage
from skimage.metrics import mean_squared_error, peak_signal_noise_ratio, structural_similarity
import imagehash
from PIL import Image

class ImageQualityMetricsNode:
    """
    计算两张图像之间的 MSE, PSNR, SSIM 和 Perceptual Hash (Hamming Distance).
    特别修复了 imagehash 库直接相减可能导致的错误，采用手动位运算计算汉明距离。
    """
    
    @classmethod
    def INPUT_TYPES(s):
        return {
            "required": {
                "image_original": ("IMAGE",),
                "image_generated": ("IMAGE",),
                "hash_size": ("INT", {"default": 8, "min": 4, "max": 64, "step": 1, "display": "number"}),
            }
        }

    RETURN_TYPES = ("FLOAT", "FLOAT", "FLOAT", "INT", "STRING")
    RETURN_NAMES = ("MSE", "PSNR", "SSIM", "HASH_DISTANCE", "REPORT_TEXT")
    FUNCTION = "calculate_all_metrics"
    CATEGORY = "Analysis/Image Metrics"

    def calculate_all_metrics(self, image_original, image_generated, hash_size=8):
        # 1. 数据预处理
        # ComfyUI 输入格式: [B, H, W, C], 范围 0.0-1.0, float32
        # 我们取批次中的第一张图进行比较
        img_org = image_original[0].cpu().numpy()
        img_gen = image_generated[0].cpu().numpy()

        # 确保形状一致 (H, W, C)
        if img_org.shape != img_gen.shape:
            # 尝试简单的中心裁剪或缩放以匹配，这里为了严谨直接报错或强制 resize
            # 为了演示稳定性，我们强制 resize 生成图到原图大小 (使用 PIL 双线性插值)
            h, w, c = img_org.shape
            img_gen_pil = Image.fromarray((img_gen * 255).astype(np.uint8))
            img_gen_pil = img_gen_pil.resize((w, h), Image.BILINEAR)
            img_gen = np.array(img_gen_pil).astype(np.float32) / 255.0

        # 转换为 0-255 uint8 格式供 skimage 和 imagehash 使用
        # 注意：skimage 的某些版本对 float [0,1] 支持良好，但转为 uint8 最稳妥
        img_org_255 = (img_org * 255).clip(0, 255).astype(np.uint8)
        img_gen_255 = (img_gen * 255).clip(0, 255).astype(np.uint8)

        # 如果图像是单通道 (灰度)，skimage 需要特殊处理，但 ComfyUI 通常是 RGB/RGBA
        # 如果包含 Alpha 通道，去掉它，只比较 RGB
        if img_org_255.shape[2] == 4:
            img_org_255 = img_org_255[:, :, :3]
            img_gen_255 = img_gen_255[:, :, :3]
        
        # 2. 计算 MSE
        try:
            mse_val = mean_squared_error(img_org_255, img_gen_255)
        except Exception as e:
            mse_val = float('inf')
            print(f"[ImageMetrics] MSE calculation error: {e}")

        # 3. 计算 PSNR
        # data_range=255 因为我们是 uint8
        try:
            if mse_val == 0:
                psnr_val = float('inf') # 完全相同
            else:
                psnr_val = peak_signal_noise_ratio(img_org_255, img_gen_255, data_range=255)
        except Exception as e:
            psnr_val = 0.0
            print(f"[ImageMetrics] PSNR calculation error: {e}")

        # 4. 计算 SSIM
        # multichannel=True 用于彩色图像
        try:
            ssim_val, _ = structural_similarity(
                img_org_255, 
                img_gen_255, 
                data_range=255, 
                channel_axis=2, # 新版 skimage 使用 channel_axis，旧版使用 multichannel=True
                full=True
            )
            # 兼容旧版 skimage 如果没有 channel_axis 参数
        except TypeError:
            #  fallback for older skimage versions
            try:
                ssim_val, _ = structural_similarity(
                    img_org_255, 
                    img_gen_255, 
                    data_range=255, 
                    multichannel=True,
                    full=True
                )
            except Exception as e:
                ssim_val = 0.0
                print(f"[ImageMetrics] SSIM calculation error: {e}")
        except Exception as e:
            ssim_val = 0.0
            print(f"[ImageMetrics] SSIM calculation error: {e}")

        # 5. 计算 Perceptual Hash (pHash) 及 汉明距离 (修复版)
        hash_distance = 0
        try:
            # 将 numpy 转回 PIL Image 供 imagehash 使用
            pil_org = Image.fromarray(img_org_255)
            pil_gen = Image.fromarray(img_gen_255)

            # 计算感知哈希 (pHash)
            # 其他选项: imagehash.average_hash, imagehash.dhash, imagehash.whash
            hash_org = imagehash.phash(pil_org, hash_size=hash_size)
            hash_gen = imagehash.phash(pil_gen, hash_size=hash_size)

            # 【关键修复】：不直接使用 hash_org - hash_gen
            # 原因：某些版本或特定情况下，重载的 __sub__ 可能行为异常。
            # 安全做法：转为二进制字符串 -> 转为整数 -> 异或 -> 统计 1 的个数
            
            # 方法 A: 使用 imagehash 内置的 .hash 属性 (是一个 numpy array 或类似结构)
            # 方法 B (最通用): 转为字符串表示 '101010...'
            
            str_org = str(hash_org) # 例如 "1a2b..." (十六进制) 或二进制串，取决于版本实现
            str_gen = str(hash_gen)
            
            # imagehash 的 str() 通常返回十六进制字符串。
            # 我们需要将其转换为整数来进行位运算。
            int_org = int(str_org, 16)
            int_gen = int(str_gen, 16)
            
            # 计算异或 (XOR)
            xor_val = int_org ^ int_gen
            
            # 计算汉明距离 (二进制中 1 的个数)
            # bin(xor_val).count('1') 是 Python 标准做法，非常稳健
            hash_distance = bin(xor_val).count('1')
            
        except Exception as e:
            print(f"[ImageMetrics] Hash calculation error: {e}")
            print("Falling back to direct subtraction (might be risky):")
            try:
                # 最后的兜底，虽然不推荐，但如果上面解析失败
                hash_org = imagehash.phash(Image.fromarray(img_org_255), hash_size=hash_size)
                hash_gen = imagehash.phash(Image.fromarray(img_gen_255), hash_size=hash_size)
                hash_distance = int(hash_org - hash_gen) # 强制转 int
            except:
                hash_distance = -1 # 表示计算失败

        # 6. 生成报告文本
        report = (
            f"=== Image Quality Report ===\n"
            f"MSE           : {mse_val:.6f}\n"
            f"PSNR          : {psnr_val:.4f} dB\n"
            f"SSIM          : {ssim_val:.6f}\n"
            f"Hash Distance : {hash_distance} (bits)\n"
            f"-----------------------------\n"
            f"Note: Lower MSE/Hash is better. Higher PSNR/SSIM is better.\n"
            f"Hash Size used: {hash_size}x{hash_size}"
        )

        return (float(mse_val), float(psnr_val), float(ssim_val), int(hash_distance), report)

# 节点注册映射
NODE_CLASS_MAPPINGS = {
    "ImageQualityMetricsNode": ImageQualityMetricsNode
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "ImageQualityMetricsNode": "Image Quality Metrics (MSE/PSNR/SSIM/Hash)"
}
