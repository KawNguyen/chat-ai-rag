
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from src.routers.chat import router as chat_router


app = FastAPI(
    title="Laptop Advisor RAG API",
    description="Hệ thống chatbot tư vấn Laptop chuẩn chỉ của Lap24 sử dụng Vector DB (Qdrant).",
    version="2.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Hoặc chỉ định ["http://localhost:5174"] nếu muốn giới hạn
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

# Include chat router
app.include_router(chat_router)

@app.get("/")
async def root():
    return {"message": "Welcome to the Laptop Advisor RAG Chatbot API! Visit /docs for API documentation."}
