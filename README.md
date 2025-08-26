# AI 服装图片编辑器

这是一个使用 Google Gemini API 的 Python 脚本，它可以根据一张服装图片，自动生成一对相反的编辑指令，并使用其中一个指令来编辑图片。

## 功能

1.  **智能提示生成**: 分析输入的服装图片，创建一对互为反义的编辑指令（例如，“变长袖” vs “变短袖”）。
2.  **图像编辑**: 使用生成的指令之一，调用 API 来修改原始图片。
3.  **结果保存**: 将生成的文本指令（JSON格式）和编辑后的图片分别保存到指定的文件夹中 (`generated_texts` 和 `generated_images`)。

## 环境要求

-   Python 3.8+
-   Google Gemini API 密钥

## 设置步骤

1.  **克隆或下载项目**

    将 `main.py`, `requirements.txt` 和 `README.md` 文件下载到你的本地文件夹中。

2.  **安装依赖**

    在你的终端或命令行中，进入项目所在的文件夹，然后运行以下命令来安装所有必需的 Python 库：

    ```bash
    pip install -r requirements.txt
    ```

3.  **设置 API 密钥**

    为了安全起见，强烈建议你将 Google Gemini API 密钥设置为环境变量。

    -   **在 macOS / Linux 上:**
        ```bash
        export GOOGLE_API_KEY="YOUR_API_KEY"
        ```

    -   **在 Windows (CMD) 上:**
        ```bash
        set GOOGLE_API_KEY="YOUR_API_KEY"
        ```

    -   **在 Windows (PowerShell) 上:**
        ```bash
        $env:GOOGLE_API_KEY="YOUR_API_KEY"
        ```

    请将 `"YOUR_API_KEY"` 替换为你自己的有效密钥。

## 如何使用

1.  **准备图片**

    将你想要编辑的服装图片（例如 `my_shirt.jpg`）放入项目文件夹中，或者记下它的完整路径。

2.  **设置图片路径**

    打开 `main.py` 文件，找到 `main` 函数。在函数内部，你会看到以下代码块：

    ```python
    # --- 在这里设置你的图片路径 ---
    # 请将 "image.png" 替换为你的实际图片文件路径。
    image_path = "image.png"
    # --------------------------
    ```
    
    将 `image_path` 变量的值（默认为 `"image.png"`）修改为你想要处理的服装图片的实际路径。

3.  **运行脚本**

    打开终端，确保你位于项目文件夹内，然后执行以下命令：

    ```bash
    python main.py
    ```

4.  **查看结果**

    脚本运行成功后，你会在项目文件夹下看到两个新的子文件夹：
    -   `generated_texts`: 里面会有一个 `.json` 文件，包含了生成的编辑指令 `Te` 和 `Tg`。
    -   `generated_images`: 里面会有一个 `_edited.png` 文件，这是根据指令 `Te` 编辑后的图片。

## 注意事项

-   确保你的 API 密钥有足够的权限和配额来调用 Gemini Pro 和相关的图像生成模型。
-   图像编辑的结果依赖于模型的理解能力，对于复杂的背景或服装样式，效果可能会有所不同。
-   脚本在处理过程中会连接到 Google 的服务器，请确保你的网络连接是通畅的。

## 图像质量评估

项目还包含一个图像质量评估脚本 `evaluate_quality.py`，用于自动评估生成图像的质量并过滤掉不符合要求的图像。

### 使用方法

1.  确保已运行 `main.py` 生成了图像和文本
2.  设置 Google API 密钥环境变量
3.  运行评估脚本：

    ```bash
    python evaluate_quality.py
    ```

4.  查看结果：
    -   通过评估的图像和对应的文本将被复制到 `filtered_images` 文件夹中
    -   控制台将显示评估统计信息

### 常见问题

-   **"400 User location is not supported for the API use"**：这表示您的IP地址所在的地区不被Gemini API支持。您可以尝试使用VPN连接到支持的地区，或者使用其他支持您所在地区的AI服务。