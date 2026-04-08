from qdrant_client import QdrantClient
import google.generativeai as genai
import re
from src.core.config import QDRANT_URL, QDRANT_API_KEY, GOOGLE_API_KEY

# Init Qdrant and Google GenAI
qdrant = QdrantClient(
    url=QDRANT_URL, 
    api_key=QDRANT_API_KEY
)
genai.configure(api_key=GOOGLE_API_KEY)

model = genai.GenerativeModel('models/gemini-3-flash-preview')
COLLECTION_NAME = "laptops"

def parse_price_to_vnd(price_text: str) -> int | None:
    if not price_text:
        return None

    digits = re.sub(r"[^\d]", "", str(price_text))
    if not digits:
        return None

    try:
        return int(digits)
    except ValueError:
        return None


def parse_budget_from_message(user_message: str) -> int | None:
    message = user_message.lower()

    budget_match = re.search(r"(\d+(?:[\.,]\d+)?)\s*(triệu|tr|trieu)", message)
    if budget_match:
        amount = float(budget_match.group(1).replace(",", "."))
        return int(amount * 1_000_000)

    explicit_vnd_match = re.search(r"(\d{7,12})\s*(vnd|đ|dong)?", message)
    if explicit_vnd_match:
        return int(explicit_vnd_match.group(1))

    return None


def format_vnd(amount: int) -> str:
    return f"{amount:,}".replace(",", ".") + "đ"


def filter_results_by_budget(search_results: list, budget_vnd: int | None, max_items: int = 4) -> list:
    if budget_vnd is None:
        return search_results[:max_items]

    within_budget = []
    slightly_over_budget = []

    for hit in search_results:
        payload = hit.payload
        product_price = parse_price_to_vnd(payload.get("price", ""))

        if product_price is None:
            continue

        if product_price <= budget_vnd:
            within_budget.append(hit)
        elif product_price <= budget_vnd + 1_000_000:
            slightly_over_budget.append(hit)

    selected = within_budget[:max_items]

    # Theo rule: được phép kèm tối đa 1 máy vượt budget không quá 1 triệu.
    if len(selected) < max_items and slightly_over_budget:
        selected.append(slightly_over_budget[0])

    return selected[:max_items]


def infer_cpu_generation(cpu_text: str) -> str:
    cpu_upper = cpu_text.upper()

    intel_gen_match = re.search(r'\b(\d{4,5})[A-Z]{0,2}\b', cpu_upper)
    if "INTEL" in cpu_upper:
        if "ULTRA" in cpu_upper:
            return "Intel Core Ultra"
        if intel_gen_match:
            generation_number = intel_gen_match.group(1)[:2]
            return f"Intel thế hệ {generation_number}"
        return "Intel Core"

    amd_gen_match = re.search(r'\b(\d{4,5})[A-Z]{0,2}\b', cpu_upper)
    if "RYZEN" in cpu_upper:
        if amd_gen_match:
            series_prefix = amd_gen_match.group(1)[0]
            return f"AMD Ryzen {series_prefix}000 series"
        return "AMD Ryzen"

    if any(keyword in cpu_upper for keyword in ["M1", "M2", "M3", "M4"]):
        return "Apple Silicon"

    return "Chưa xác định"


def build_config_summary(payload: dict) -> str:
    cpu_generation = infer_cpu_generation(payload.get("cpu", ""))
    return (
        f"- Tên máy: {payload.get('name', 'N/A')}\n"
        f"- Thế hệ: {cpu_generation}\n"
        f"- CPU: {payload.get('cpu', 'N/A')}\n"
        f"- GPU: {payload.get('gpu', 'N/A')}\n"
        f"- RAM: {payload.get('ram', 'N/A')}\n"
        f"- SSD: {payload.get('ssd', 'N/A')}\n"
        f"- Giá: {payload.get('price', 'N/A')}\n"
        f"- Link: {payload.get('link', 'N/A')}\n"
        f"- Đặc tả thêm: {payload.get('content_search', 'N/A')}"
    )


