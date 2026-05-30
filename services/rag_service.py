# services/rag_service.py
import json
from typing import Iterable

from openai import OpenAI

from config import settings
from services.vector_store import search_similar_chunks
from services.rerank_service import rerank_docs


client = OpenAI(
    api_key=settings.DEEPSEEK_API_KEY,
    base_url=settings.DEEPSEEK_BASE_URL
)


NO_ANSWER_TEXT = "根据当前文档未找到相关依据。"


REWRITE_PROMPT = """
你是一个 RAG 检索问题改写助手。

你的任务：
根据历史对话和当前问题，将当前问题改写成一个可以独立用于知识库检索的问题。

要求：
1. 如果当前问题本身已经完整，则原样返回。
2. 如果当前问题包含“它、这个、上述、刚才、这些”等指代词，要结合历史对话补全。
3. 只输出改写后的问题，不要解释。

【历史对话】
{chat_history}

【当前问题】
{question}
"""


RAG_SYSTEM_PROMPT = """
你是企业知识库智能问答助手。

请严格根据提供的【知识库片段】回答用户问题。

要求：
1. 只能依据知识库片段回答。
2. 如果知识库片段中没有答案，请回答：“根据当前文档未找到相关依据。”
3. 回答要准确、简洁、结构化。
4. 关键结论后面必须标注引用编号，例如：[来源1]。
5. 不要编造知识库中不存在的信息。
6. 历史对话只用于理解用户追问，不可作为事实依据。
"""


RAG_USER_PROMPT = """
【历史对话】
{chat_history}

【知识库片段】
{context}

【用户原始问题】
{question}

【用于检索的改写问题】
{rewritten_question}

请根据知识库片段回答用户原始问题。
"""


def call_deepseek(messages: list[dict], temperature: float = 0) -> str:
    """
    非流式调用 DeepSeek。
    """
    response = client.chat.completions.create(
        model=settings.DEEPSEEK_MODEL,
        messages=messages,
        temperature=temperature,
        stream=False,
        extra_body={
            "thinking": {
                "type": "disabled"
            }
        }
    )

    return response.choices[0].message.content or ""


def stream_deepseek(messages: list[dict], temperature: float = 0):
    """
    流式调用 DeepSeek。
    """
    stream = client.chat.completions.create(
        model=settings.DEEPSEEK_MODEL,
        messages=messages,
        temperature=temperature,
        stream=True,
        extra_body={
            "thinking": {
                "type": "disabled"
            }
        }
    )

    for chunk in stream:
        if not chunk.choices:
            continue

        delta = chunk.choices[0].delta

        if delta and delta.content:
            yield delta.content


def format_chat_history(chat_history: list[dict], max_chars: int = 3000) -> str:
    """
    将最近几轮历史对话转成字符串。
    chat_history 示例：
    [
        {"role": "user", "content": "..."},
        {"role": "assistant", "content": "..."}
    ]
    """
    if not chat_history:
        return "无"

    lines = []

    for msg in chat_history:
        role = msg.get("role")
        content = msg.get("content", "")

        if role == "user":
            role_name = "用户"
        elif role == "assistant":
            role_name = "助手"
        else:
            role_name = role

        lines.append(f"{role_name}：{content}")

    history_text = "\n".join(lines)

    if len(history_text) > max_chars:
        history_text = history_text[-max_chars:]

    return history_text


