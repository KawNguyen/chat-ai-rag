from qdrant_client import QdrantClient
import google.generativeai as genai
from src.core.config import QDRANT_URL, QDRANT_API_KEY, GOOGLE_API_KEY

# Init Qdrant and Google GenAI
qdrant = QdrantClient(
    url=QDRANT_URL, 
    api_key=QDRANT_API_KEY
)
genai.configure(api_key=GOOGLE_API_KEY)

model = genai.GenerativeModel('models/gemini-3-flash-preview')
COLLECTION_NAME = "laptops"

def get_embedding(text: str) -> list[float]:
    result = genai.embed_content(
        model="models/gemini-embedding-001",
        content=text,
        task_type="retrieval_query",
        output_dimensionality=768,
    )
    return result['embedding']

def get_guidelines() -> str:
    try:
        with open("guidelines/hardware_benchmark.md", "r", encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        return "Không tìm thấy file guidelines."

def advise_laptop(user_message: str) -> str:
    print("\nĐang xử lý câu hỏi của khách hàng...")
    
    # 1. Send user message to embedding model to get query vector
    query_vector = get_embedding(user_message)
    
    # 2. Search for semantically similar laptops in Qdrant to get the top 4 most suitable ones
    search_response = qdrant.query_points(
        collection_name=COLLECTION_NAME,
        query=query_vector,
        limit=4
    )
    search_results = search_response.points
    
    if not search_results:
        return "Xin lỗi, hiện tại kho hàng không có sản phẩm nào phù hợp với bạn."

    # 3. create context string from search results to feed into AI prompt
    context_str = ""
    for idx, hit in enumerate(search_results):
        payload = hit.payload
        context_str += f"[{idx+1}] Tên: {payload['name']}\n"
        context_str += f"    - Giá: {payload['price']}\n"
        context_str += f"    - Cấu hình: CPU {payload['cpu']}, GPU {payload['gpu']}\n"
        context_str += f"    - Link: {payload['link']}\n"
        context_str += f"    - Đặc tả thêm: {payload['content_search']}\n\n"

    # 4. Use case guidelines for laptop recommendation
    guidelines = get_guidelines()
    
    # 5. Create prompt for AI to generate advice
    prompt = f"""
Bạn là chuyên gia tư vấn Laptop xuất sắc của cửa hàng Lap24.
Dưới đây là một số dòng máy hiện có trong kho hàng KHỚP NHẤT với nhu cầu của khách:
--- KHO HÀNG ---
{context_str}

--- CẨM NANG NGHIỆP VỤ ---
{guidelines}

--- HƯỚNG DẪN TRẢ LỜI ---
1. Lắng nghe nhu cầu của khách hàng để chọn ra 1-2 mẫu máy PHÙ HỢP NHẤT trong danh sách Kho hàng trên. KHÔNG bịa ra máy khác ngoài kho hàng.
2. TUYỆT ĐỐI TUÂN THỦ các nguyên tắc (Rules) trong Cẩm nang. Nêu rõ lý do (Ví dụ: "Vì bạn học AI nên mình chọn máy có GPU RTX 4060 trở lên..."). Bạn KHÔNG được đề cập đến các từ khóa như "Tier 1", "Tier 2", "Tier 3", "Tier 4" hay "Nhóm Cao cấp", "Nhóm Tầm trung" trong câu trả lời. Hãy trả lời trực tiếp vào trọng tâm cấu hình phần cứng (ví dụ: "với game này/nhu cầu này bạn cần card đồ họa từ RTX 4050 trở lên").
3. Bắt buộc phải chèn tên máy, giá tiền và lời khuyên Nâng cấp (Dựa theo Dữ liệu SSD/RAM từ kho).
4. Phản hồi thân thiện, nhiệt tình, dễ hiểu.

--- KHÁCH HÀNG HỎI ---
{user_message}
"""
    
    # 6. Send prompt to Gemini to generate advice   
    print("AI đang suy nghĩ tư vấn...")
    response = model.generate_content(prompt)
    return response.text

if __name__ == "__main__":
    print("CHATBOT TƯ VẤN LAPTOP - LAP24")
    print("Gõ 'quit' để thoát.\n")
    while True:
        user_input = input("Khách: ")
        if user_input.lower() in ['quit', 'exit']:
            break
        reply = advise_laptop(user_input)
        print(f"\nSale Bot:\n{reply}\n")
        print("-" * 50)