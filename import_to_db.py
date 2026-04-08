import pandas as pd
from sqlalchemy import create_engine, Column, Integer, String, Text
from sqlalchemy.orm import declarative_base, sessionmaker
from src.core.config import DB_URL

if not DB_URL:
    raise ValueError("Lỗi: Không tìm thấy DB_URL trong file .env!")

# Thay thế chuẩn PostgreSQL cho SQLAlchemy nếu cần thiết 
# (Ví dụ: "postgres://" thành "postgresql://")
if DB_URL.startswith("postgres://"):
    DB_URL = DB_URL.replace("postgres://", "postgresql://", 1)

print("Đang kết nối tới Neon PostgreSQL...")
engine = create_engine(DB_URL)
Base = declarative_base()

# Định nghĩa bảng Model Lưu trữ sản phẩm
class LaptopProduct(Base):
    __tablename__ = 'laptop_products'

    id = Column(Integer, primary_key=True, autoincrement=True)
    brand = Column(String(50))
    name = Column(String(255))
    usage = Column(String(255))
    cpu = Column(String(100))
    ram = Column(String(50))
    ram_upgrade = Column(String(255))
    ssd = Column(String(50))
    ssd_upgrade = Column(String(255))
    gpu = Column(String(100))
    screen = Column(String(100))
    price = Column(String(50))
    link = Column(Text)

# Xóa bảng cũ (nếu muốn reset) và Tạo bảng mới để cập nhật schema (cột mới)
Base.metadata.drop_all(engine) 
Base.metadata.create_all(engine)
print("Đã tạo bảng 'laptop_products' thành công với các cột Nâng cấp (reset table).")

Session = sessionmaker(bind=engine)
session = Session()

# Đọc dữ liệu từ file Excel
excel_file = "data/Laptop_Analysis_AI_Gaming.xlsx"
print(f"Bắt đầu đọc dữ liệu từ {excel_file}...")

try:
    df = pd.read_excel(excel_file)
    
    # Số lượng bản ghi đã được chèn
    inserted_count = 0 
    
    for index, row in df.iterrows():
        # Kiểm tra xem sản phẩm đã có trong DB chưa (dựa vào link hoặc tên)
        exists = session.query(LaptopProduct).filter_by(name=row.get('Tên máy')).first()
        
        if exists:
            exists.cpu = row.get('Bộ vi xử lý (CPU)')
            exists.ram = row.get('Bộ nhớ (RAM)')
            exists.ram_upgrade = row.get('Nâng cấp RAM')
            exists.ssd = row.get('Lưu trữ (SSD)')
            exists.ssd_upgrade = row.get('Nâng cấp SSD')
            exists.gpu = row.get('Card đồ họa (GPU)')
            exists.screen = row.get('Màn hình')
            exists.usage = row.get('Nhu cầu phù hợp')
            inserted_count += 1
        else:
            product = LaptopProduct(
                brand=row.get('Hãng'),
                name=row.get('Tên máy'),
                usage=row.get('Nhu cầu phù hợp'),
                cpu=row.get('Bộ vi xử lý (CPU)'),
                ram=row.get('Bộ nhớ (RAM)'),
                ram_upgrade=row.get('Nâng cấp RAM'),
                ssd=row.get('Lưu trữ (SSD)'),
                ssd_upgrade=row.get('Nâng cấp SSD'),
                gpu=row.get('Card đồ họa (GPU)'),
                screen=row.get('Màn hình'),
                price=row.get('Giá bán'),
                link=row.get('Link')
            )
            session.add(product)
            inserted_count += 1

    session.commit()
    print(f"Đã chèn/nhập thành công {inserted_count} sản phẩm mới vào Neon PostgreSQL!")

except Exception as e:
    session.rollback()
    print(f"Có lỗi xảy ra: {e}")
finally:
    session.close()
    print("Hoàn tất!")
