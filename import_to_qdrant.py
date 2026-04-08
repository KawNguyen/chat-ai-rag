from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from import_to_db import LaptopProduct # Tải model đã định nghĩa
from qdrant_client import QdrantClient
from qdrant_client.http import models
import google.generativeai as genai
import time
from src.core.config import QDRANT_URL, QDRANT_API_KEY, GOOGLE_API_KEY, DB_URL

# --- 1. SET UP THƯ VIỆN & KẾT NỐI ---
print("Đang khởi tạo kết nối...")
# Kết nối PostgreSQL
if DB_URL and DB_URL.startswith("postgres://"):
    DB_URL = DB_URL.replace("postgres://", "postgresql://", 1)
engine = create_engine(DB_URL)
Session = sessionmaker(bind=engine)
session = Session()

# Kết nối Qdrant Vector DB
qdrant = QdrantClient(
    url=QDRANT_URL, 
    api_key=QDRANT_API_KEY
)
COLLECTION_NAME = "laptops"

# Khởi tạo mô hình nhúng (Embedding) của Google
genai.configure(api_key=GOOGLE_API_KEY)
# Lưu ý: Mô hình text-embedding-004 tạo ra vector có 768 chiều
def get_embedding(text: str) -> list[float]:
    result = genai.embed_content(
        model="models/gemini-embedding-001",
        content=text,
        task_type="retrieval_document",
        output_dimensionality=768,
    )
    return result['embedding']

# --- 2. CẤU HÌNH BẢNG TRONG QDRANT ---
print(f"Chuẩn bị tạo Collection '{COLLECTION_NAME}' trên Qdrant...")
try:
    # Nếu bộ sưu tập chưa có, sẽ văng báo lỗi, chúng ta catch và tạo mới
    qdrant.get_collection(COLLECTION_NAME)
    print(f"Collection '{COLLECTION_NAME}' đã tồn tại, sẽ ghi đè record thay vì tạo mới.")
except Exception:
    print(f"Tạo mới Collection '{COLLECTION_NAME}' (Kích thước: 768 chiều do dùng Google Embedding)")
    qdrant.create_collection(
        collection_name=COLLECTION_NAME,
        vectors_config=models.VectorParams(
            size=768, 
            distance=models.Distance.COSINE
        ),
    )

# --- 3. LẤY DỮ LIỆU & ĐẨY LÊN VECTOR DB ---
print("Đang tải danh sách sản phẩm từ Neon PostgreSQL...")
# Lấy tất cả laptop
laptops = session.query(LaptopProduct).all()

points = []
print(f"🚀 Bắt đầu Vector hoá và upload {len(laptops)} dòng sản phẩm...")

for index, laptop in enumerate(laptops):
    # BƯỚC QUAN TRỌNG NHẤT: VIẾT VĂN BẢN MÔ TẢ CHO AI DỄ HIỂU ĐỂ NHÚNG
    doc_content = f"""
    Hãng sản xuất: {laptop.brand}
    Tên sản phẩm: {laptop.name}
    Nhu cầu phù hợp: {laptop.usage}
    Sức mạnh CPU: {laptop.cpu}
    Dung lượng RAM: {laptop.ram}. Khả năng nâng cấp RAM: {laptop.ram_upgrade}
    Dung lượng Ổ cứng SSD: {laptop.ssd}. Khả năng nâng cấp SSD: {laptop.ssd_upgrade}
    Card đồ hoạ GPU: {laptop.gpu}
    Màn hình: {laptop.screen}
    Giá tham khảo: {laptop.price}
    """
    
    # 1. Gọi API của Google để biến doc_content thành mảng các số (Vector)
    try:
        vector = get_embedding(doc_content)
    except Exception as e:
        print(f"Lỗi giới hạn rate limit / network với Google API dòng {index}: {e}")
        time.sleep(2) # Nghỉ tí nếu bị chặn rate limit
        vector = get_embedding(doc_content)
        
    # 2. Định dạng lại thành Cấu trúc Point để tống vào Qdrant
    payload = {
        "id": laptop.id,
        "brand": laptop.brand,
        "name": laptop.name,
        "price": laptop.price,
        "link": laptop.link,
        "cpu": laptop.cpu,
        "gpu": laptop.gpu,
        "content_search": doc_content
    }
    
    points.append(
        models.PointStruct(
            id=laptop.id,
            vector=vector,
            payload=payload
        )
    )
    print(f"Đã xử lý xong [{index+1}/{len(laptops)}] - {laptop.name}")

# 3. Nạp (Upsert) một nhát toàn bộ Points lên Qdrant Cùng 1 lúc
print("Uploading vectors to Qdrant Cloud...")
qdrant.upsert(
    collection_name=COLLECTION_NAME,
    points=points
)

print("TUYỆT VỜI! ĐÃ IMPORT XONG TOÀN BỘ SẢN PHẨM LÊN QDRANT!")
session.close()