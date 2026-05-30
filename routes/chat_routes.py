# routes/chat_routes.py
import json
from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse # 流式响应
from pydantic import BaseModel # 请求参数校验
from sqlalchemy.orm import Session # 数据库会话

from db import get_db, SessionLocal # 数据库连接工具
from models import ChatSession, ChatMessage # 数据库表模型
from services.rag_service import ask_rag, stream_ask_rag_events # RAG核心服务

router = APIRouter()

#强制校验前端传入的参数，确保接口稳定。
class ChatRequest(BaseModel):
    question: str  # 用户问题（必填）
    document_id: int | None = None # 指定检索的文档ID（可选）
    session_id: int | None = None # 聊天会话ID（可选，没有则新建）


def create_session_if_needed(
    db: Session,
    session_id: int | None,
    title: str
) -> int:
    if session_id is not None:
        return session_id

    ## 无会话ID → 新建会话，标题取问题前30字
    session = ChatSession(title=title[:30])
    db.add(session)
    db.commit()
    db.refresh(session)

    return session.id

#获取最近聊天历史
def get_recent_chat_history(
    db: Session,
    session_id: int,
    limit: int = 6
) -> list[dict]:
    """
    读取最近几条历史消息。
    注意：
    这里在保存当前用户问题之前调用，所以拿到的是“当前问题之前”的历史。
    """
    messages = (
        db.query(ChatMessage)
        .filter(ChatMessage.session_id == session_id)
        .order_by(ChatMessage.created_at.desc())
        .limit(limit)
        .all()
    )

    messages = list(reversed(messages))

    return [
        {
            "role": msg.role,
            "content": msg.content
        }
        for msg in messages
    ]


def save_message(
    db: Session,
    session_id: int,
    role: str,
    content: str
):
    msg = ChatMessage(
        session_id=session_id,
        role=role,
        content=content
    )

    db.add(msg)
    db.commit()


@router.post("/chat")
def chat(
    req: ChatRequest,
    db: Session = Depends(get_db)
):
    # 1. 空值校验
    if not req.question.strip():
        return {
            "code": 400,
            "msg": "question 不能为空"
        }

    session_id = create_session_if_needed(
        db=db,
        session_id=req.session_id,
        title=req.question
    )

    chat_history = get_recent_chat_history(
        db=db,
        session_id=session_id,
        limit=6
    )

    save_message(
        db=db,
        session_id=session_id,
        role="user",
        content=req.question
    )

    result = ask_rag(
        question=req.question,
        document_id=req.document_id,
        chat_history=chat_history
    )

    save_message(
        db=db,
        session_id=session_id,
        role="assistant",
        content=result["answer"]
    )

    return {
        "code": 200,
        "msg": "success",
        "data": {
            "session_id": session_id,
            "answer": result["answer"],
            "sources": result["sources"],
            "rewritten_question": result["rewritten_question"]
        }
    }

#这是前端打字机效果的核心，使用 NDJSON 流式响应（每行一个 JSON）。
@router.post("/chat/stream")
def chat_stream(req: ChatRequest):
    """
    流式问答接口。

    返回格式：application/x-ndjson
    每一行都是一个 JSON：
    {"event": "delta", "content": "..."}
    {"event": "sources", "sources": [...]}
    {"event": "done", "answer": "..."}
    """
    ## 流式生成器函数
    def generate():
        # 1. 手动创建数据库会话（流式无法用Depends）
        db = SessionLocal()

        full_answer = ""
        session_id = None

        try:
            # # 空值校验 → 直接返回错误事件
            if not req.question.strip():
                error_event = {
                    "event": "error",
                    "message": "question 不能为空"
                }
                yield json.dumps(error_event, ensure_ascii=False) + "\n"
                return

            ## 2. 会话管理 + 历史 + 存用户问题（和普通接口一致）
            session_id = create_session_if_needed(
                db=db,
                session_id=req.session_id,
                title=req.question
            )

            chat_history = get_recent_chat_history(
                db=db,
                session_id=session_id,
                limit=6
            )

            save_message(
                db=db,
                session_id=session_id,
                role="user",
                content=req.question
            )

            session_event = {
                "event": "session",
                "session_id": session_id
            }
            ## 3. 先把会话ID推送给前端
            yield json.dumps(session_event, ensure_ascii=False) + "\n"

            ## 4. 核心：流式调用RAG，逐字接收数据
            for event in stream_ask_rag_events(
                question=req.question,
                document_id=req.document_id,
                chat_history=chat_history
            ):
                if event["event"] == "delta":
                    full_answer += event.get("content", "")

                elif event["event"] == "answer":
                    full_answer = event.get("content", "")

                elif event["event"] == "done":
                    if not full_answer:
                        full_answer = event.get("answer", "")

                yield json.dumps(event, ensure_ascii=False) + "\n"

            if full_answer:
                save_message(
                    db=db,
                    session_id=session_id,
                    role="assistant",
                    content=full_answer
                )

        except Exception as e:
            error_event = {
                "event": "error",
                "message": str(e)
            }
            yield json.dumps(error_event, ensure_ascii=False) + "\n"

        finally:
            db.close()

    return StreamingResponse(
        generate(),
        media_type="application/x-ndjson"
    )