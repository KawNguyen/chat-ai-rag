import re

GAMING_QUERY_KEYWORDS = (
    "chơi game",
    "choi game",
    "gaming",
    "game",
    "cs2",
    "csgo",
    "valorant",
    "lol",
    "liên minh",
    "lien minh",
    "dota",
    "pubg",
    "fps",
)

LIGHT_GAMING_KEYWORDS = (
    "tft",
    "teamfight tactics",
    "dtcl",
    "đấu trường chân lý",
    "dau truong chan ly",
    "liên minh huyền thoại",
    "lien minh huyen thoai",
    "lmht",
)
AI_TRAINING_KEYWORDS = (
    "machine learning",
    "deep learning",
    "train model",
    "training",
)
DEDICATED_GPU_KEYWORDS = (
    "RTX",
    "GTX",
    "GEFORCE",
    "RADEON RX",
    "RADEON PRO",
    "ARC A",
    "ARC B",
)

INTEGRATED_GPU_KEYWORDS = (
    "IRIS XE",
    "INTEL UHD",
    "INTEL GRAPHICS",
    "RADEON GRAPHICS",
    "VEGA",
    "660M",
    "680M",
    "780M",
    "UHD GRAPHICS",
)


def normalize_text(value: str) -> str:
    return value.upper().replace("Đ", "D")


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

    budget_match = re.search(r"(?<!\w)(\d+(?:[\.,]\d+)?)\s*(triệu|trieu|tr)\b", message)
    if budget_match:
        amount = float(budget_match.group(1).replace(",", "."))
        return int(amount * 1_000_000)

    explicit_vnd_match = re.search(r"(\d{7,12})\s*(vnd|đ|dong)?", message)
    if explicit_vnd_match:
        return int(explicit_vnd_match.group(1))

    return None


def is_gaming_query(user_message: str) -> bool:
    message = user_message.lower()
    return any(keyword in message for keyword in GAMING_QUERY_KEYWORDS)


def is_light_gaming_query(user_message: str) -> bool:
    message = user_message.lower()
    return any(keyword in message for keyword in LIGHT_GAMING_KEYWORDS)


def is_ai_training_query(user_message: str) -> bool:
    message = user_message.lower()
    if any(keyword in message for keyword in AI_TRAINING_KEYWORDS):
        return True
    # Bắt riêng cụm "làm AI", "học AI", "train AI", "training AI"
    if re.search(r"\b(train|training|làm|lam|học|hoc|cho)\s+ai\b", message):
        return True
    return False


def get_nvidia_vram_score(payload: dict) -> int:
    gpu = payload.get("gpu", "").upper()
    if "5090" in gpu or "4090" in gpu or "3090" in gpu: return 24
    if "5080" in gpu or "4080" in gpu or "3080" in gpu: return 16
    if "A5000" in gpu or "A4000" in gpu: return 16
    if "5070" in gpu or "4070" in gpu or "3070" in gpu: return 8
    if "4060" in gpu or "3060" in gpu: return 8
    if "4050" in gpu: return 6
    if "3050" in gpu: return 4
    if "1650" in gpu or "GTX" in gpu: return 4
    if "RTX" in gpu: return 4 # Dự phòng
    return 0


def get_gpu_text(payload: dict) -> str:
    return normalize_text(f"{payload.get('gpu', '')} {payload.get('content_search', '')}")


def classify_gpu_type(payload: dict) -> str:
    gpu_text = get_gpu_text(payload)

    if any(keyword in gpu_text for keyword in DEDICATED_GPU_KEYWORDS):
        return "card rời"

    if any(keyword in gpu_text for keyword in INTEGRATED_GPU_KEYWORDS):
        return "card onboard"

    if re.search(r"\bRX\s?\d{4}[A-Z]?\b", gpu_text):
        return "card rời"

    if re.search(r"\bRADEON\s+PRO\b", gpu_text):
        return "card rời"

    return "chưa xác định"


def has_dedicated_gpu(payload: dict) -> bool:
    gpu_text = get_gpu_text(payload)

    if any(keyword in gpu_text for keyword in DEDICATED_GPU_KEYWORDS):
        return True

    if any(keyword in gpu_text for keyword in INTEGRATED_GPU_KEYWORDS):
        return False

    if re.search(r"\bRX\s?\d{4}[A-Z]?\b", gpu_text):
        return True

    if re.search(r"\bRADEON\s+PRO\b", gpu_text):
        return True

    return False


