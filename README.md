# CityMind · 项目9智慧城市智能客服

适配课程项目《基于 Qwen2.5 的智慧城市智能客服应用实战（2026版）》。默认模型为 `Qwen/Qwen2.5-0.5B-Instruct`，使用原项目附带的 `智慧城市知识库.txt`。

## 1. 运行环境

- Windows 10 / 11；Python 3.10 及以上
- 已安装 PyTorch、Transformers（最好使用之前运行 Notebook 成功的同一个 Python 环境）
- 首次模型下载需要连接 Hugging Face；不会使用任何 PyPI / Hugging Face 镜像

## 2. 启动方式（Windows）

把整个文件夹解压到本地磁盘，然后**双击 `Start_CityMind.cmd`（推荐，纯英文文件名）或 `启动智慧城市客服.bat`**。第一次启动会检查依赖，如缺少则通过默认 PyPI 源安装。启动后浏览器会自动打开：

`http://127.0.0.1:8765`

如果 Notebook 使用的是特定的 conda 或 Jupyter 内核，请在该 Python 环境中安装所需依赖，然后在此项目文件夹的终端执行：

```powershell
python -m pip install fastapi uvicorn
python run.py
```

首次使用「AI 模式」时，后端按需加载 Qwen 模型。若已在相同环境下载过模型，会优先复用 Hugging Face 的本地缓存。若想立即加载，可以点击顶部模型状态按钮；首次下载时间取决于网络。无 AI 的「仅检索」模式可以随时运行。

**注意**：Notebook 已运行的模型不会自动共享内存给 Web 服务。这是一个独立 Python 进程，会重新从本地缓存加载同一模型。

## 3. 功能概览

| 页面 | 功能 |
|---|---|
| 智能对话 | Qwen2.5 真实流式生成、知识库来源追踪、聊天历史、本地存储、导出 Markdown、快速问题、停止生成、纯知识检索模式 |
| 城市知识库 | 分类浏览、搜索、分页、添加、编辑、删除、TXT 导入（合并去重）、TXT 导出 |
| 数据洞察 | 本地会话数、提问数、平均响应时间、知识类别分布、最近对话 |
| 模型实验室 | Prompt 编辑、Temperature / Top-p / Top-k / Token 上限、三种参数预设、真实推理、复制结果 |
| 系统设置 | 切换 Hugging Face 模型 ID 或本地模型文件夹、默认参数、系统提示词、加载模型、知识库恢复、清理本地历史 |

## 4. 文件说明

```text
CityMind_Project9/
├─ app.py                 FastAPI 接口和流式会话
├─ model_engine.py        Transformers/Qwen 模型引擎
├─ knowledge.py           课程知识库解析与检索
├─ run.py                 启动器
├─ requirements.txt       依赖项
├─ Start_CityMind.cmd       Windows 一键启动（推荐，ASCII + CRLF）
├─ 启动智慧城市客服.bat        Windows 同功能启动入口
├─ 启动智慧城市客服.sh         Linux/macOS 启动
├─ web/
│  ├─ index.html          完整页面
│  ├─ app.css             响应式设计
│  └─ app.js              前端交互
└─ data/
   └─ 智慧城市知识库.txt      原始知识库
```

新增/编辑/删除的知识条目写入 `data/knowledge.json`，恢复原始知识不会删除打包 TXT。应用设置写入 `data/settings.json`；聊天历史保存在当前浏览器的 `localStorage`，**清理浏览器网站数据会清除聊天记录**。建议定期从页面导出重要会话。

## 5. 关于性能与可信度

- CPU 推理可能较慢；若 PyTorch 的 CUDA 可用，程序会优先使用 CUDA。程序页面会显示实际检测结果。
- 对话生成需要真实模型成功加载。加载失败会反馈错误，**不会伪装返回 AI 答案**。
- 知识检索参考原 Notebook 的精确、模糊、同义词、分类匹配，并修复了原代码 `keyword.split('|')` 在解析后失效的问题；没有引入向量数据库。
- 检索得分是启发式规则分数，不是事实正确率或 AI 置信度。
- 原始南京知识库是课程练习材料，部分时间、价格、政策等信息可能已过期。涉及真实办事和出行请查询官方来源。
- 只监听 `127.0.0.1`，不要在公网暴露没有身份验证的开发服务。
- API 文档可在 `http://127.0.0.1:8765/api/docs` 查看。