def extract_spec_from_content(
    content_search: str,
    label: str,
    stop_markers: list[str] | None = None,
    allow_anywhere: bool = False,
) -> str:
    if not content_search:
        return "N/A"

    stop_markers = stop_markers or []
    label_lower = label.lower()

    for raw_line in content_search.splitlines():
        line = raw_line.strip()
        if not line:
            continue

        line_lower = line.lower()
        if allow_anywhere:
            label_index = line_lower.find(label_lower)
            if label_index == -1:
                continue
            value = line[label_index + len(label):].lstrip(":").strip()
        else:
            if not line_lower.startswith(f"{label_lower}:"):
                continue
            value = line.split(":", 1)[1].strip()

        for stop_marker in stop_markers:
            stop_index = value.lower().find(stop_marker.lower())
            if stop_index != -1:
                value = value[:stop_index].strip()

        value = value.rstrip(".").strip()
        if value:
            return value
    return "N/A"


def build_recommendation(payload: dict, rank: int) -> dict:
    content_search = payload.get("content_search", "")
    ram_value = payload.get("ram") or extract_spec_from_content(
        content_search,
        "Dung lượng RAM",
        ["Khả năng nâng cấp RAM"]
    )
    ssd_value = payload.get("ssd") or extract_spec_from_content(
        content_search,
        "Dung lượng Ổ cứng SSD",
        ["Khả năng nâng cấp SSD"]
    )
    usage_value = payload.get("usage") or extract_spec_from_content(content_search, "Nhu cầu phù hợp")
    screen_value = payload.get("screen") or extract_spec_from_content(content_search, "Màn hình")
    ram_upgrade_value = payload.get("ram_upgrade") or extract_spec_from_content(
        content_search,
        "Khả năng nâng cấp RAM",
        allow_anywhere=True,
    )
    ssd_upgrade_value = payload.get("ssd_upgrade") or extract_spec_from_content(
        content_search,
        "Khả năng nâng cấp SSD",
        allow_anywhere=True,
    )

    return {
        "rank": rank,
        "name": payload.get("name", "N/A"),
        "brand": payload.get("brand", "N/A"),
        "generation": infer_cpu_generation(payload.get("cpu", "")),
        "cpu": payload.get("cpu", "N/A"),
        "gpu": payload.get("gpu", "N/A"),
        "ram": ram_value,
        "ssd": ssd_value,
        "price": payload.get("price", "N/A"),
        "link": payload.get("link", "N/A"),
        "usage": usage_value,
        "screen": screen_value,
        "content_search": content_search or "N/A",
        "upgrade": {
            "ram": ram_upgrade_value,
            "ssd": ssd_upgrade_value,
        },
    }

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

