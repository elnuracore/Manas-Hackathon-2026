from fastapi import APIRouter, Depends, HTTPException
import aiosqlite
import json
import uuid
import os
from typing import Optional
from anthropic import AsyncAnthropic
import numpy as np

from ..database import get_db
from ..models import ChatRequest, ChatResponseData, GeneralResponse

router = APIRouter(prefix="/chat", tags=["Chat"])

client = AsyncAnthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

def manual_cosine_similarity(vec1, vec2):
    v1 = np.array(vec1)
    v2 = np.array(vec2)
    return np.dot(v1, v2) / (np.linalg.norm(v1) * np.linalg.norm(v2))

@router.post("", response_model=GeneralResponse)
async def chat_rag(request: ChatRequest, db: aiosqlite.Connection = Depends(get_db)):
    session_id = request.session_id or str(uuid.uuid4())
    question = request.question
    
    # 1. Load chunks
    async with db.execute("SELECT id, chunk_text, embedding_json FROM chunks") as cursor:
        chunks = await cursor.fetchall()
        
    context_chunks = []
    
    # Check if embeddings exist
    has_embeddings = any(c['embedding_json'] for c in chunks)
    
    if has_embeddings:
        # 2. Use Cosine Similarity (requires question embedding normally, simplified here per instruction)
        raise HTTPException(status_code=501, detail="Embeddings manual vector scoring requires generating embeddings on upload. Not fully implemented.")
    else:
        # 3. Concatenate all up to 3000 chars
        current_len = 0
        for c in chunks:
            if current_len + len(c['chunk_text']) > 3000:
                break
            context_chunks.append(c['chunk_text'])
            current_len += len(c['chunk_text'])
            
    context = "\n---\n".join(context_chunks)
    
    # 4. Build prompt
    system_prompt = "Ты ИИ-ассистент архива репрессированных. Отвечай ТОЛЬКО на основе предоставленного контекста. Если информации нет — скажи об этом. Отвечай на языке вопроса (русский/кыргызский/английский)."
    user_prompt = f"Контекст из архива:\n{context}\n\nВопрос: {question}"
    
    # 5. Call Anthropic
    try:
        response = await client.messages.create(
            max_tokens=1000,
            system=system_prompt,
            messages=[{"role": "user", "content": user_prompt}],
            model="claude-3-sonnet-20240229"
        )
        answer = response.content[0].text
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
        
    # 6. Save question + answer
    async with db.execute("INSERT INTO chat_history (session_id, role, content) VALUES (?, ?, ?)", (session_id, "user", question)): pass
    async with db.execute("INSERT INTO chat_history (session_id, role, content) VALUES (?, ?, ?)", (session_id, "assistant", answer)): pass
    await db.commit()
    
    # 7. Return
    data = ChatResponseData(
        answer=answer,
        sources=context_chunks[:3], # Simplified sources representation
        session_id=session_id
    )
    return GeneralResponse(data=data.dict(), message="Chat response generated")
