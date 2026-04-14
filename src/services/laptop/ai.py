import google.generativeai as genai

from src.core.config import GOOGLE_API_KEY

genai.configure(api_key=GOOGLE_API_KEY)
MODEL = genai.GenerativeModel("models/gemini-3-flash-preview")

# System role định nghĩa rõ ràng
SYSTEM_ROLE = """Bạn là AI Sales Experts của cửa hàng Lap24.
NGUYÊN TẮC TƯ VẤN (BẮT BUỘC):
1. Chỉ tư vấn máy TRONG KHO - không bịa cấu hình
2. Mỗi máy phải kèm: CPU, GPU, RAM, SSD, Giá, Link
3. AI/ML PHẢI GPU NVIDIA (RTX 3050+) - KHÔNG Iris/AMD
4. Game nặng/AAA/FPS cao PHẢI card rời; game nhẹ/eSports như TFT/LMHT có thể onboard mạnh
5. Vượt ngân sách tối đa 2,000,000đ
6. Nếu nhu cầu mâu thuẫn (mỏng nhẹ + game nặng) → giải thích trực tiếp

Tone: Thân thiện, chuyên nghiệp, ngắn gọn."""


def get_embedding(text: str) -> list[float]:
    result = genai.embed_content(
        model="models/gemini-embedding-001",
        content=text,
        task_type="retrieval_query",
        output_dimensionality=768,
    )
    return result["embedding"]


def validate_advice_response(response_text: str) -> tuple[bool, str]:
    """Kiểm tra response có chất lượng tối thiểu không"""
    if not response_text or len(response_text) < 50:
        return False, "Response quá ngắn hoặc trống"

    # Check available specs: CPU, GPU, RAM, SSD, Giá
    spec_keywords = ["CPU", "GPU", "RAM", "SSD", "Giá"]
    found_specs = [kw for kw in spec_keywords if kw.lower() in response_text.lower()]

    if len(found_specs) < 2:
        return False, f"Thiếu cấu hình (chỉ có: {', '.join(found_specs)})"

    # Check placeholders (placeholder format [Tên], [Giá])
    if "[Tên" in response_text or "[Giá" in response_text or "[Link" in response_text:
        return False, "Response chứa placeholder chưa được thay thế"

    return True, "OK"


def generate_advice(prompt: str) -> str:
    """Generate advice - tối ưu token capacity"""
    try:
        print("  Calling Gemini API with max_output_tokens=2500...")

        response = MODEL.generate_content(
            [SYSTEM_ROLE + "\n\n" + prompt],
            generation_config=genai.types.GenerationConfig(
                temperature=0.5,
                top_p=0.9,
                max_output_tokens=2500,
            ),
        )

        advice_text = response.text

        # Log finish reason
        if response.candidates:
            finish_reason = response.candidates[0].finish_reason
            print(f"  ✓ Finish reason: {finish_reason}")
            if finish_reason == "MAX_TOKENS":
                print(f"  ⚠️ WARNING: Response hit MAX_TOKENS limit!")

        print(f"  ✓ Response length: {len(advice_text)} chars")

        # Validate response
        is_valid, error_msg = validate_advice_response(advice_text)
        if not is_valid:
            print(f"  ⚠️ Validation: {error_msg}")

        return advice_text

    except Exception as e:
        print(f"  ❌ ERROR: {type(e).__name__}: {str(e)}")
        import traceback
        traceback.print_exc()
        return f"Xin lỗi, hệ thống gặp lỗi: {type(e).__name__}"