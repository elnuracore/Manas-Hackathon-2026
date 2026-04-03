from fastapi import APIRouter, Depends, Query
import aiosqlite
from typing import Optional

from ..database import get_db
from ..models import GeneralResponse

router = APIRouter(prefix="/search", tags=["Search"])

@router.get("", response_model=GeneralResponse)
async def full_text_search(
    q: Optional[str] = None,
    region: Optional[str] = None,
    year_from: Optional[int] = None,
    year_to: Optional[int] = None,
    charge_type: Optional[str] = None,
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    db: aiosqlite.Connection = Depends(get_db)
):
    offset = (page - 1) * limit
    
    query = "SELECT * FROM persons"
    conditions = []
    params = []
    
    if q:
        conditions.append("(full_name LIKE ? OR biography LIKE ? OR charge LIKE ?)")
        params.extend([f"%{q}%", f"%{q}%", f"%{q}%"])
    if region:
        conditions.append("region LIKE ?")
        params.append(f"%{region}%")
    if year_from:
        conditions.append("birth_year >= ?")
        params.append(year_from)
    if year_to:
        conditions.append("birth_year <= ?")
        params.append(year_to)
    if charge_type:
        conditions.append("charge LIKE ?")
        params.append(f"%{charge_type}%")
        
    if conditions:
        query += " WHERE " + " AND ".join(conditions)
        
    query += " LIMIT ? OFFSET ?"
    params.extend([limit, offset])
    
    async with db.execute(query, params) as cursor:
        persons = await cursor.fetchall()
        
    count_query = "SELECT COUNT(*) FROM persons"
    if conditions:
        count_query += " WHERE " + " AND ".join(conditions)
    async with db.execute(count_query, params[:-2]) as count_cursor:
        total = (await count_cursor.fetchone())[0]

    return GeneralResponse(
        data={
            "items": [dict(p) for p in persons], 
            "total": total, 
            "page": page, 
            "limit": limit
        },
        message="Search completed"
    )
