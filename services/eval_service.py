#Hugging Face 标准数据集类，RAGAS 要求输入必须是这种格式，方便批量并行处理
from datasets import Dataset

from langchain_deepseek import ChatDeepSeek
#Hugging Face 嵌入模型封装，用于计算文本相似度相关指标
from langchain_huggingface import HuggingFaceEmbeddings
#RAGAS 框架的核心评估函数，执行整个评估逻辑
from ragas import evaluate
#适配器，把 LangChain 格式的 LLM 和嵌入模型转换成 RAGAS 能识别的格式
from ragas.llms import LangchainLLMWrapper
from ragas.embeddings import LangchainEmbeddingsWrapper

from config import settings
#自己项目的 RAG 服务接口，输入问题返回回答和检索到的上下文
from services.rag_service import ask_rag
"""
这段代码实现了一个可复用的 RAG 性能自动化测试流水线：
    1.接收批量测试用例（问题 + 可选标准答案）
    2.自动调用你自己的 RAG 服务获取回答和检索上下文
    3.用 DeepSeek 大模型作为 "智能裁判"，结合嵌入模型计算多个核心质量指标
    4.输出整体得分摘要和每个测试用例的详细评估结果
    5.全程无人工干预，可集成到 CI/CD 流水线实现每次代码变更后的自动回归测试
"""
def get_ragas_metrics(has_ground_truth: bool):
    """
    RAGAS 不同版本中 metrics API 可能略有变化。
    这里优先使用常见的函数式 metrics。
    如果导入失败，就返回 None，让 evaluate 自动选择可用指标。
    """
    try:
        from ragas.metrics import (
            #衡量生成的回答是否严格基于检索到的上下文，有没有编造不存在的信息（幻觉）
            faithfulness,

            #衡量生成的回答和用户问题的相关程度，有没有答非所问
            answer_relevancy,

            #衡量检索到的所有上下文片段中，真正对回答问题有用的比例
            context_precision,

            #衡量标准答案中所有必要信息，有多少被检索到的上下文覆盖了
            context_recall,
        )

        metrics = [
            faithfulness,
            answer_relevancy,
        ]

        if has_ground_truth:
            metrics.extend([
                context_precision,
                context_recall,
            ])

        return metrics

    except Exception:
        return None


def build_ragas_evaluator_llm():
    """
    使用 DeepSeek 作为 RAGAS 评估模型。
    """
    llm = ChatDeepSeek(
        model=settings.DEEPSEEK_MODEL,
        api_key=settings.DEEPSEEK_API_KEY,
        base_url=settings.DEEPSEEK_BASE_URL,
        temperature=0,
        extra_body={
            "thinking": {
                "type": "disabled"
            }
        }
    )

    #最后用LangchainLLMWrapper包装，因为 RAGAS 不直接接受 LangChain 原生的 LLM 对象
    return LangchainLLMWrapper(llm)

#构建评估用嵌入模型
def build_ragas_embeddings():
    """
    使用和知识库一致的 embedding 模型进行相关性评估。
    """
    embeddings = HuggingFaceEmbeddings(
        model_name=settings.EMBEDDING_MODEL_NAME,
        encode_kwargs={
            "normalize_embeddings": True
        }
    )
    return LangchainEmbeddingsWrapper(embeddings)

#接收测试用例列表，每个用例格式示例
def run_ragas_eval(cases: list[dict]):
    """
    cases 示例：
    [
        {
            "question": "员工请假流程是什么？",
            "ground_truth": "员工需要提交请假申请，经主管审批后由人事备案。",
            "document_id": 1
        }
    ]
    """
    rows = []

    ## 先判断所有测试用例是否都有标准答案
    has_ground_truth = all(
        case.get("ground_truth")
        for case in cases
    )

    for case in cases:
        question = case["question"]
        ground_truth = case.get("ground_truth", "")
        document_id = case.get("document_id")

        rag_result = ask_rag(
            question=question,
            document_id=document_id,
            chat_history=[]
        )

        rows.append({
            "question": question,
            "answer": rag_result["answer"],
            "contexts": rag_result.get("contexts", []),
            "ground_truth": ground_truth
        })

    ## 转换成Hugging Face Dataset格式
    dataset = Dataset.from_list(rows)

    # 获取评估指标、评估LLM和嵌入模型
    metrics = get_ragas_metrics(has_ground_truth=has_ground_truth)
    evaluator_llm = build_ragas_evaluator_llm()
    evaluator_embeddings = build_ragas_embeddings()

    # 执行RAGAS评估
    result = evaluate(
        dataset=dataset,
        metrics=metrics,
        llm=evaluator_llm,
        embeddings=evaluator_embeddings,
        show_progress=False,
        raise_exceptions=False
    )

    # 处理评估结果
    try:
        detail_df = result.to_pandas()
        details = detail_df.to_dict(orient="records") #每个用例的详细结果

        numeric_means = detail_df.select_dtypes(include="number").mean().to_dict() # 整体平均得分

    except Exception:
        details = []
        numeric_means = {}

    return {
        "summary": numeric_means, # 整体得分摘要
        "details": details, #每个测试用例的详细评估
        "raw_result": str(result) # 原始RAGAS结果字符串
    }

"""
例如：
{
    "summary": {
        "faithfulness": 0.92,
        "answer_relevancy": 0.88,
        "context_precision": 0.85,
        "context_recall": 0.90
    },
    "details": [
        {
            "question": "员工请假流程是什么？",
            "answer": "...",
            "contexts": ["..."],
            "ground_truth": "...",
            "faithfulness": 1.0,
            "answer_relevancy": 0.95,
            "context_precision": 0.9,
            "context_recall": 1.0
        }
    ],
    "raw_result": "..."
}
"""