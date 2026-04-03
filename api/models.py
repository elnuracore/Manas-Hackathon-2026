from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List, Any
from datetime import datetime

# USER MODELS
class UserCreate(BaseModel):
    username: str
    email: EmailStr
    password: str

class UserLogin(BaseModel):
    username: str
    password: str

class UserResponse(BaseModel):
    id: int
    username: str
    email: str
    role: str
    created_at: datetime

# PERSON MODELS
class PersonBase(BaseModel):
    full_name: str
    birth_year: Optional[int] = None
    death_year: Optional[int] = None
    region: Optional[str] = None
    district: Optional[str] = None
    occupation: Optional[str] = None
    charge: Optional[str] = None
    arrest_date: Optional[str] = None
    sentence: Optional[str] = None
    sentence_date: Optional[str] = None
    rehabilitation_date: Optional[str] = None
    biography: Optional[str] = None
    source: Optional[str] = None
    photo_url: Optional[str] = None

class PersonCreate(PersonBase):
    pass

class PersonUpdate(PersonBase):
    full_name: Optional[str] = None

class PersonResponse(PersonBase):
    id: int
    status: str
    created_at: datetime

# COMMON RESPONSE MODEL
class GeneralResponse(BaseModel):
    data: Any = None
    message: str = ""
    success: bool = True

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"

# DOCUMENT MODELS
class DocumentResponse(BaseModel):
    id: int
    filename: str
    person_id: Optional[int] = None
    uploaded_at: datetime

# CHAT MODELS
class ChatRequest(BaseModel):
    question: str
    session_id: Optional[str] = None

class ChatResponseData(BaseModel):
    answer: str
    sources: List[str]
    session_id: str
