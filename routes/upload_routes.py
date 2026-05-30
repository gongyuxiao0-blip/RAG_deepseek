import os
import shutil
from fastapi import APIRouter, UploadFile, File, Depends, HTTPException
from sqlalchemy.orm import Session

from config import settings
from db import get_db
from models import Document, DocumentChunk
from services.file_parser import parse_file
from services.text_splitter import split_pages_to_chunks
from services.vector_store import add_chunks_to_vector_store
#FastAPI 后端的上传文件接口，用于接收用户上传的文档，解析、切分、存入向量库，并记录到数据库。

#创建独立的 API 路由，后续可以挂载到主应用。
router = APIRouter()


@router.post("/upload")
async def upload_file(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    filename = file.filename
    ext = os.path.splitext(filename)[1].lower()

    if ext not in [".pdf", ".docx", ".md", ".txt"]:
        raise HTTPException(
            status_code=400,
            detail="仅支持 PDF、Word、Markdown、TXT 文件"
        )

    file_path = os.path.join(settings.UPLOAD_DIR, filename)

    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    doc = Document(
        filename=filename,
        file_type=ext.replace(".", ""),
        file_path=file_path,
        status="uploaded"
    )

    db.add(doc)
    db.commit()
    db.refresh(doc)

    try:
        pages = parse_file(file_path)

        chunks = split_pages_to_chunks(
            pages=pages,
            chunk_size=800,
            chunk_overlap=120
        )

        vector_ids = add_chunks_to_vector_store(
            document_id=doc.id,
            filename=filename,
            chunks=chunks
        )

        for index, chunk in enumerate(chunks):
            chunk_record = DocumentChunk(
                document_id=doc.id,
                chunk_index=index,
                content=chunk["content"],
                page_number=chunk["page"],
                vector_id=vector_ids[index]
            )
            db.add(chunk_record)

        doc.status = "indexed"
        doc.chunk_count = len(chunks)

        db.commit()

        return {
            "code": 200,
            "msg": "上传并入库成功",
            "data": {
                "document_id": doc.id,
                "filename": filename,
                "chunk_count": len(chunks)
            }
        }

    except Exception as e:
        doc.status = "failed"
        db.commit()

        raise HTTPException(
            status_code=500,
            detail=f"文档处理失败：{str(e)}"
        )