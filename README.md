# RAG_deepseek
基于模型deepseek-v4-flash的RAG

# 项目基本构成：
- 设计并实现企业内部知识库问答系统，支持 PDF、Word、 Markdown、TXT 等多格式文档上传、解析、切片 、向量化存储与语义检索。
- 基于 SentenceTransformer 生成文本向量， 使用 Chroma 构建本地持久化向量库， 实现按文档和全局知识库两种维度的 Top-K 语义召回。
- 设计 RAG 问答链路，完成 query embedding、相似度检索、  Rerank 重排序、上下文拼接、  Prompt 约束和 DeepSeek API 回答生成。
- 通过 documen_id、filename、 page、chunk_index 等 metadata 实现回答来源引用，提高问答结果的可追溯性。
- 实现多轮对话上下文管理 ，将历史对话中的追问改写为独立检索问题， 提升连续问答场景下的检索准确性。
- 实现多轮对话上下文管理，将用户追问改写为独立检索问题，提升连续问答场景下的检索准确性。
- 引入 CrossEncoder Rerank、相关性阈值过滤和无答案拒答机制， 降低无关文档召回导致的大模型幻觉
- 基于 FastAPI StreamingResponse 和前端 Fetch Reader 实现回答流式输出， 优化用户问答交互体验。
- 引入 RAGAS 评估思路， 从 faithfulness、answer relevancy、context precision、context recall 等维度分析问答效果。

## 后端方面：
直接执行main.py即可

## 前端方面：
- 打开vue_show文件夹
- 执行npm run dev

# 流程方面：

## 提交文本，提供数据支撑：
```mermaid
flowchart TD
    A[前端选择员工管理制度.txt]
    B[POST /api/kb/upload]
    C[后端保存到 uploads/]
    D[MySQL 插入 document 记录]
    E[parse_txt 解析文本]
    F[split_pages_to_chunks 文本切片]
    G[Embedding 模型生成向量]
    H[Chroma 保存向量]
    I[MySQL 保存 chunk 记录]
    J[返回 document_id = 1]

    A --> B --> C --> D --> E --> F --> G --> H --> I --> J
```

## 根据问题RAG:
```mermaid
flowchart TD
    A[前端发送问题<br/>POST /api/kb/chat/stream]
    B[创建或获取 session_id]
    C{是否存在历史对话?}
    D[读取历史对话]
    E[直接使用当前问题]
    F[结合历史对话改写问题]
    G[问题转向量]
    H[Chroma 检索相关 chunk]
    I[rerank 重排]
    J{是否检索到有效内容?}
    K[拼接来源上下文]
    L[提示未检索到相关知识]
    M[DeepSeek 流式生成回答]
    N[前端逐字显示]
    O[保存问答历史]

    A --> B --> C
    C -->|是| D --> F
    C -->|否| E
    E --> G
    F --> G
    G --> H --> I --> J
    J -->|是| K --> M
    J -->|否| L --> M
    M --> N --> O
```
