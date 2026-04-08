from fastapi import FastAPI
from src.routers.chat import router as chat_router

app = FastAPI(
    title="Laptop Advisor RAG API",
    description="Hệ thống chatbot tư vấn Laptop chuẩn chỉ của CellphoneS sử dụng Vector DB (Qdrant).",
    version="2.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Include chat router
app.include_router(chat_router)

@app.get("/")
async def root():
    return {"message": "Welcome to the Laptop Advisor RAG Chatbot API! Visit /docs for API documentation."}
