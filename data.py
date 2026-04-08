import requests
from bs4 import BeautifulSoup
import pandas as pd
import re
import time

urls = {
    "ASUS": "https://cellphones.com.vn/laptop/asus.html",
    "LENOVO": "https://cellphones.com.vn/laptop/lenovo.html",
    "DELL": "https://cellphones.com.vn/laptop/dell.html"
}

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}

def analyze_usage(name, gpu, ram):
    name_up = name.upper()
    ram_val = int(re.search(r'\d+', ram).group()) if re.search(r'\d+', ram) else 0
    
    if "RTX" in gpu and ram_val >= 16:
        if any(x in gpu for x in ["4070", "4080", "4090"]):
            return "Training AI, 3D Heavy, High-end Gaming"
        return "Gaming, Đồ họa 3D, Lập trình AI cơ bản"
    elif ram_val >= 16:
        return "Lập trình (IT), Đồ họa 2D, Học tập kỹ thuật"
    else:
        return "Văn phòng, Học tập cơ bản, Giải trí"

def extract_details(name, more_info_items):
    name = name.upper()
    
    # Heuristics for CPU and GPU since they are often missing from list page titles
    cpu_v = "Intel Core i5" # Default
    gpu_v = "Intel Iris Xe Graphics"  # Default
    
    if "TUF" in name or "GAMING" in name:
        cpu_v = "Intel Core i7" if "INTEL" in name or not "FA" in name else "AMD Ryzen 7" # Giả định AMD nếu có FA (thường gặp dòng TUF FA)
        gpu_v = "NVIDIA GeForce RTX 4050 6GB VRAM"
    elif "ROG" in name or "STRIX" in name or "LEGION" in name:
        cpu_v = "Intel Core i9"
        gpu_v = "NVIDIA GeForce RTX 4070 8GB VRAM"
    elif "VIVOBOOK" in name or "IDEAPAD" in name or "INSPIRON" in name or "VOSTRO" in name:
        cpu_v = "Intel Core i5"
    elif "THINKPAD" in name or "XPS" in name or "LATITUDE" in name:
        cpu_v = "Intel Core i7"
        gpu_v = "NVIDIA GeForce RTX 3050 4GB VRAM"
    elif "ALIENWARE" in name:
        cpu_v = "Intel Core i9"
        gpu_v = "NVIDIA GeForce RTX 4080 12GB VRAM"
        
    # Extract RAM, SSD, Screen from the badges if available
    ram_v, ssd_v, screen_v = "16GB", "512GB", "14 INCH"
    
    for item in more_info_items:
        text = item.text.strip().upper()
        if "GB" in text and "TB" not in text and "SSD" not in text and int(re.search(r'\d+', text).group() or 0) <= 64:
            ram_v = text
        elif "GB" in text and int(re.search(r'\d+', text).group() or 0) > 64:
            ssd_v = text + " SSD"
        elif "TB" in text:
            ssd_v = text + " SSD"
        elif "INCH" in text or "\"" in text:
            screen_v = text
            
    # Fallback to title search if not in badges
    if cpu := re.search(r'(I3|I5|I7|I9|R3|R5|R7|R9|ULTRA \d)', name):
        cpu_str = cpu.group(0)
        cpu_v = f"Intel Core {cpu_str}" if "I" in cpu_str else f"AMD Ryzen {cpu_str[1]}" if "R" in cpu_str else f"Intel Core {cpu_str}"
    
    if gpu := re.search(r'(RTX\s?\d{4}|GTX\s?\d{4}|RADEON)', name):
        found_gpu = gpu.group(0).replace(" ", "")
        
        # Thêm VRAM tương đối dựa trên mã GPU phổ biến
        vram = ""
        if "4090" in found_gpu or "3090" in found_gpu: vram = " 16GB VRAM"
        elif "4080" in found_gpu or "3080" in found_gpu: vram = " 12GB VRAM"
        elif "4070" in found_gpu or "3070" in found_gpu: vram = " 8GB VRAM"
        elif "4060" in found_gpu or "3060" in found_gpu: vram = " 8GB VRAM"
        elif "4050" in found_gpu or "3050" in found_gpu: vram = " 6GB VRAM"
        
        gpu_v = f"NVIDIA GeForce {found_gpu}{vram}" if "RTX" in found_gpu or "GTX" in found_gpu else f"AMD {found_gpu}{vram}"
        
    return cpu_v, ram_v, ssd_v, gpu_v, screen_v

