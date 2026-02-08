import os
import uvicorn
from dotenv import load_dotenv, find_dotenv

# 1. LOAD ENVIRONMENT VARIABLES (MUST BE FIRST)
# find_dotenv() searches for the .env file in parent directories automatically
load_dotenv(find_dotenv())

# --- DEBUG: Verify the key is loaded ---
if os.getenv("OPENROUTER_API_KEY"):
    print("✅ DEBUG: OpenRouter API Key detected.")
else:
    print("❌ DEBUG: OpenRouter API Key NOT found. Check your .env file.")
# --------------------------------------

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from api.routes import router as api_router

# 2. Initialize the App
app = FastAPI(
    title="ROOK AI-Brain",
    description="Consultant-grade AI marketing reasoning engine",
    version="0.1",
)

# 3. CORS Configuration (CRITICAL for Tauri/Frontend)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allows your frontend to communicate with this API
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 4. Include Routers
# Prefix ensures clean API structure: http://127.0.0.1:8000/api/...
app.include_router(api_router, prefix="/api")

# 5. Health Checks
@app.get("/")
def health_check():
    return {
        "status": "online",
        "engine": "ROOK AI-Brain",
        "docs": "/docs",
        "api_key_status": "Loaded" if os.getenv("OPENROUTER_API_KEY") else "Missing"
    }

# 6. Local Entry Point
if __name__ == "__main__":
    # Running uvicorn via this block allows for the reload flag to work properly
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)