已核实课件，并保存笔记至 `notes/mcp-review.md`。以下页码均为 PDF 物理页码。

**课件事实**
- **Host**：宿主应用，课件举例 Cursor、Claude Desktop。
- **Client**：嵌入 Host 的库，为每个 Server 维护有状态会话。
- **Server**：工具前的轻量封装；工具是可调用函数，可连接数据源或 API。[Vibe-Coding-Course.pdf p.37]

**工具发现与调用**
Client 请求 `tools/list` → Server 返回工具名称、摘要、JSON Schema → Host 将描述注入模型上下文 → 用户提示触发模型生成结构化工具调用 → Server 执行，结果返回后对话继续。[Vibe-Coding-Course.pdf p.37] 邮件摘要示意图还展示了选择工具及参数、调用函数和取得响应。[Vibe-Coding-Course.pdf p.38]

**RAG 对比**
原文：RAG 注入上下文数据，无须重新训练即可更新信息，并帮助提供引用、减少幻觉。[Vibe-Coding-Course.pdf p.17]
我的解释：MCP 侧重“工具如何接入与调用”，RAG 侧重“用上下文辅助生成”，二者并非互斥替代品。[Vibe-Coding-Course.pdf p.17][Vibe-Coding-Course.pdf p.37]

**改编复习题（非原题）**
1. 谁维护会话，谁注入工具描述？答：分别是 Client、Host。[Vibe-Coding-Course.pdf p.37]
2. `tools/list` 会执行工具吗？答：不会；它返回名称、摘要和参数结构描述，执行发生在后续调用阶段。[Vibe-Coding-Course.pdf p.37]

建议：脱稿复述“发现→注入→选择→执行→继续对话”。