from fastapi import APIRouter, Depends, HTTPException, Query, status
import aiosqlite
from typing import Optional, List

from ..database import get_db
from ..models import PersonCreate, PersonUpdate, GeneralResponse
from ..auth import get_current_user

router = APIRouter(prefix="/persons", tags=["Persons"])

def check_moderator(user: dict = Depends(get_current_user)):
    if user.get('role') != 'moderator':
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only moderators can perform this action")
    return user

@router.get("", response_model=GeneralResponse)
async def get_persons(
    search: Optional[str] = None,
    region: Optional[str] = None,
    charge: Optional[str] = None,
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    db: aiosqlite.Connection = Depends(get_db)
):
    offset = (page - 1) * limit
    
    query = "SELECT * FROM persons"
    conditions = []
    params = []
    
    if search:
        conditions.append("(full_name LIKE ? OR biography LIKE ?)")
        params.extend([f"%{search}%", f"%{search}%"])
    if region:
        conditions.append("region = ?")
        params.append(region)
    if charge:
        conditions.append("charge = ?")
        params.append(charge)
        
    if conditions:
        query += " WHERE " + " AND ".join(conditions)
        
    query += " LIMIT ? OFFSET ?"
    params.extend([limit, offset])
    
    async with db.execute(query, params) as cursor:
        persons = await cursor.fetchall()
        
    # Count total
    count_query = "SELECT COUNT(*) FROM persons"
    if conditions:
        count_query += " WHERE " + " AND ".join(conditions)
    async with db.execute(count_query, params[:-2]) as count_cursor:
        total = (await count_cursor.fetchone())[0]

    return GeneralResponse(data={"items": [dict(p) for p in persons], "total": total, "page": page, "limit": limit})

@router.get("/{person_id}", response_model=GeneralResponse)
async def get_person(person_id: int, db: aiosqlite.Connection = Depends(get_db)):
    async with db.execute("SELECT * FROM persons WHERE id = ?", (person_id,)) as cursor:
        person = await cursor.fetchone()
        if not person:
            raise HTTPException(status_code=404, detail="Person not found")
        return GeneralResponse(data=dict(person))

@router.post("", response_model=GeneralResponse)
async def create_person(person: PersonCreate, current_user: dict = Depends(get_current_user), db: aiosqlite.Connection = Depends(get_db)):
    # Duplicate check
    async with db.execute("SELECT id FROM persons WHERE full_name = ? AND birth_year = ?", (person.full_name, person.birth_year)) as cursor:
        duplicate = await cursor.fetchone()
        if duplicate:
            raise HTTPException(status_code=409, detail=f"Такая запись уже существует. ID: {duplicate['id']}")
            
    fields = list(person.dict(exclude_unset=True).keys())
    values = tuple(person.dict(exclude_unset=True).values())
    placeholders = ",".join(["?"] * len(fields))
    
    query = f"INSERT INTO persons ({','.join(fields)}) VALUES ({placeholders})"
    async with db.execute(query, values) as cursor:
        await db.commit()
        new_id = cursor.lastrowid
        
    return GeneralResponse(data={"id": new_id}, message="Person created successfully")

@router.put("/{person_id}", response_model=GeneralResponse)
async def update_person(person_id: int, person: PersonUpdate, db: aiosqlite.Connection = Depends(get_db), current_user: dict = Depends(check_moderator)):
    update_data = person.dict(exclude_unset=True)
    if not update_data:
        raise HTTPException(status_code=400, detail="No valid fields provided for update")
        
    set_clause = ", ".join([f"{k} = ?" for k in update_data.keys()])
    values = list(update_data.values())
    values.append(person_id)
    
    async with db.execute(f"UPDATE persons SET {set_clause} WHERE id = ?", values) as cursor:
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Person not found")
        await db.commit()
        
    return GeneralResponse(message="Person updated successfully")

@router.delete("/{person_id}", response_model=GeneralResponse)
async def delete_person(person_id: int, db: aiosqlite.Connection = Depends(get_db), current_user: dict = Depends(check_moderator)):
    async with db.execute("DELETE FROM persons WHERE id = ?", (person_id,)) as cursor:
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Person not found")
        await db.commit()
        
    return GeneralResponse(message="Person deleted")

@router.patch("/{person_id}/verify", response_model=GeneralResponse)
async def verify_person(person_id: int, db: aiosqlite.Connection = Depends(get_db), current_user: dict = Depends(check_moderator)):
    async with db.execute("UPDATE persons SET status = 'verified' WHERE id = ?", (person_id,)) as cursor:
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Person not found")
        await db.commit()
        
    return GeneralResponse(message="Person verified")
