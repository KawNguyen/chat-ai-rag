from functools import lru_cache


@lru_cache(maxsize=1)
def get_compact_guidelines() -> str:
    """Load compact guidelines (tiết kiệm token)"""
    try:
        with open("guidelines/compact_rules.md", "r", encoding="utf-8") as file_handle:
            return file_handle.read()
    except FileNotFoundError:
        return "Không tìm thấy file guidelines compact."


def get_dynamic_few_shot_examples(gaming_query: bool, ai_query: bool, budget_vnd: int | None) -> str:
    """Generate dynamic few-shot examples (compact version)"""

    if ai_query:
        return """VÍ DỤ: Q: "Máy học AI dưới 30 triệu?" A: "Phù hợp! Máy này i7/RTX 4060/16GB - 25 triệu. Tốt cho PyTorch/TensorFlow."
"""

    if gaming_query:
        return """VÍ DỤ: Q: "Game AAA mượt?" A: "Đúng! Máy này i7/RTX 4060/16GB/1TB - 28 triệu. CS2 200+ FPS."
"""

    return """VÍ DỤ: Q: "Máy học tập dưới 10 triệu?" A: "OK! Máy này i5/Iris/8GB/512GB - 9 triệu."
"""


def build_advice_prompt(context_str: str, budget_context: str, guidelines: str, user_message: str, gaming_query: bool = False, ai_query: bool = False, budget_vnd: int | None = None) -> str:
    """Build optimized prompt với dynamic few-shot examples"""
    few_shot_examples = get_dynamic_few_shot_examples(gaming_query, ai_query, budget_vnd)

    return f"""Bạn là chuyên gia tư vấn Laptop của Lap24.

--- KHO HÀNG ---
{context_str}

--- RÀNG BUỘC NGÂN SÁCH ---
{budget_context}

--- CẨM NANG ĐỊNH HƯỚNG ---
{guidelines}

{few_shot_examples}

--- KHÁCH HÀNG HỎI ---
{user_message}

Trả lời bằng Tiếng Việt thân thiện, tư vấn máy PHẢI CÓ trong kho, kèm CPU/GPU/RAM/SSD/Giá/Link.
Tuân thủ các Rules: AI=NVIDIA GPU; game nặng=card rời, game nhẹ/eSports (TFT, LMHT)=onboard mạnh chấp nhận được; vượt budget max 2 triệu.
"""