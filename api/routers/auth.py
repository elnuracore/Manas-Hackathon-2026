from fastapi import APIRouter, Depends, HTTPException, status
from datetime import timedelta
import aiosqlite

from ..database import get_db
from ..models import UserCreate, UserLogin, GeneralResponse, TokenResponse, UserResponse
from ..auth import get_password_hash, verify_password, create_access_token, ACCESS_TOKEN_EXPIRE_MINUTES, get_current_user

router = APIRouter(prefix="/auth", tags=["Auth"])

@router.post("/register", response_model=GeneralResponse)
async def register(user: UserCreate, db: aiosqlite.Connection = Depends(get_db)):
    async with db.execute("SELECT id FROM users WHERE username = ? OR email = ?", (user.username, user.email)) as cursor:
        if await cursor.fetchone():
            raise HTTPException(status_code=400, detail="Username or email already registered")

    hashed_password = get_password_hash(user.password)
    
    async with db.execute(
        "INSERT INTO users (username, email, hashed_password) VALUES (?, ?, ?)",
        (user.username, user.email, hashed_password)
    ) as cursor:
        await db.commit()
        user_id = cursor.lastrowid
        
    access_token = create_access_token(
        data={"sub": user.username}, expires_delta=timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    return GeneralResponse(data={"access_token": access_token, "token_type": "bearer", "user_id": user_id}, message="User registered successfully")

@router.post("/login", response_model=GeneralResponse)
async def login(user: UserLogin, db: aiosqlite.Connection = Depends(get_db)):
    async with db.execute("SELECT id, username, hashed_password FROM users WHERE username = ?", (user.username,)) as cursor:
        db_user = await cursor.fetchone()
        
    if not db_user or not verify_password(user.password, db_user["hashed_password"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
        
    access_token = create_access_token(
        data={"sub": db_user["username"]}, expires_delta=timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    return GeneralResponse(data={"access_token": access_token, "token_type": "bearer"}, message="Login successful")

@router.get("/me", response_model=GeneralResponse)
async def get_me(current_user: dict = Depends(get_current_user)):
    return GeneralResponse(data=current_user, message="Current user info retrieved")
