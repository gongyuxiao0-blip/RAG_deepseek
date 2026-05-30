# services/rerank_service.py
from sentence_transformers import CrossEncoder
from config import settings

_reranker = None
_reranker_load_failed = False


def get_reranker():
    """
    懒加载 rerank 模型。

    原来的问题：
    reranker = CrossEncoder(settings.RERANK_MODEL_NAME)
    写在文件最外层，导致 FastAPI 启动时就强制下载模型。
    如果 Hugging Face 网络失败，整个后端直接启动失败。

    现在改成：
    第一次真正需要 rerank 时再加载。
    如果加载失败，就返回 None，让系统退回普通向量检索。
    """
    global _reranker
    global _reranker_load_failed

    if _reranker_load_failed:
        return None

    if _reranker is not None:
        return _reranker

    try:
        print(f"正在加载 rerank 模型：{settings.RERANK_MODEL_NAME}")
        _reranker = CrossEncoder(settings.RERANK_MODEL_NAME)
        print("rerank 模型加载成功")
        return _reranker

    except Exception as e:
        print("rerank 模型加载失败，将退回普通向量检索。")
        print(f"错误信息：{e}")
        _reranker_load_failed = True
        return None


def rerank_docs(
    question: str,
    docs: list[dict],
    top_n: int = 5,
    score_threshold: float | None = None
) -> list[dict]:
    """
    对向量召回的候选 chunk 进行 rerank。

    如果 rerank 模型加载失败，则直接返回向量检索结果的前 top_n 条。
    """
    if not docs:
        return []

    reranker = get_reranker()

    # 如果 rerank 模型不可用，就退回普通向量检索结果
    if reranker is None:
        fallback_docs = docs[:top_n]

        for doc in fallback_docs:
            doc["rerank_score"] = None

        return fallback_docs

    pairs = [
        [question, doc["content"]]
        for doc in docs
    ]

    scores = reranker.predict(pairs)

    reranked_docs = []

    for doc, score in zip(docs, scores):
        new_doc = dict(doc)
        new_doc["rerank_score"] = float(score)
        reranked_docs.append(new_doc)

    reranked_docs = sorted(
        reranked_docs,
        key=lambda x: x["rerank_score"],
        reverse=True
    )

    if score_threshold is not None:
        reranked_docs = [
            doc for doc in reranked_docs
            if doc["rerank_score"] >= score_threshold
        ]

    return reranked_docs[:top_n]