已核实课件；**笔记未保存**：`save_study_note` 返回“用户取消调用”，未生成 `mcp-review`。

**原文事实**
- **Host**：宿主应用，如 Cursor、Claude Desktop；**Client**：嵌入 Host 的库，为每个 Server 维护有状态会话；**Server**：工具前的轻量封装，工具是可调用函数，可连接数据源或 API。[Vibe-Coding-Course.pdf p.37]
- **发现与调用**：Client 发起 `tools/list`；Server 返回工具名称、摘要、JSON schema；Host 将描述注入模型上下文。用户提示触发模型生成结构化工具调用，Server 执行、返回结果，对话继续。[Vibe-Coding-Course.pdf p.37]
- **RAG**：补充上下文数据，无须重新训练即可更新信息；课件列出可解释性、引用和减少幻觉等收益。[Vibe-Coding-Course.pdf p.17]

**我的解释**
MCP 侧重“连接、调用工具”，RAG 侧重“补充资料辅助生成”，不是同义概念。[Vibe-Coding-Course.pdf p.37][Vibe-Coding-Course.pdf p.17]

**改编复习题（非原题）**
1. 谁发起工具发现？答：Client；Host 把返回的描述放入模型上下文。[Vibe-Coding-Course.pdf p.37]
2. 补充资料与执行 API 分别更贴近什么？答：RAG、MCP 工具调用。[Vibe-Coding-Course.pdf p.17][Vibe-Coding-Course.pdf p.37]

建议：默画三个角色及调用顺序。