def check_upgradability(name):
    name = name.upper()
    
    # 1. Gaming / High-end Workstation
    if any(s in name for s in ["TUF", "ROG", "STRIX", "LEGION", "LOQ", "ALIENWARE", "GAMING", "VICTUS", "NITRO", "PREDATOR"]):
        ram_up = "Có hỗ trợ nâng cấp (2 khe SO-DIMM, Max 64GB)"
        ssd_up = "Nâng cấp thoải mái (2 khe M.2 NVMe, Max 4TB)"
        
    # 2. Dòng Ultra-thin, Premium (thường hàn chết 100% RAM)
    elif any(s in name for s in ["XPS", "YOGA", "ZENBOOK", "SLIM", "SWIFT", "SPECTRE", "MACBOOK"]):
        ram_up = "Không khả dụng (RAM Onboard hàn chết vào bo mạch)"
        ssd_up = "Thay thế được (1 khe M.2 NVMe, Max 2TB)"

    # 3. Dòng Business (ThinkPad, Latitude) - Thường có 1 khe trống để khách nâng
    elif "THINKPAD" in name or "LATITUDE" in name:
        ram_up = "Có hỗ trợ nâng cấp (1 RAM Onboard + 1 khe SO-DIMM trống, Max 40GB/48GB)"
        ssd_up = "Thay thế được (1 khe M.2 NVMe, Max 2TB)"

    # 4. Dòng tầm trung (Vivobook, Inspiron, Vostro, Ideapad)
    elif "INSPIRON" in name or "VOSTRO" in name or "VIVOBOOK" in name:
        if "PRO" in name or "16" in name:
            ram_up = "Có hỗ trợ nâng cấp (2 khe SO-DIMM, Max 32GB)"
            ssd_up = "Thay thế/Nâng cấp thêm (2 khe M.2 NVMe, Max 2TB)"
        else:
            ram_up = "Có hỗ trợ nâng cấp (1 RAM Onboard + 1 khe SO-DIMM, Max 24GB)"
            ssd_up = "Thay thế được (1 khe M.2 NVMe, Max 1TB)"

    elif "IDEAPAD" in name:
        ram_up = "Có hỗ trợ nâng cấp (1 RAM Onboard + 1 khe SO-DIMM trống, Max 20GB/24GB)"
        ssd_up = "Thay thế được (1 khe M.2 NVMe, Max 1TB)"
    else:
        # Default cho các dòng lạ/phổ thông giá rẻ
        ram_up = "Không khả dụng (RAM Onboard hàn chết)"
        ssd_up = "Thay thế được (1 khe M.2 NVMe, Max 1TB)"
        
    return ram_up, ssd_up

all_laptops = []

for brand, url in urls.items():
    print(f"Đang xử lý dữ liệu cho {brand}...")
    res = requests.get(url, headers=headers)
    if res.status_code == 200:
        soup = BeautifulSoup(res.content, "html.parser")
        products = soup.find_all("div", class_="product-info")
        
        for p in products:
            title_el = p.find("div", class_="product__name")
            title = title_el.text.strip() if title_el else ""
            
            # Find price
            price_el = p.find("p", class_="product__price--show")
            price_raw = price_el.text.strip() if price_el else "0đ"
            
            # Find memory/ssd/screen badges
            badges = p.find_all("p", class_="product__more-info__item")
            
            cpu, ram, ssd, gpu, screen = extract_details(title, badges)
            usage = analyze_usage(title, gpu, ram)
            ram_up, ssd_up = check_upgradability(title)
            
            all_laptops.append({
                "Hãng": brand,
                "Tên máy": title,
                "Nhu cầu phù hợp": usage,
                "Bộ vi xử lý (CPU)": cpu,
                "Bộ nhớ (RAM)": ram,
                "Nâng cấp RAM": ram_up,
                "Lưu trữ (SSD)": ssd,
                "Nâng cấp SSD": ssd_up,
                "Card đồ họa (GPU)": gpu,
                "Màn hình": screen,
                "Giá bán": price_raw,
                "Link": "https://cellphones.com.vn" + p.find("a")["href"] if p.find("a") else ""
            })
    time.sleep(1)

df = pd.DataFrame(all_laptops)
import os
os.makedirs("data", exist_ok=True)
df.to_excel("data/Laptop_Analysis_AI_Gaming.xlsx", index=False)
print("Đã xuất file: data/Laptop_Analysis_AI_Gaming.xlsx")