def advise_laptop(user_message: str) -> dict:
    print("\nĐang xử lý câu hỏi của khách hàng...")
    budget_vnd = parse_budget_from_message(user_message)
    
    # 1. Send user message to embedding model to get query vector
    query_vector = get_embedding(user_message)
    
    # 2. Search for semantically similar laptops in Qdrant.
    # Dùng limit lớn hơn để có đủ ứng viên trước khi lọc theo ngân sách.
    search_response = qdrant.query_points(
        collection_name=COLLECTION_NAME,
        query=query_vector,
        limit=16
    )
    raw_search_results = search_response.points
    search_results = filter_results_by_budget(raw_search_results, budget_vnd, max_items=4)
    
    if not search_results:
        if budget_vnd is not None:
            return {
                "summary": f"Hiện chưa có mẫu phù hợp ngân sách {format_vnd(budget_vnd)} (cho phép vượt tối đa 1.000.000đ).",
                "recommendations": [],
                "assistant_message": f"Hiện tại kho hàng chưa có mẫu phù hợp trong mức {format_vnd(budget_vnd)} hoặc chỉ vượt không quá 1.000.000đ.",
            }

        return {
            "summary": "Xin lỗi, hiện tại kho hàng không có sản phẩm nào phù hợp với bạn.",
            "recommendations": [],
            "assistant_message": "Xin lỗi, hiện tại kho hàng không có sản phẩm nào phù hợp với bạn.",
        }

    # 3. create context string from search results to feed into AI prompt
    context_str = ""
    recommendations = []
    for idx, hit in enumerate(search_results):
        payload = hit.payload
        recommendations.append(build_recommendation(payload, idx + 1))
        context_str += f"[{idx+1}]\n{build_config_summary(payload)}\n\n"

    # 4. Use case guidelines for laptop recommendation
    guidelines = get_guidelines()
    budget_context = (
        f"Ngân sách khách hàng: {format_vnd(budget_vnd)}. Chỉ tư vấn máy <= ngân sách; được phép tối đa 1 máy vượt ngân sách nhưng không quá 1.000.000đ."
        if budget_vnd is not None
        else "Khách hàng chưa nêu ngân sách cụ thể."
    )
    
    # 5. Create prompt for AI to generate advice
    prompt = f"""
Bạn là chuyên gia tư vấn Laptop xuất sắc của cửa hàng Lap24.
Dưới đây là một số dòng máy hiện có trong kho hàng KHỚP NHẤT với nhu cầu của khách:
--- KHO HÀNG ---
{context_str}

--- RÀNG BUỘC NGÂN SÁCH ---
{budget_context}

--- CẨM NANG NGHIỆP VỤ ---
{guidelines}

--- HƯỚNG DẪN TRẢ LỜI ---
1. Lắng nghe nhu cầu của khách hàng để chọn ra 1-2 mẫu máy PHÙ HỢP NHẤT trong danh sách Kho hàng trên. KHÔNG bịa ra máy khác ngoài kho hàng.
2. TUYỆT ĐỐI TUÂN THỦ các nguyên tắc (Rules) trong Cẩm nang. Nêu rõ lý do (Ví dụ: "Vì bạn học AI nên mình chọn máy có GPU RTX 4060 trở lên..."). Bạn KHÔNG được đề cập đến các từ khóa như "Tier 1", "Tier 2", "Tier 3", "Tier 4" hay "Nhóm Cao cấp", "Nhóm Tầm trung" trong câu trả lời. Hãy trả lời trực tiếp vào trọng tâm cấu hình phần cứng (ví dụ: "với game này/nhu cầu này bạn cần card đồ họa từ RTX 4050 trở lên").
3. Bắt buộc phải trình bày rõ ràng cho khách hàng theo format dễ đọc, gồm: Tên máy, Thế hệ, CPU, GPU, RAM, SSD, Giá tiền, Link tham khảo.
4. Bắt buộc phải chèn lời khuyên Nâng cấp, dựa theo dữ liệu SSD/RAM từ kho.
5. Khi nói về thế hệ, phải viết rõ số thế hệ hoặc series cụ thể để khách nắm ngay, ví dụ: "Intel thế hệ 13", "Intel Core Ultra", "AMD Ryzen 7000 series".
6. Mở đầu câu trả lời bằng mục "Tóm tắt cấu hình" hoặc "Gợi ý phù hợp nhất", sau đó liệt kê từng máy theo gạch đầu dòng.
7. Phản hồi thân thiện, nhiệt tình, dễ hiểu. Ưu tiên dùng gạch đầu dòng, không viết thành đoạn quá dài.
8. Nếu khách có ngân sách, không gợi ý máy vượt ngân sách quá 1.000.000đ. Chỉ được phép có tối đa 1 máy vượt ngân sách trong biên độ 1.000.000đ.

--- KHÁCH HÀNG HỎI ---
{user_message}
"""
    
    # 6. Send prompt to Gemini to generate advice   
    print("AI đang suy nghĩ tư vấn...")
    response = model.generate_content(prompt)
    return {
        "summary": (
            f"Gợi ý máy phù hợp theo nhu cầu và ngân sách {format_vnd(budget_vnd)}."
            if budget_vnd is not None
            else "Gợi ý các mẫu laptop phù hợp nhất dựa trên nhu cầu của khách hàng."
        ),
        "recommendations": recommendations,
        "assistant_message": response.text,
    }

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