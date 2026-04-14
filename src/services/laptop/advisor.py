from qdrant_client import QdrantClient

from src.core.config import QDRANT_API_KEY, QDRANT_URL
from src.services.laptop.ai import generate_advice, get_embedding
from src.services.laptop.matching import (
    filter_results_for_query,
    format_vnd,
    is_gaming_query,
    is_ai_training_query,
    parse_budget_from_message,
)
from src.services.laptop.prompts import build_advice_prompt, get_compact_guidelines
from src.services.laptop.recommendation import build_config_summary

qdrant = QdrantClient(url=QDRANT_URL, api_key=QDRANT_API_KEY)
COLLECTION_NAME = "laptops"

def advise_laptop(user_message: str) -> dict:
    print("\n" + "="*60)
    print("📝 Processing user query...")
    print(f"Query: {user_message[:100]}...")
    print("="*60)

    budget_vnd = parse_budget_from_message(user_message)
    gaming_query = is_gaming_query(user_message)
    ai_query = is_ai_training_query(user_message)

    print(f"✓ Budget: {budget_vnd} VND")
    print(f"✓ Gaming: {gaming_query}, AI: {ai_query}")

    # 1. Send user message to embedding model to get query vector
    print("\n🔍 Getting embedding...")
    try:
        query_vector = get_embedding(user_message)
        print(f"✓ Embedding OK (dims: {len(query_vector)})")
    except Exception as e:
        print(f"❌ Embedding error: {e}")
        return {"assistant_message": f"Lỗi embedding: {str(e)}"}

    # 2. Search for semantically similar laptops in Qdrant.
    print("\n🔎 Searching Qdrant...")
    try:
        search_limit = 32 if (gaming_query or ai_query) else 16
        search_response = qdrant.query_points(
            collection_name=COLLECTION_NAME,
            query=query_vector,
            limit=search_limit
        )
        raw_search_results = search_response.points
        print(f"✓ Found {len(raw_search_results)} raw results")

        search_results = filter_results_for_query(raw_search_results, user_message, budget_vnd, max_items=4)
        print(f"✓ Filtered to {len(search_results)} results")
    except Exception as e:
        print(f"❌ Qdrant error: {e}")
        return {"assistant_message": f"Lỗi kết nối database: {str(e)}"}

    if not search_results:
        print("❌ No results found after filtering")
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

    # 3. Build short, compact response for AI/ML queries
    if ai_query:
        # Lấy tối đa 2 mẫu đầu tiên
        short_lines = []
        for idx, hit in enumerate(search_results[:2]):
            payload = hit.payload
            config = build_config_summary(payload)
            short_lines.append(f"{idx+1}. {config}")
        short_response = (
            "Lap24 tư vấn laptop AI/ML tầm 60 triệu:\n\n"
            "Ưu tiên GPU NVIDIA VRAM lớn, nhiều nhân CUDA. Hai lựa chọn tốt nhất hiện có:\n\n"
            + "\n".join(short_lines)
        )
        return {"assistant_message": short_response}

    # 4. (Giữ nguyên cho các nhu cầu khác)
    print("\n📋 Building context...")
    context_str = ""
    for idx, hit in enumerate(search_results):
        payload = hit.payload
        config = build_config_summary(payload)
        context_str += f"{idx+1}. {config}\n"
    print(f"✓ Context ready ({len(context_str)} chars)")

    # 5. Load guidelines
    print("\n📖 Loading guidelines...")
    guidelines = get_compact_guidelines()
    budget_context = (
        f"Ngân sách khách hàng: {format_vnd(budget_vnd)}. Tư vấn máy sát ngân sách nhất, max vượt 2,000,000đ."
        if budget_vnd is not None
        else "Khách hàng chưa nêu ngân sách cụ thể."
    )
    print(f"✓ Guidelines ready ({len(guidelines)} chars)")

    # 6. Build optimized prompt
    print("\n🎯 Building prompt...")
    prompt = build_advice_prompt(
        context_str,
        budget_context,
        guidelines,
        user_message,
        gaming_query=gaming_query,
        ai_query=ai_query,
        budget_vnd=budget_vnd
    )
    print(f"✓ Prompt ready ({len(prompt)} chars)")

    # 7. Send prompt to Gemini to generate advice
    print("\n⏳ Calling Gemini API...")
    advice_text = generate_advice(prompt)
    print(f"✓ Response received ({len(advice_text)} chars)")

    print("\n" + "="*60)
    print("✅ DONE\n")

    return {
        "assistant_message": advice_text,
    }
