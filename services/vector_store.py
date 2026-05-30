#5. 存入 Chroma 向量库
import chromadb
from services.embedding_service import embed_texts, embed_query

# 连接本地向量数据库，数据存在 ./chroma_db 文件夹（断电不丢）
client = chromadb.PersistentClient(path="./chroma_db")

# 创建/获取一个叫 enterprise_kb 的「集合」= 向量库的表
collection = client.get_or_create_collection(
    name="enterprise_kb"
)

#文档切块 → 生成向量 → 打标签（文档 ID / 页码）→ 存进向量库
def add_chunks_to_vector_store(document_id, filename, chunks):
    # 1. 拿出所有切块的文本
    texts = [chunk["content"] for chunk in chunks]

    # 2. 批量生成向量（调用之前的向量服务）
    embeddings = embed_texts(texts)

    ids = []
    metadatas = []

    # 3. 给每个块生成唯一ID + 附加信息（元数据）
    for i, chunk in enumerate(chunks):
        # 唯一ID：doc_1_chunk_0
        vector_id = f"doc_{document_id}_chunk_{i}"
        ids.append(vector_id)

        # 元数据：方便后续筛选（属于哪个文档、页码、第几块）
        metadatas.append({
            "document_id": str(document_id),
            "filename": filename,
            "page": chunk["page"] if chunk["page"] else -1,
            "chunk_index": i
        })

    # 4. 一次性存入向量库
    collection.add(
        ids=ids,
        documents=texts,
        embeddings=embeddings,
        metadatas=metadatas
    )

    return ids


def search_similar_chunks(question: str, top_k=5, document_id=None):
    # 1. 把用户问题 转成向量
    query_embedding = embed_query(question)

    # 2. 如果指定了文档ID，就只搜这个文档（精准筛选）
    where = None
    if document_id is not None:
        where = {"document_id": str(document_id)}

    # 3. 去向量库查询：最相似的 top_k 个块
    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=top_k, # 默认返回5条最相关的
        where=where      # 筛选条件
    )
    """
    results 的数据结构
    {
        "ids": [ ["id1", "id2", ...] ],           # 每个查询返回的结果ID列表
        "documents": [ ["chunk1", "chunk2", ...] ], # 对应文档块的文本
        "metadatas": [ [{"page":1}, {...}, ...] ], # 元数据列表
        "distances": [ [0.1, 0.2, ...] ]           # 与查询向量的距离（越小越相关）
    }
    """

    # 4. 整理结果返回
    docs = []
    """
    第一维对应几个问题，一个问题就是[0]，三个问题就分别是 results["documents"][0]， results["documents"][1]， results["documents"][2]。
    第二维对应“该查询返回的具体结果”。
    """
    for i in range(len(results["documents"][0])):
        docs.append({
            "content": results["documents"][0][i], # 块文本
            "metadata": results["metadatas"][0][i], # 所属文档/页码
            "distance": results["distances"][0][i] # 相似度（越小越相关）
        })

    return docs

def delete_document_vectors(document_id: int):
    """
    根据 document_id 删除 Chroma 向量库中属于该文档的所有向量。
    """
    collection.delete(
        where={
            "document_id": str(document_id)
        }
    )