## 6. 常见问题

**页面可以打开，AI 回答失败**：检查启动终端报错，尤其是 `torch` / `transformers` 或 Hugging Face 网络问题。可以先切换「仅检索」验证资料加载。

**明明运行过 Notebook，为什么还要下载模型**：Notebook 与此程序如果使用不同 Python 环境，可能具有不同缓存配置；请检查 `HF_HOME`、`HF_HUB_CACHE` 环境变量是否一致。

**如何不联网加载模型**：在系统设置里填写已下载的模型文件夹路径，如 `D:/AI/models/Qwen2.5-0.5B-Instruct`，确保目录中有完整模型配置、权重与分词器文件。

**为何回答可能不准**：这是基于课程内容的示范项目，关键词检索无法覆盖所有口语表达；可通过知识管理扩充资料，也可在模型实验室观察参数影响。

## 7. 启动问题诊断（Windows）

**双击 BAT 后窗口立即关闭或出现乱码**：旧版使用 UTF-8 中文批处理内容和 Unix LF 换行，部分 Windows CMD 版本会错误解析。现在的 `Start_CityMind.cmd` 和 `启动智慧城市客服.bat` 都使用纯 ASCII 内容、Windows CRLF 换行；退出前暂停。请先完整解压 ZIP，**不要直接从压缩包里面双击 BAT**。在解压目录中运行 `启动智慧城市客服.bat`。

**如果看见 Python 环境找不到，或者网页版能打开但 AI 无法加载**：在之前已经成功运行 Qwen2.5 的 Jupyter Notebook 新建一个 Cell：

```python
import sys
print(sys.executable)
```

把输出的完整 `python.exe` 路径，单独写到 CityMind 文件夹里的 `python_path.txt` 第一行（例如 `C:\\Users\\jack\\anaconda3\\envs\\myenv\\python.exe`；仅为示意，以你的实际输出为准）。再双击 BAT；它会优先使用这个环境，这样能复用原来的 `torch` / `transformers` 安装。文件仅保留一行路径，不要粘贴 Python 代码或引号。

**如果仍然无法启动**：在解压目录空白处按住 Shift 并右键，选择“在终端中打开”，执行：

```powershell
cmd /k "启动智慧城市客服.bat"
```

将窗口中 `[ERROR]` 或 `Traceback` 开头的完整报错复制出来，以便继续定位。启动成功后访问 `http://127.0.0.1:8765/api/health` 可验证后端。

**依赖策略**：启动器只会在缺少网页服务依赖时从官方 PyPI 安装 `fastapi`、`uvicorn`，不会擅自重新安装体积较大的 `torch`。如果当前 Python 环境缺少 AI 依赖，页面仍可以使用“仅检索知识库”功能。


## 8. 1.1 智能回答专项修复（2026-10-10）

旧版把 `用户：...\n客服：` 拼成普通文本，造成 0.5B 模型不断伪造下一轮对话。
此版本改为 `tokenizer.apply_chat_template(..., add_generation_prompt=True)`，
使用原生 system/user/assistant 角色并限制检索噪声；对客服默认参数使用确定性生成，
并设置 Qwen 的轮次结束标记和重复惩罚。另有流式输出末尾的角色边界保护。

**升级旧项目只需替换：** `app.py`、`model_engine.py`、`knowledge.py`。
*不要覆盖旧项目的* `data/knowledge.json`、`data/settings.json`、`python_path.txt`，
它们可能保存了你的修改、设置和 Notebook Python 路径。
浏览器旧对话仍存在于 localStorage 中，建议点击“开启新对话”来测试修复效果。

当前只完成静态检查与模拟测试，需你在已有的 Python 3.14 + PyTorch 2.14.1 + Transformers 5.19.0
环境中做一次 Qwen 真实推理验证。


## Windows v1.2 auto-detect launcher

Run `Start_CityMind.cmd` from the extracted project root. It automatically prefers the known Jupyter notebook virtual environment in the user Desktop/niit deep-learning folder, verifies both `torch` and `transformers`, and logs startup to `citymind-startup.log`. A `python_path.txt` is optional and UTF-8 BOM is supported. A new server is not started if port 8765 is in use. If you have edited `data/` use the 2-file launcher patch rather than replacing the entire project.


## v1.3 fix

