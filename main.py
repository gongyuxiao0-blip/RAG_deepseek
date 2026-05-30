import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config import settings
from db import Base, engine
from routes.upload_routes import router as upload_router
from routes.chat_routes import router as chat_router
from routes.document_routes import router as document_router
from routes.eval_routes import router as eval_router


os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
os.makedirs(settings.CHROMA_DIR, exist_ok=True)

Base.metadata.create_all(bind=engine)

app = FastAPI(title="企业知识库 RAG 智能问答系统")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(eval_router, prefix="/api/kb", tags=["RAGAS评估"])
app.include_router(upload_router, prefix="/api/kb", tags=["文件上传"])
app.include_router(chat_router, prefix="/api/kb", tags=["知识库问答"])
app.include_router(document_router, prefix="/api/kb", tags=["文档管理"])


@app.get("/")
def root():
    return {
        "code": 200,
        "msg": "RAG Knowledge Base API is running"
    }

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )