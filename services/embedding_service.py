#4. Embedding 向量化
from sentence_transformers import SentenceTransformer

embedding_model = SentenceTransformer("BAAI/bge-m3")


def embed_texts(texts: list[str]):
    vectors = embedding_model.encode(
        texts,
        normalize_embeddings=True # 向量标准化（让检索更准确）
    )
    # 转成普通列表格式，方便存数据库
    """
    ["人工智能是一门技术...", "它应用在医疗...", ...] ----->[[0.1, 0.3, -0.2...], [0.5, -0.1, 0.8...], ...]
    """
    return vectors.tolist()


def embed_query(query: str):
    """
    复用上面的函数，把用户的1个问题 转成 1个向量
    取列表里的第 1 个元素（索引从 0 开始）
    query="AI是什么" ------->embed_texts([query])成 向量列表[ [0.12, 0.35, -0.08, ...] ]----------------->embed_texts([query])[0]成 向量[0.12, 0.35, -0.08, ...]
    """
    return embed_texts([query])[0]