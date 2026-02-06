from fastapi import FastAPI
from api.routes import router

app = FastAPI(
    title="ROOK AI-Brain",
    description="Consultant-grade AI marketing reasoning engine",
    version="0.1",
)

app.include_router(router)


@app.get("/")
def health_check():
    return {"status": "ROOK AI-Brain running"}
