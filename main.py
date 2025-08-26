import google.generativeai as genai
import os
from PIL import Image
import json
import base64
from io import BytesIO
from datetime import datetime # 导入 datetime 模块

# --- 配置 ---
os.environ["http_proxy"] = "http://127.0.0.1:7897"
os.environ["https_proxy"] = "http://127.0.0.1:7897"

print("http_proxy:", os.getenv("http_proxy"))
print("https_proxy:", os.getenv("https_proxy"))
# 建议通过环境变量设置API密钥，以保证安全
# 在终端运行: export GOOGLE_API_KEY="YOUR_API_KEY"
API_KEY = os.getenv("GEMINI_API_KEY")
if not API_KEY:
    raise ValueError("请设置 GOOGLE_API_KEY 环境变量")

genai.configure(api_key=API_KEY)

# --- 模型定义 ---
# 用于生成文本提示的模型
text_generation_model = genai.GenerativeModel('gemini-2.5-flash')
# 用于图像编辑的模型
image_generation_model = genai.GenerativeModel('gemini-2.0-flash-preview-image-generation') # 或者使用专门的图像模型

# --- 文件夹设置 ---
TEXT_OUTPUT_DIR = "generated_texts"
IMAGE_OUTPUT_DIR = "generated_images"

def create_output_directories():
    """创建用于保存输出结果的文件夹"""
    os.makedirs(TEXT_OUTPUT_DIR, exist_ok=True)
    os.makedirs(IMAGE_OUTPUT_DIR, exist_ok=True)

def generate_editing_prompts(image_path: str) -> tuple[str, str]:
    """
    根据输入的服装图片，生成一对相反的编辑提示 (Te, Tg)。

    Args:
        image_path: 原始服装图片的路径。

    Returns:
        一个元组，包含 (Te, Tg)。
    """
    print(f"正在为图片 {image_path} 生成编辑提示...")
    try:
        garment_image = Image.open(image_path)
        prompt = """
        你是一个专业的服装设计师助理。
        请分析这张服装图片，并提出一对具体、可执行且互为相反的编辑建议。
        这对建议应该只涉及一个单一的、明确的属性，例如：
        - 颜色（如 "将颜色变为红色" vs "将颜色变回原来的颜色"）
        - 袖子长度（如 "将长袖改为短袖" vs "将短袖改回长袖"）
        - 裤子长度（如 "将长裤改为短裤" vs "将短裤改回长裤"）

        你的输出必须是严格的JSON格式，包含两个键 "Te" 和 "Tg"。
        "Te" 是编辑指令。
        "Tg" 是将编辑后的图片恢复为原状的指令。

        示例输出:
        {
            "Te": "将这件蓝色连衣裙的颜色变为鲜红色",
            "Tg": "将这件红色连衣裙的颜色变回原来的蓝色"
        }
        """
        response = text_generation_model.generate_content([prompt, garment_image])
        
        # 提取并解析JSON
        json_response = json.loads(response.text.strip('```json\n').strip('```'))
        
        te = json_response.get("Te")
        tg = json_response.get("Tg")

        if not te or not tg:
            raise ValueError("API返回的JSON格式不正确，缺少'Te'或'Tg'键。")

        print(f"成功生成提示: \nTe: {te}\nTg: {tg}")
        return te, tg
    except Exception as e:
        print(f"生成编辑提示时出错: {e}")
        raise

def edit_garment_image(image_path: str, edit_prompt: str) -> Image.Image:
    """
    使用指定的编辑提示来修改服装图片。

    Args:
        image_path: 原始服装图片的路径。
        edit_prompt: 编辑指令 (Te)。

    Returns:
        一个 PIL.Image 对象，表示编辑后的图片。
    """
    print(f"正在使用提示 '{edit_prompt}' 编辑图片...")
    try:
        garment_image = Image.open(image_path)

        # 使用传入的 edit_prompt 作为生成提示
        generation_prompt = edit_prompt

        # ⚠️ 不要设置 response_mime_type
        response = image_generation_model.generate_content(
            [generation_prompt, garment_image],
            generation_config={
                "temperature": 1,
                "response_modalities": ["TEXT", "IMAGE"],  # ⚡ 必须指定 TEXT+IMAGE
            }
        )

        # Gemini 会返回原始图片字节数据
        if response.candidates:
          for part in response.candidates[0].content.parts:
            if part.text is not None:
              print(f"模型返回文本: {part.text}")
            if part.inline_data is not None:
              #print(f"模型响应中包含 inline_data: {part.inline_data}")
              if part.inline_data.data:
                img_data = part.inline_data.data
                print(f"图片数据长度: {len(img_data)}")
                image = Image.open(BytesIO(img_data))
                return image
              else:
                print("模型响应中 inline_data.data 为空。")
            
        else:
          raise ValueError("图像生成API没有返回有效的图像数据。")

    except Exception as e:
        print(f"编辑图片时出错: {e}")
        raise

def save_results(te: str, tg: str, edited_image: Image.Image, original_filename: str):
    """
    将生成的文本和图片保存到对应的文件夹中。
    """
    # 构造文件名
    base_filename = os.path.splitext(original_filename)[0]
    
    # 1. 保存文本提示
    text_filename = os.path.join(TEXT_OUTPUT_DIR, f"{base_filename}_prompts.json")
    prompts = {"Te": te, "Tg": tg}
    with open(text_filename, 'w', encoding='utf-8') as f:
        json.dump(prompts, f, ensure_ascii=False, indent=4)
    print(f"编辑提示已保存到: {text_filename}")

    # 2. 保存编辑后的图片
    image_filename = os.path.join(IMAGE_OUTPUT_DIR, f"{base_filename}_edited.png")
    edited_image.save(image_filename, "PNG")
    print(f"编辑后的图片已保存到: {image_filename}")


def main():
    """主函数"""
    # 设置图片文件夹路径
    image_folder = "./datas"
    
    # 检查图片文件夹是否存在
    if not os.path.exists(image_folder):
        print(f"错误: 找不到图片文件夹 '{image_folder}'")
        return
    
    # 获取所有图片文件
    image_files = [f for f in os.listdir(image_folder) if f.lower().endswith(('.png', '.jpg', '.jpeg'))]
    
    if not image_files:
        print(f"错误: 在文件夹 '{image_folder}' 中没有找到图片文件")
        return
    
    print(f"找到 {len(image_files)} 个图片文件")

    try:
        # 1. 创建输出文件夹
        create_output_directories()
        
        # 处理每张图片
        for i, image_file in enumerate(image_files):
            print(f"\n正在处理第 {i+1}/{len(image_files)} 张图片: {image_file}")
            
            # 构造完整的图片路径
            image_path = os.path.join(image_folder, image_file)
            
            try:
                # 2. 生成编辑提示
                te, tg = generate_editing_prompts(image_path)
                
                # 3. 根据提示 Te 编辑图片
                edited_image = edit_garment_image(image_path, te)
                
                # 4. 保存所有结果
                save_results(te, tg, edited_image, image_file)
                
                print(f"图片 {image_file} 处理完成！")
            
            except Exception as e:
                print(f"处理图片 {image_file} 时发生错误: {e}")
                continue  # 继续处理下一张图片

        print("\n所有图片处理完成！")

    except Exception as e:
        print(f"\n处理过程中发生严重错误: {e}")


if __name__ == "__main__":
    main()