def format_vnd(amount: int) -> str:
    return f"{amount:,}".replace(",", ".") + "đ"


def filter_results_by_budget(search_results: list, budget_vnd: int | None, max_items: int = 4) -> list:
    if budget_vnd is None:
        return search_results[:max_items]

    within_budget = []
    slightly_over_budget = []

    # Mức giá dưới: Không nên dưới quá rẻ so với budget (ví dụ thấp hơn 10%-15% hoặc 5 triệu)
    margin_down = max(int(budget_vnd * 0.15), 5_000_000)
    min_price = max(0, budget_vnd - margin_down)

    for hit in search_results:
        payload = hit.payload
        product_price = parse_price_to_vnd(payload.get("price", ""))

        if product_price is None:
            continue

        # Ưu tiên các máy từ min_price tới budget_vnd
        if min_price <= product_price <= budget_vnd:
            within_budget.append(hit)
        # Cho phép vượt ngân sách không quá 2 triệu
        elif budget_vnd < product_price <= budget_vnd + 2_000_000:
            slightly_over_budget.append(hit)

    # Nếu vẫn thiếu kết quả, có thể nới lỏng mức giá dưới
    if len(within_budget) == 0:
        for hit in search_results:
            product_price = parse_price_to_vnd(hit.payload.get("price", ""))
            if product_price is not None and product_price < min_price:
                within_budget.append(hit)

    # Ưu tiên sắp xếp within_budget theo giá giảm dần (những máy sát giá budget nhất xếp trước)
    within_budget.sort(key=lambda hit: parse_price_to_vnd(hit.payload.get("price", "")), reverse=True)

    selected = within_budget[:max_items]

    # Nếu vẫn chưa đủ max_items thì lấy các máy vượt không quá 2 triệu vào
    if len(selected) < max_items and slightly_over_budget:
        # Sort hơi lố ngân sách theo giá tăng dần (để lấy rẻ nhất trong đám lố trước)
        slightly_over_budget.sort(key=lambda hit: parse_price_to_vnd(hit.payload.get("price", "")))
        for over_hit in slightly_over_budget:
            if len(selected) >= max_items:
                break
            selected.append(over_hit)

    return selected[:max_items]


def extract_brand_from_message(user_message: str) -> str | None:
    """extract brand from user message (Lenovo, ASUS, MSI, Dell, HP, etc)"""
    brands = ["lenovo", "asus", "msi", "dell", "hp", "acer", "gigabyte", "razer", "alienware", "macbook", "apple"]
    message_lower = user_message.lower()
    for brand in brands:
        if brand in message_lower:
            return brand.upper()
    return None


def filter_results_for_query(search_results: list, user_message: str, budget_vnd: int | None, max_items: int = 4) -> list:
    # 1. Filter theo brand nếu user yêu cầu
    try:
        requested_brand = extract_brand_from_message(user_message)
        if requested_brand:
            brand_filtered = [hit for hit in search_results
                             if requested_brand in (hit.payload.get("brand") or "").upper()]
            if brand_filtered:
                search_results = brand_filtered
                print(f"✓ Filtered by brand: {requested_brand} ({len(brand_filtered)} results)")
            else:
                print(f"⚠️ Brand '{requested_brand}' not found, using all results")
    except Exception as e:
        print(f"⚠️ Brand filter error: {e}, continuing...")

    if is_ai_training_query(user_message):
        # Filter NVIDIA (VRAM > 0)
        nvidia_results = [hit for hit in search_results if get_nvidia_vram_score(hit.payload) > 0]
        # Filter by budget and sort by VRAM score (descending)
        filtered = filter_results_by_budget(nvidia_results, budget_vnd, max_items=10)
        # Sort by VRAM score (descending)
        filtered.sort(key=lambda hit: get_nvidia_vram_score(hit.payload), reverse=True)
        return filtered[:max_items]

    filtered_results = filter_results_by_budget(search_results, budget_vnd, max_items=max_items)

    if is_gaming_query(user_message) and not is_light_gaming_query(user_message):
        gaming_results = [hit for hit in filtered_results if has_dedicated_gpu(hit.payload)]
        if gaming_results:
            return gaming_results[:max_items]

    return filtered_results