# import os
# from dotenv import load_dotenv
#
# load_dotenv()
#
#
# class Settings:
#     DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY")
#     DEEPSEEK_BASE_URL = "https://api.deepseek.com"
#
#     MYSQL_HOST = os.getenv("MYSQL_HOST", "localhost")
#     MYSQL_PORT = os.getenv("MYSQL_PORT", "3306")
#     MYSQL_USER = os.getenv("MYSQL_USER", "root")
#     MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", "12345")
#     MYSQL_DATABASE = os.getenv("MYSQL_DATABASE", "rag_kb")
#
#     UPLOAD_DIR = "uploads"
#     CHROMA_DIR = "chroma_db"
#
#     EMBEDDING_MODEL_NAME = "BAAI/bge-small-zh-v1.5"
#
#
# settings = Settings()
import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY")
    DEEPSEEK_BASE_URL = "https://api.deepseek.com"

    # 新版 DeepSeek 模型
    # 非深度思考、速度更快：deepseek-v4-flash
    # 质量更强、成本更高：deepseek-v4-pro
    DEEPSEEK_MODEL = os.getenv("DEEPSEEK_MODEL", "deepseek-v4-flash")

    MYSQL_HOST = os.getenv("MYSQL_HOST", "localhost")
    MYSQL_PORT = os.getenv("MYSQL_PORT", "3306")
    MYSQL_USER = os.getenv("MYSQL_USER", "root")
    MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", "123456")
    MYSQL_DATABASE = os.getenv("MYSQL_DATABASE", "rag_work")

    UPLOAD_DIR = "uploads"
    CHROMA_DIR = "chroma_db"

    EMBEDDING_MODEL_NAME = os.getenv(
        "EMBEDDING_MODEL_NAME",
        "BAAI/bge-small-zh-v1.5"
    )

    # rerank 模型
    # 如果下载慢，可以改成本地路径
    RERANK_MODEL_NAME = os.getenv(
        "RERANK_MODEL_NAME",
        "BAAI/bge-reranker-base"
    )

    # 召回候选数量：先从向量库召回更多，再 rerank
    CANDIDATE_TOP_K = int(os.getenv("CANDIDATE_TOP_K", "20"))

    # 最终给 LLM 的上下文数量
    FINAL_TOP_K = int(os.getenv("FINAL_TOP_K", "5"))

    # Chroma distance 越小越相似。
    # 不同向量库/距离算法范围不完全一致，默认不启用。
    # 想启用可以在 .env 中配置，例如：VECTOR_DISTANCE_THRESHOLD=1.2
    VECTOR_DISTANCE_THRESHOLD = os.getenv("VECTOR_DISTANCE_THRESHOLD")

    # rerank 分数阈值。
    # BGE reranker 常见情况下相关分数为正，不相关可能偏低或为负。
    # 这里默认 0.0，比直接拒答温和一些。
    RERANK_SCORE_THRESHOLD = float(os.getenv("RERANK_SCORE_THRESHOLD", "0.2"))


settings = Settings()