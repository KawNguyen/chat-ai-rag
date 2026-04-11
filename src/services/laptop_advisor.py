from qdrant_client import QdrantClient

from src.core.config import QDRANT_API_KEY, QDRANT_URL
from src.services.laptop_ai import generate_advice, get_embedding
from src.services.laptop_matching import (
    filter_results_for_query,
    format_vnd,
    is_gaming_query,
    is_ai_training_query,
    parse_budget_from_message,
)
from src.services.laptop_prompts import build_advice_prompt, get_guidelines, get_response_instructions
from src.services.laptop_recommendation import build_config_summary

qdrant = QdrantClient(url=QDRANT_URL, api_key=QDRANT_API_KEY)
COLLECTION_NAME = "laptops"

def advise_laptop(user_message: str) -> dict:
    print("\nĐang xử lý câu hỏi của khách hàng...")
    budget_vnd = parse_budget_from_message(user_message)
    gaming_query = is_gaming_query(user_message)
    ai_query = is_ai_training_query(user_message)
    
    # 1. Send user message to embedding model to get query vector
    query_vector = get_embedding(user_message)
    
    # 2. Search for semantically similar laptops in Qdrant.
    # Dùng limit lớn hơn đẻ đủ ứng viên trước khi lọc theo Cấu hình/Ngân sách.
    search_limit = 32 if (gaming_query or ai_query) else 16
    search_response = qdrant.query_points(
        collection_name=COLLECTION_NAME,
        query=query_vector,
        limit=search_limit
    )
    raw_search_results = search_response.points
    search_results = filter_results_for_query(raw_search_results, user_message, budget_vnd, max_items=4)
    
    if not search_results:
        if ai_query:
            return {
                "assistant_message": "Để học và training AI mượt mà, bạn cần laptop trang bị Card đồ hoạ NVIDIA RTX (có lõi CUDA). Rất tiếc hiện tại kho hàng chưa có mẫu phù hợp trong ngân sách này, bạn thử tăng ngân sách hoặc nhắn Lap24 hỗ trợ thêm nhé.",
            }
        
        if gaming_query:
            return {
                "assistant_message": "Nhu cầu này cần laptop có card đồ hoạ rời, nhưng trong kết quả hiện tại chưa có mẫu phù hợp. Bạn nên ưu tiên RTX 4050 trở lên nếu muốn chơi CS2 ổn định trên 200 FPS ở thiết lập hợp lý.",
            }

        if budget_vnd is not None:
            return {
                "assistant_message": f"Hiện tại kho hàng chưa có mẫu phù hợp trong mức {format_vnd(budget_vnd)} hoặc chỉ vượt không quá 2.000.000đ.",
            }

        return {
            "assistant_message": "Xin lỗi, hiện tại kho hàng không có sản phẩm nào phù hợp với bạn.",
        }

    # 3. create context string from search results to feed into AI prompt
    context_str = ""
    for idx, hit in enumerate(search_results):
        payload = hit.payload
        context_str += f"[{idx+1}]\n{build_config_summary(payload)}\n\n"

    guidelines = get_guidelines()
    response_instructions = get_response_instructions()
    budget_context = (
        f"Ngân sách khách hàng: {format_vnd(budget_vnd)}. Hãy tư vấn các máy sát với ngân sách nhất (tối đa bằng hoặc thấp hơn chút ít), và có thể giới thiệu máy vượt nhưng không được vượt quá 2.000.000đ."
        if budget_vnd is not None
        else "Khách hàng chưa nêu ngân sách cụ thể."
    )
    
    prompt = build_advice_prompt(context_str, budget_context, guidelines, response_instructions, user_message)
    
    # 6. Send prompt to Gemini to generate advice   
    print("AI đang suy nghĩ tư vấn...")
    advice_text = generate_advice(prompt)
    return {
        "assistant_message": advice_text,
    }
