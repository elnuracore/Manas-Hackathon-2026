from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from .database import init_db

from .routers.auth import router as auth_router
from .routers.persons import router as persons_router
from .routers.documents import router as documents_router
from .routers.chat import router as chat_router
from .routers.search import router as search_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Call database init on startup
    await init_db()
    yield

app = FastAPI(title="Voice from the Archive", lifespan=lifespan)

# Include CORS for all origins (hackathon demo)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register all routers with prefix /api
app.include_router(auth_router, prefix="/api")
app.include_router(persons_router, prefix="/api")
app.include_router(documents_router, prefix="/api")
app.include_router(chat_router, prefix="/api")
app.include_router(search_router, prefix="/api")

# Add /api/health endpoint returning {"status": "ok"}
@app.get("/api/health")
async def health_check():
    return {"status": "ok"}

# Seed data endpoint
@app.post("/api/seed")
async def seed_data():
    # Only simplified. Logic implemented inside if needed
    import aiosqlite
    from .database import DATABASE_URL
    async with aiosqlite.connect(DATABASE_URL) as db:
        async with db.execute("SELECT COUNT(*) FROM persons") as c:
            count = (await c.fetchone())[0]
            if count == 0:
                await db.execute("INSERT INTO persons (full_name, birth_year, charge, status) VALUES ('Test Person 1', 1900, 'Article 58', 'verified')")
                await db.commit()
                return {"message": "Database seeded"}
    return {"message": "Database already populated"}

# --- README ---
# To run this standalone FastAPI app directly:
# pip install -r requirements.txt
# uvicorn api.main:app --reload --port 8080
