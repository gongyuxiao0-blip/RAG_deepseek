from fastapi import APIRouter, Depends, HTTPException
#SQLAlchemy 的数据库会话对象，用于执行数据库操作
from sqlalchemy.orm import Session

from db import get_db
from models import Document, DocumentChunk
from services.vector_store import delete_document_vectors
"""
创建一个独立的路由实例，后续所有接口都挂载在这个路由上。
在主应用中可以通过app.include_router(router, prefix="/api")将其挂载到/api路径下，最终接口地址会变成/api/documents。
"""
router = APIRouter()


@router.get("/documents")
def list_documents(db: Session = Depends(get_db)):
    #查询数据库中所有文档，按创建时间倒序排列（最新上传的排在最前面），返回文档的基本元信息，用于前端展示文档列表页面。
    docs = db.query(Document).order_by(Document.created_at.desc()).all()

    data = []

    for doc in docs:
        data.append({
            "id": doc.id,
            "filename": doc.filename,
            "file_type": doc.file_type,
            "status": doc.status,
            "chunk_count": doc.chunk_count,
            "created_at": str(doc.created_at)
        })

    return {
        "code": 200,
        "msg": "success",
        "data": data
    }

#根据文档 ID 查询单个文档的详细信息，包括该文档被切分后的所有文本分块，用于前端展示文档内容预览和分块管理。
@router.get("/documents/{document_id}")
def get_document_detail(
    document_id: int,
    db: Session = Depends(get_db)
):
    doc = db.query(Document).filter(Document.id == document_id).first()

    if not doc:
        raise HTTPException(status_code=404, detail="文档不存在")

    chunks = db.query(DocumentChunk).filter(
        DocumentChunk.document_id == document_id
    ).order_by(DocumentChunk.chunk_index.asc()).all()

    return {
        "code": 200,
        "msg": "success",
        "data": {
            "id": doc.id,
            "filename": doc.filename,
            "file_type": doc.file_type,
            "status": doc.status,
            "chunk_count": doc.chunk_count,
            "chunks": [
                {
                    "chunk_index": chunk.chunk_index,
                    "page_number": chunk.page_number,
                    "content": chunk.content[:300],
                    "vector_id": chunk.vector_id
                }
                for chunk in chunks
            ]
        }
    }


@router.delete("/documents/{document_id}")
def delete_document(
    document_id: int,
    db: Session = Depends(get_db)
):
    doc = db.query(Document).filter(Document.id == document_id).first()

    if not doc:
        raise HTTPException(status_code=404, detail="文档不存在")

    db.query(DocumentChunk).filter(
        DocumentChunk.document_id == document_id
    ).delete()

    db.delete(doc)
    db.commit()

    delete_document_vectors(document_id)

    return {
        "code": 200,
        "msg": "删除成功"
    }