import re

from src.services.laptop_matching import classify_gpu_type, get_nvidia_vram_score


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
    content_search = payload.get("content_search", "N/A")
    if len(content_search) > 500:
        content_search = content_search[:500].rstrip() + "..."
        
    gpu_info = payload.get('gpu', 'N/A')
    vram_score = get_nvidia_vram_score(payload)
    if vram_score > 0:
        gpu_info += f" (~{vram_score}GB VRAM)"
        
    return (
        f"- Tên máy: {payload.get('name', 'N/A')}\n"
        f"- Thế hệ: {cpu_generation}\n"
        f"- CPU: {payload.get('cpu', 'N/A')}\n"
        f"- GPU: {gpu_info}\n"
        f"- RAM: {payload.get('ram', 'N/A')}\n"
        f"- SSD: {payload.get('ssd', 'N/A')}\n"
        f"- Giá: {payload.get('price', 'N/A')}\n"
        f"- Link: {payload.get('link', 'N/A')}\n"
        f"- Đặc tả thêm: {content_search}"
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
        "gpu_type": classify_gpu_type(payload),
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