This version fixes Windows PowerShell 5.1 losing nested quotes in Python `-c` checks. The launcher selects the existing `\Desktop\niit\深度学习\.venv\Scripts\python.exe` if it can import torch and transformers. To update an existing v1.2 project, overwrite `Start_CityMind.ps1` only; no model reinstall is required.


## v1.4: AI reply and streaming fix (2026-10-10)

This release fixes the inference path, not just the launcher:

- Do not set `GenerationConfig.max_length = None`; pass `max_new_tokens` to `generate()` directly.
- Use Qwen's native role-aware `apply_chat_template` and stop at `im_end` / EOS.
- Strip the initial model-generated `助手：` or `客服：` prefix rather than dropping the entire response.
- Block accidental following `用户：` turns.
- Propagate generation failures as visible SSE errors and save Python tracebacks to `citymind-ai-error.log`.
- If generation completes without user-visible text, return a diagnostic error rather than pretending success.
- Added a *real model inference* diagnostic: `Check_Qwen.cmd` (includes `Check_Qwen.ps1` and `Check_Qwen_AI.py`). Run it if AI does not answer. It targets the previously working `Desktop\niit\深度学习\.venv` Python environment without changing packages.

### Three chat modes

- **AI + knowledge enabled**: retrieve knowledge and give it to Qwen as factual reference. Requires successful AI inference.
- **AI + knowledge disabled**: Qwen response without retrieval. Requires successful AI inference.
- **Knowledge-only**: keyword/synonym retrieval and direct display; it does not invoke the model and cannot write AI-generated answers.

### Update without losing data

Stop the old server first (`Ctrl+C`). When replacing a project directory preserve:

- `data/settings.json` (if present)
- `data/knowledge.json` (if present, includes manual knowledge edits)
- `python_path.txt` (if present)

Browser chat history is in localStorage on the same host/port, not in the ZIP.

### Diagnostics and validation limits

Basic Python syntax, JavaScript syntax, FastAPI SSE mode tests, and mock-model streaming tests pass in the development container.
The real Qwen2.5-0.5B-Instruct inference cannot be run in that container (no model files or Transformers 5.19.0 available); run `Check_Qwen.cmd` in your own installed Python environment to verify it.
If AI generation fails, inspect `citymind-ai-error.log` and the diagnostic window for the real exception.


## v1.5: 修复 Transformers 5.19.0 的 BatchEncoding/Tensor 推理错误

在 v1.4 中，`tokenizer.apply_chat_template(tokenize=True, return_tensors="pt")`
可能返回 `BatchEncoding`，却被误传给 `torch.ones_like()`，造成：

```
TypeError: ones_like(): argument 'input' (position 1) must be Tensor, not BatchEncoding
```

v1.5 把模型输入统一改为以下流程：

1. `apply_chat_template(tokenize=False)` 得到 Qwen 格式的文字 Prompt。
2. `tokenizer(..., return_tensors='pt', add_special_tokens=False)` 得到 BatchEncoding。
3. **显式提取** `encoded['input_ids']` 和 `encoded['attention_mask']`，确认二者是 Tensor，再移动到推理设备。
4. 将 Tensor 传给 `model.generate()`，不再对 BatchEncoding 使用 `torch.ones_like()`。

其他修正：关闭知识增强时，不再错误地将“知识库没有检索到资料”发给模型；前端显示实际错误类型而不是笼统要求检查 Python 环境。v1.4 的聊天模板、防止模型续写其他用户轮次、流式异常记录、Windows 环境定位逻辑都予以保留。

**安全更新方式：** 停止旧版服务，升级源代码后继续使用原先的 `data/settings.json`、`data/knowledge.json` 和 `python_path.txt`（若存在）。原始知识库 `data/智慧城市知识库.txt` 不需要改。浏览器聊天记录仍保存在 localStorage，建议新建对话验证修复。

**运行离线回归测试：**

```powershell
& 'C:\Users\jack\Desktop\niit\深度学习\.venv\Scripts\python.exe' -m unittest discover -s tests -v
```

这些测试使用真实 PyTorch Tensor，但模拟模型/Tokenizer，不需要重新下载 Qwen 权重。若需**真实模型自检**，双击 `Check_Qwen.cmd`，将会实际执行模型推理。此版本尚未在你的 Windows 环境中验证真实 Qwen2.5-0.5B-Instruct 推理，不应把模拟测试当成实机通过。
