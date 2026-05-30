# routes/eval_routes.py
from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter()


class EvalCase(BaseModel):
    question: str
    ground_truth: str | None = None
    document_id: int | None = None


class EvalRequest(BaseModel):
    cases: list[EvalCase]


@router.post("/eval/ragas")
def ragas_eval(req: EvalRequest):
    """
    RAGAS 评估接口。

    注意：
    不要在文件顶部 import services.eval_service，
    否则 FastAPI 启动时就会强制 import ragas。
    """
    try:
        from services.eval_service import run_ragas_eval
    except Exception as e:
        return {
            "code": 500,
            "msg": "RAGAS 评估模块加载失败，请检查 ragas / langchain 相关依赖版本。",
            "error": str(e)
        }

    cases = [
        case.model_dump()
        for case in req.cases
    ]

    result = run_ragas_eval(cases)

    return {
        "code": 200,
        "msg": "success",
        "data": result
    }