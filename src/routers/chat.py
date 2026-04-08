from fastapi import APIRouter, HTTPException
from src.schemas.chat import QueryRequest, QueryResponse
from src.services.laptop_advisor import advise_laptop

router = APIRouter(prefix="/chat", tags=["Chat"])

@router.post("/", response_model=QueryResponse)
async def chat_endpoint(request: QueryRequest):
    if not request.query.strip():
        raise HTTPException(status_code=400, detail="Câu hỏi không được để trống.")
    
    try:
        # Function advise_laptop returns a structured payload for frontend rendering
        response_data = advise_laptop(request.query)
        return QueryResponse(**response_data)
    except ValueError as ve:
        raise HTTPException(status_code=500, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