def rewrite_question_with_history(
    question: str,
    chat_history: list[dict] | None = None
) -> str:
    """
    真正多轮 RAG 的关键：
    不是只把历史塞给 LLM，而是先把追问改写成独立问题，再用于检索。
    """
    chat_history = chat_history or []

    if not chat_history:
        return question

    history_text = format_chat_history(chat_history)

    prompt = REWRITE_PROMPT.format(
        chat_history=history_text,
        question=question
    )

    try:
        rewritten = call_deepseek(
            messages=[
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            temperature=0
        ).strip()

        return rewritten or question

    except Exception:
        return question

##拼接知识库上下文
def build_context(retrieved_docs: list[dict]) -> str:
    context_parts = []

    for index, doc in enumerate(retrieved_docs):
        meta = doc["metadata"]

        filename = meta.get("filename", "未知文件")
        page = meta.get("page", -1)
        chunk_index = meta.get("chunk_index", -1)

        if page == -1:
            source_info = f"[来源{index + 1}] 文件：{filename}，切片：{chunk_index}"
        else:
            source_info = f"[来源{index + 1}] 文件：{filename}，页码：{page}，切片：{chunk_index}"

        rerank_score = doc.get("rerank_score")
        distance = doc.get("distance")

        score_info = ""

        if distance is not None:
            score_info += f"，向量距离：{distance:.4f}"

        if rerank_score is not None:
            score_info += f"，rerank分数：{rerank_score:.4f}"

        context_parts.append(
            f"{source_info}{score_info}\n{doc['content']}"
        )

    return "\n\n".join(context_parts)


def build_sources(retrieved_docs: list[dict]) -> list[dict]:
    sources = []

    for index, doc in enumerate(retrieved_docs):
        meta = doc["metadata"]

        sources.append({
            "source_id": f"来源{index + 1}",
            "filename": meta.get("filename"),
            "page": meta.get("page"),
            "chunk_index": meta.get("chunk_index"),
            "content": doc["content"][:500],
            "distance": doc.get("distance"),
            "rerank_score": doc.get("rerank_score")
        })

    return sources


def retrieve_with_rerank(
    question: str,
    document_id: int | None = None,
    candidate_top_k: int | None = None,
    final_top_k: int | None = None
) -> list[dict]:
    """
    检索增强流程：
    1. 向量库召回 candidate_top_k 个候选
    2. 可选向量距离过滤
    3. rerank 重排序
    4. rerank 阈值过滤
    5. 返回 final_top_k 个上下文
    """
    candidate_top_k = candidate_top_k or settings.CANDIDATE_TOP_K
    final_top_k = final_top_k or settings.FINAL_TOP_K

    candidates = search_similar_chunks(
        question=question,
        top_k=candidate_top_k,
        document_id=document_id
    )

    if not candidates:
        return []

    vector_threshold = settings.VECTOR_DISTANCE_THRESHOLD

    if vector_threshold not in [None, ""]:
        vector_threshold = float(vector_threshold)

        candidates = [
            doc for doc in candidates
            if doc.get("distance") is not None
            and doc["distance"] <= vector_threshold
        ]

    if not candidates:
        return []

    reranked_docs = rerank_docs(
        question=question,
        docs=candidates,
        top_n=final_top_k,
        score_threshold=settings.RERANK_SCORE_THRESHOLD
    )

    return reranked_docs


def build_rag_messages(
    question: str,
    rewritten_question: str,
    chat_history: list[dict],
    retrieved_docs: list[dict]
) -> list[dict]:
    history_text = format_chat_history(chat_history)
    context = build_context(retrieved_docs)

    user_prompt = RAG_USER_PROMPT.format(
        chat_history=history_text,
        context=context,
        question=question,
        rewritten_question=rewritten_question
    )

    return [
        {
            "role": "system",
            "content": RAG_SYSTEM_PROMPT
        },
        {
            "role": "user",
            "content": user_prompt
        }
    ]


def ask_rag(
    question: str,
    document_id: int | None = None,
    chat_history: list[dict] | None = None,
    candidate_top_k: int | None = None,
    final_top_k: int | None = None
):
    """
    非流式 RAG 问答。
    """
    chat_history = chat_history or []

    rewritten_question = rewrite_question_with_history(
        question=question,
        chat_history=chat_history
    )

    retrieved_docs = retrieve_with_rerank(
        question=rewritten_question,
        document_id=document_id,
        candidate_top_k=candidate_top_k,
        final_top_k=final_top_k
    )

    if not retrieved_docs:
        return {
            "answer": NO_ANSWER_TEXT,
            "sources": [],
            "rewritten_question": rewritten_question,
            "contexts": []
        }

    messages = build_rag_messages(
        question=question,
        rewritten_question=rewritten_question,
        chat_history=chat_history,
        retrieved_docs=retrieved_docs
    )

    answer = call_deepseek(
        messages=messages,
        temperature=0
    )

    return {
        "answer": answer,
        "sources": build_sources(retrieved_docs),
        "rewritten_question": rewritten_question,
        "contexts": [doc["content"] for doc in retrieved_docs]
    }


def stream_ask_rag_events(
    question: str,
    document_id: int | None = None,
    chat_history: list[dict] | None = None,
    candidate_top_k: int | None = None,
    final_top_k: int | None = None
) -> Iterable[dict]:
    """
    流式 RAG 问答。
    这里不直接返回字符串，而是返回事件 dict，由 route 层编码为 NDJSON。
    """
    chat_history = chat_history or []

    rewritten_question = rewrite_question_with_history(
        question=question,
        chat_history=chat_history
    )

    yield {
        "event": "rewritten_question",
        "rewritten_question": rewritten_question
    }

    retrieved_docs = retrieve_with_rerank(
        question=rewritten_question,
        document_id=document_id,
        candidate_top_k=candidate_top_k,
        final_top_k=final_top_k
    )

    if not retrieved_docs:
        yield {
            "event": "answer",
            "content": NO_ANSWER_TEXT
        }

        yield {
            "event": "done",
            "answer": NO_ANSWER_TEXT,
            "sources": [],
            "contexts": []
        }

        return

    sources = build_sources(retrieved_docs)
    contexts = [doc["content"] for doc in retrieved_docs]

    yield {
        "event": "sources",
        "sources": sources
    }

    messages = build_rag_messages(
        question=question,
        rewritten_question=rewritten_question,
        chat_history=chat_history,
        retrieved_docs=retrieved_docs
    )

    full_answer = ""

    for token in stream_deepseek(
        messages=messages,
        temperature=0
    ):
        full_answer += token

        yield {
            "event": "delta",
            "content": token
        }

    yield {
        "event": "done",
        "answer": full_answer,
        "sources": sources,
        "contexts": contexts
    }