from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
from typing import Dict

from app.routes import router as game_router
from app.auth_routes import router as auth_router
from app.room_routes import router as room_router
from app.database import get_db
from app.auth import get_current_active_user

app = FastAPI(
        title="Langur Burja API",
        description="API for playing the traditional dice game",
        version="1.0.0"
        )

app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["*"]
        )

app.include_router(game_router, prefix="/api")
app.include_router(auth_router, prefix="/api/user")
app.include_router(room_router, prefix="/api/room")

# Debug endpoint to test auth
@app.get("/api/debug/me", response_model=Dict)
async def debug_get_current_user(current_user = Depends(get_current_active_user)):
    """Debug endpoint to test if authentication is working"""
    return {
        "message": "Authentication working!",
        "user_id": current_user.id,
        "username": current_user.username
    }

@app.get("/api/health")
async def health_check(db: Session = Depends(get_db)):
    """Check if the application and database connection are healthy."""
    try:
        db.execute("SELECT 1")
        return {"status": "healthy", "database": "connected"}
    except Exception as e:
        return {"status": "unhealthy", "database": str(e)}

app.mount("/", StaticFiles(directory="static", html=True), name="static")
