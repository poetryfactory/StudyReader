# 学习笔记

# mcp-review

## 原文事实
- Host：课件以 Cursor、Claude Desktop 为例。
- Client：嵌入 Host 的库，为每个 Server 维护有状态会话。
- Server：工具前的轻量封装；工具是可调用函数，可以连接数据源或 API。[Vibe-Coding-Course.pdf p.37]

工具发现与调用：Client 向 Server 请求 tools/list；Server 返回工具名称、摘要和 JSON Schema；Host 将描述注入模型上下文；用户提示触发模型产生结构化工具调用；Server 执行，返回结果后对话继续。[Vibe-Coding-Course.pdf p.37] 第38页用邮件摘要示意获取工具、选择工具及参数、调用函数并取得响应。[Vibe-Coding-Course.pdf p.38]

RAG：向模型注入上下文数据，无须重新训练即可更新信息；课件列出可解释性、引用和减少幻觉等收益。[Vibe-Coding-Course.pdf p.17]

## 我的解释
MCP 重点是“如何连接、发现和调用工具”，RAG 重点是“如何用上下文数据辅助生成”；二者关注点不同，并非互斥替代品。这是根据课件的概括，而非原文直接比较。[Vibe-Coding-Course.pdf p.17][Vibe-Coding-Course.pdf p.37]

## 改编复习题与参考答案（非课件原题）
1. 谁维护与 Server 的会话？谁把工具描述放入模型上下文？
答：分别是 Client 和 Host。[Vibe-Coding-Course.pdf p.37]
2. tools/list 是执行工具吗？它返回什么？RAG 的重点又是什么？
答：不是；它发现工具并返回名称、摘要、JSON Schema。RAG 重点是注入上下文数据辅助生成。[Vibe-Coding-Course.pdf p.37][Vibe-Coding-Course.pdf p.17]

学习建议：按“发现→描述入上下文→选择及参数→执行→继续对话”口述流程。页码均为从1开始的PDF物理页码。

资料：Vibe-Coding-Course.pdf
来源页码：17, 37, 38
