import google.generativeai as genai
import os
from PIL import Image
import json
import shutil

# --- 配置 ---
os.environ["http_proxy"] = "http://127.0.0.1:7897"
os.environ["https_proxy"] = "http://127.0.0.1:7897"

# 设置API密钥
API_KEY = os.getenv("GEMINI_API_KEY")
if not API_KEY:
    raise ValueError("请设置 GOOGLE_API_KEY 环境变量")

genai.configure(api_key=API_KEY)

# --- 模型定义 ---
# 用于评估图像质量的模型
evaluation_model = genai.GenerativeModel('gemini-2.5-flash')

# --- 文件夹设置 ---
ORIGINAL_IMAGES_DIR = "datas"
GENERATED_IMAGES_DIR = "generated_images"
GENERATED_TEXTS_DIR = "generated_texts"
FILTERED_IMAGES_DIR = "filtered_images"

def create_filtered_directory():
    """创建用于保存过滤后结果的文件夹"""
    os.makedirs(FILTERED_IMAGES_DIR, exist_ok=True)

def load_prompts(filename: str) -> dict:
    """
    加载编辑提示文件
    
    Args:
        filename: 提示文件名
        
    Returns:
        包含Te和Tg的字典
    """
    filepath = os.path.join(GENERATED_TEXTS_DIR, filename)
    with open(filepath, 'r', encoding='utf-8') as f:
        return json.load(f)

def evaluate_image_quality(original_image_path: str, generated_image_path: str, te_prompt: str, tg_prompt: str) -> tuple[bool, str]:
    """
    使用Gemini API评估生成图像的质量
    
    Args:
        original_image_path: 原始图像路径
        generated_image_path: 生成图像路径
        te_prompt: Te编辑提示（将原始图像编辑为生成图像）
        tg_prompt: Tg编辑提示（将生成图像还原为原始图像）
        
    Returns:
        一个元组，包含(是否通过评估, 评估理由)
    """
    print(f"正在评估图像质量: {generated_image_path}")
    try:
        original_image = Image.open(original_image_path)
        generated_image = Image.open(generated_image_path)
        
        prompt = f"""
        你是一个专业的图像质量评估师。请分析以下两张服装图片：
        1. 原始图片
        2. 生成图片
        
        同时考虑以下两个编辑操作：
        - Te (编辑指令): "{te_prompt}"
        - Tg (还原指令): "{tg_prompt}"
        
        根据以下标准评估生成图片的质量：
        1. 生成图片是否正确反映了Te编辑指令的要求
        2. 生成图片是否保持了原始图片的整体结构和布局
        3. 生成图片是否有明显的瑕疵、失真或不自然的地方
        4. 生成图片的清晰度和细节表现如何
        
        请以严格的JSON格式返回评估结果，包含两个字段：
        - "pass": 布尔值，表示是否通过评估
        - "reason": 字符串，详细说明评估理由
        
        示例输出:
        {{
            "pass": true,
            "reason": "生成图片很好地满足了编辑要求，保持了原始图片的质量，没有明显瑕疵。"
        }}
        """
        
        response = evaluation_model.generate_content([prompt, original_image, generated_image])
        
        # 提取并解析JSON
        json_response = json.loads(response.text.strip('```json\n').strip('```'))
        
        passed = json_response.get("pass", False)
        reason = json_response.get("reason", "未提供评估理由")
        
        print(f"评估结果: {'通过' if passed else '不通过'} - {reason}")
        return passed, reason
        
    except Exception as e:
        print(f"评估图像质量时出错: {e}")
        return False, f"评估过程中发生错误: {str(e)}"

def filter_images():
    """
    过滤生成的图像，排除质量差或不符合Tg描述的图像
    """
    print("开始过滤生成的图像...")
    
    # 创建过滤后的文件夹
    create_filtered_directory()
    
    # 获取所有生成的图像文件
    generated_images = [f for f in os.listdir(GENERATED_IMAGES_DIR) if f.lower().endswith('.png')]
    
    if not generated_images:
        print("没有找到生成的图像文件")
        return
    
    print(f"找到 {len(generated_images)} 个生成的图像文件")
    
    passed_count = 0
    failed_count = 0
    
    for image_file in generated_images:
        try:
            # 提取基础文件名（不包含扩展名和_edited后缀）
            base_name = image_file.replace('_edited.png', '')
            
            # 构造相关文件路径
            original_image_path = os.path.join(ORIGINAL_IMAGES_DIR, f"{base_name}.jpg")
            generated_image_path = os.path.join(GENERATED_IMAGES_DIR, image_file)
            prompt_file = f"{base_name}_prompts.json"
            
            # 检查原始图像是否存在
            if not os.path.exists(original_image_path):
                print(f"警告: 找不到原始图像 {original_image_path}")
                failed_count += 1
                continue
            
            # 检查提示文件是否存在
            prompt_file_path = os.path.join(GENERATED_TEXTS_DIR, prompt_file)
            if not os.path.exists(prompt_file_path):
                print(f"警告: 找不到提示文件 {prompt_file_path}")
                failed_count += 1
                continue
            
            # 加载提示
            prompts = load_prompts(prompt_file)
            te = prompts.get("Te", "")
            tg = prompts.get("Tg", "")
            
            if not te:
                print(f"警告: 提示文件 {prompt_file} 中没有Te字段")
                failed_count += 1
                continue
                
            if not tg:
                print(f"警告: 提示文件 {prompt_file} 中没有Tg字段")
                failed_count += 1
                continue
            
            # 评估图像质量
            passed, reason = evaluate_image_quality(original_image_path, generated_image_path, te, tg)
            
            if passed:
                # 复制通过评估的图像到过滤后的文件夹
                filtered_image_path = os.path.join(FILTERED_IMAGES_DIR, image_file)
                shutil.copy2(generated_image_path, filtered_image_path)
                
                # 也复制对应的提示文件
                filtered_prompt_path = os.path.join(FILTERED_IMAGES_DIR, prompt_file)
                shutil.copy2(prompt_file_path, filtered_prompt_path)
                
                passed_count += 1
                print(f"图像 {image_file} 通过评估并已复制到 {FILTERED_IMAGES_DIR}")
            else:
                failed_count += 1
                print(f"图像 {image_file} 未通过评估: {reason}")
                
        except Exception as e:
            print(f"处理图像 {image_file} 时发生错误: {e}")
            failed_count += 1
            continue
    
    print(f"\n过滤完成:")
    print(f"  通过评估: {passed_count} 个图像")
    print(f"  未通过评估: {failed_count} 个图像")
    print(f"  结果保存在: {FILTERED_IMAGES_DIR}")

def main():
    """主函数"""
    try:
        filter_images()
    except Exception as e:
        print(f"程序执行过程中发生错误: {e}")

if __name__ == "__main__":
    main()