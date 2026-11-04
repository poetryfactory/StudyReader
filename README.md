# StudyReader 课程 PDF 阅读助手

面向课前预习和考前复习的单用途 AI Agent。把课程 PDF 放入书架，检索知识点、核对原文、用中文提问，并生成带物理页码的解释、改编复习题及 Markdown 笔记。

## 运行

本实验环境已经有 Python、pypdf 和已登录的 Codex CLI。使用 PowerShell 7：

```powershell
cd StudyReader
pwsh -NoProfile -File .\start.ps1
```

浏览器访问 <http://127.0.0.1:8765>。端口已占用时直接打开现有页面，或运行 `python app.py --port 8766`。检索、按页阅读和查看已保存记录不调用模型；点击“开始学习”会使用本机现有 Codex 登录及模型配置，需要网络和对应账号额度。已有一次成功记录，可直接查看演示。

新环境需 Python 3.11+、pypdf 及 Codex CLI。建议自行创建虚拟环境并执行 `python -m pip install -r requirements.txt`，然后按官方指引登录 Codex。程序不会复制凭据，不会写入用户全局配置，不会替用户安装依赖。使用 `STUDYREADER_CODEX` 可指定原生 CLI 路径。

无界面运行 Agent：

```powershell
python run_agent.py --run-id my-first-run
python run_agent.py "请查找课件中 Tool Use 的解释，引用页码并保存笔记。" --run-id tool-use-review
python -m unittest discover -s tests -v
```

每次 `run-id` 需唯一。界面问答自动生成唯一 ID。停止服务可在启动窗口按 Ctrl+C。

## 架构与核心文件

用户问题由 `run_agent.py` 附上 `prompts/system.txt` 后交给 Codex。Codex 是可替换的 LLM Host，并负责模型与工具间的循环；本项目提供专用提示词、启动编排、MCP Server、工具实现、界面与证据存储。它不是自行训练的模型，也没有自建推理引擎。

```text
浏览器 → app.py → run_agent.py → Codex LLM Host
                                  ⇅ MCP JSON-RPC / stdio
                                mcp_server.py
                                  ⇅
                reader_tools.py → library/*.pdf / notes/*.md
```

MCP Server 支持 `initialize`、初始化通知、`ping`、`tools/list`、`tools/call`。仅实现本实验所需的 stdio 工具子集，不宣称完整实现所有 MCP 特性。JSON-RPC 按 UTF-8 换行分隔；stdout 只输出协议消息。[MCP stdio 规范](https://modelcontextprotocol.io/specification/2025-11-25/basic/transports)

| 工具 | 独立用途 | 外部上下文 |
|---|---|---|
| list_documents | 列出 PDF、总页数及文字层覆盖 | 本地 PDF 书架 |
| search_pdf | 关键词检索并返回片段、页码 | PDF 提取文本 |
| read_pages | 按物理页核验原文，一次最多 5 页 | 原始 PDF 页面 |
| save_study_note | 保存可追溯的复习笔记，不覆盖已有文件 | notes 目录 |

工具发现和调用遵循[官方 Tools 定义](https://modelcontextprotocol.io/specification/2025-11-25/server/tools)。Codex 启动与 JSONL 记录参考[非交互模式文档](https://learn.chatgpt.com/docs/non-interactive-mode)；MCP 启动与工具权限参考[MCP 配置文档](https://learn.chatgpt.com/docs/extend/mcp?surface=cli)。

## 提示词与 AI 生成记录

- `prompts/system.txt`：完整运行提示，约束先检索再核验、页码引用、资料与指令分离、根据错误重试。
- `prompts/demo.txt`：完整演示问题。未把命中页码和最终答案硬编码给模型。
- `prompts/development.md`：Vibe Coding 的开发需求、迭代记录及实际问题。
- `mcp_server.py`：MCP 协议和工具路由。
- `reader_tools.py`：参数边界、检索和笔记逻辑。
- `app.py`、`web/index.html`：本地阅读器与调用记录界面。

## 实测证据

`library/Vibe-Coding-Course.pdf` 为本目录提供的 139 页课程 PPT 经 PowerPoint 原生导出，页码与幻灯片序号一致。125 页含可提取文字层；14 页仅有图片或缺少文字。本文件仅作本课程实验演示，不应用来公开再分发课程材料。

- `evidence/demo-01/`：首轮真实运行，保留错误参数 `limit=10`、重试 `limit=8`，以及被宿主取消的笔记调用。该轮仅完成阅读，未完成笔记保存。
- `evidence/demo-02/`：修复后的真实运行，7 次 MCP 工具调用涉及 4 种工具，未出现工具执行错误，并实际保存 `notes/mcp-review.md`。
- 每轮含完整问题、原始模型事件、MCP 请求与响应、最终回答、状态及 CLI 日志。原始日志可能包含机器路径，提交前应检查。没有存储登录文件或访问令牌。
- `evidence/01-*.png` 至 `04-*.png`：浏览器实际界面截图，显示同一份 demo-02 运行结果。
- `evidence/tests.txt`：9 项针对性测试通过。

## 限制

仅支持有文字层的 PDF，暂不做 OCR、公式版面恢复、图表理解、向量检索或跨文档语义检索。关键词检索不是 embedding 检索；英文按词边界匹配，未命中时模型可换关键词。笔记来源页码会检查范围，但事实正确性仍需使用者核对。

本地界面只监听 127.0.0.1；上传限制 40 MB、同名拒绝覆盖；模型工具不能接收任意读写路径。笔记保存仅对这个工具做本次进程的明确许可，shell 保持 read-only，用户提示也限制只使用课程工具。提示词防注入属于缓解措施，不构成完整安全保证。

项目仓库：[poetryfactory/StudyReader](https://github.com/poetryfactory/StudyReader)。仓库包含实验代码、核心提示词和运行记录。课程 PDF 仅用于本课程实验，仓库默认私有；如需公开代码，应先移除课程原件和私人资料。

[Word 实验报告](reports/实验报告.docx) 已填写远程仓库地址，姓名和学号留空。
