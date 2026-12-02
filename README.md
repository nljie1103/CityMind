<div align="center">

# CityMind

**基于 Qwen2.5 的智慧城市智能客服**

历史版本源码与发布包归档 · v1.5.0

</div>

---

## ✨ 功能

| 模块 | 说明 |
|:---|:---|
| 💬 智能对话 | Qwen2.5 流式回答、知识来源及聊天历史 |
| 📚 城市知识库 | 分类检索、TXT 导入导出及编辑 |
| 📊 数据洞察 | 会话统计与知识分类图表 |
| 🧠 模型实验室 | 推理参数、预设及系统提示词 |

## 💻 环境与准备

Python 3.10+，FastAPI、Uvicorn、PyTorch、Transformers；历史默认模型 Qwen/Qwen2.5-0.5B-Instruct。首次下载模型需要联网，模型权重不随源码分发。

原课程附带的知识库单独保留，未上传仓库。请将合法取得的原始文件放在 data/智慧城市知识库.txt（必要时自行创建 data 目录）；它是历史实验资料，并非最新城市服务信息。

## 🚀 本地启动

在 Windows 已配置 Qwen 的 Python 环境中运行：

~~~powershell
python -m pip install -r requirements.txt
python run.py
~~~

浏览器访问 http://127.0.0.1:8765/。历史 Windows 启动器保留在各版本中。此项目仅用于本地实验，未经安全审查不要公开暴露服务。

## 📦 历史发布

[Releases](https://github.com/nljie1103/CityMind/releases) 保留各次确认恢复的源码快照。无独立数字版本号的早期包使用归档版本映射。含课程知识库的原包保存在本地原件目录，发布附件为剔除外部数据后的源码包，并明确标注。模型推理没有在本次重新运行测试。

历史项目未发现独立开源许可，不自行授予许可证。

## 📋 历史归档范围

尚未找回的交付文件：
- CityMind_项目9_智慧城市智能客服_完整项目.zip
- CityMind_项目9_智慧城市智能客服_启动修复版.zip
- CityMind_项目9_Windows启动兼容修复版.zip
- CityMind_智慧城市智能客服_回答修复完整包_v1.1.zip
- CityMind_v1.2_Windows完整修复版.zip
- CityMind_v1.3_Windows完整修复版.zip
- CityMind_v1.4_回答与Windows启动完整修复版.zip
