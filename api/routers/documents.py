from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
import aiosqlite
import json
import logging
from typing import Optional

from ..database import get_db
from ..models import GeneralResponse
from ..auth import get_current_user

router = APIRouter(prefix="/documents", tags=["Documents"])

def chunk_text(text: str, chunk_size=800, overlap=100):
    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunks.append(text[start:end])
        start += chunk_size - overlap
    return chunks

@router.post("/upload", response_model=GeneralResponse)
async def upload_document(
    file: UploadFile = File(...), 
    person_id: Optional[int] = None, 
    db: aiosqlite.Connection = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    if not file.filename.endswith(('.txt', '.md')):
        raise HTTPException(status_code=400, detail="Only .txt and .md files are supported")
        
    content = (await file.read()).decode("utf-8")
    
    async with db.execute(
        "INSERT INTO documents (filename, content, person_id) VALUES (?, ?, ?)",
        (file.filename, content, person_id)
    ) as cursor:
        doc_id = cursor.lastrowid
        
    chunks = chunk_text(content)
    
    # Store chunks
    for idx, chunk in enumerate(chunks):
        async with db.execute(
            "INSERT INTO chunks (document_id, chunk_text, chunk_index) VALUES (?, ?, ?)",
            (doc_id, chunk, idx)
        ):
            pass
            
    await db.commit()
    return GeneralResponse(data={"document_id": doc_id, "chunks_count": len(chunks)}, message="Document uploaded and chunked")

@router.get("", response_model=GeneralResponse)
async def list_documents(db: aiosqlite.Connection = Depends(get_db)):
    async with db.execute("SELECT id, filename, person_id, uploaded_at FROM documents") as cursor:
        docs = await cursor.fetchall()
    return GeneralResponse(data=[dict(d) for d in docs])

@router.get("/{document_id}", response_model=GeneralResponse)
async def get_document(document_id: int, db: aiosqlite.Connection = Depends(get_db)):
    async with db.execute("SELECT * FROM documents WHERE id = ?", (document_id,)) as cursor:
        doc = await cursor.fetchone()
        if not doc:
            raise HTTPException(status_code=404, detail="Document not found")
            
    async with db.execute("SELECT id, chunk_index, chunk_text FROM chunks WHERE document_id = ? ORDER BY chunk_index", (document_id,)) as cursor:
        chunks = await cursor.fetchall()
        
    result = dict(doc)
    result["chunks"] = [dict(c) for c in chunks]
    return GeneralResponse(data=result)
