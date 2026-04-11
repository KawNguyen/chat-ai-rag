# Chat AI RAG - Laptop Advisor API

API tư vấn laptop dùng FastAPI + Gemini + Qdrant theo mô hình RAG.
Hiện tại endpoint chat trả về nội dung tư vấn dạng text trong trường `assistant_message`.

## 1. Tổng quan chức năng

- Nhận câu hỏi từ người dùng qua `POST /chat/`.
- Tạo embedding query bằng Gemini (`models/gemini-embedding-001`, 768 chiều).
- Tìm sản phẩm tương đồng trong Qdrant collection `laptops`.
- Lọc kết quả theo ngữ cảnh thực tế:
  - Ngân sách (kể cả vượt tối đa 2.000.000đ).
  - Nhu cầu gaming (ưu tiên card rời).
  - Nhu cầu AI/training (bắt buộc NVIDIA).
  - Thương hiệu nếu người dùng có nêu rõ.
- Ghép context + guideline nội bộ để gọi Gemini sinh câu trả lời.

## 2. Stack và dependencies

Các thư viện chính trong `requirements.txt`:

- `fastapi`, `uvicorn`: dựng và chạy API.
- `pydantic`: định nghĩa schema request/response.
- `google-generativeai`: gọi Gemini (embedding + generation).
- `qdrant-client`: truy vấn vector database Qdrant.
- `python-dotenv`: nạp biến môi trường từ `.env`.
- `sqlalchemy`, `pandas`, `openpyxl`, `requests`: đang có trong môi trường dự án để phục vụ các nhu cầu dữ liệu mở rộng.

## 3. Yêu cầu hệ thống

- Python 3.10+ (khuyến nghị 3.11).
- Qdrant (Cloud hoặc self-host).
- Google AI API key hợp lệ.

## 4. Cài đặt nhanh

### Bước 1: Tạo virtual environment

Windows (PowerShell):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

macOS/Linux:

```bash
python -m venv .venv
source .venv/bin/activate
```

### Bước 2: Cài dependencies

```bash
pip install -r requirements.txt
```

### Bước 3: Tạo file `.env`

Tạo file `.env` (có thể copy từ `.env.example`) với nội dung:

```env
GOOGLE_API_KEY="your_google_api_key"
QDRANT_URL="https://your-qdrant-url"
QDRANT_API_KEY="your_qdrant_api_key"
DB_URL="postgresql://user:password@host:port/database"
```

Ghi chú:

- `DB_URL` hiện có trong cấu hình nhưng chưa được dùng trực tiếp trong luồng API chat.

## 5. Chạy API

```bash
uvicorn src.main:app --reload
```

Sau khi chạy:

- Swagger UI: `http://127.0.0.1:8000/docs`
- ReDoc: `http://127.0.0.1:8000/redoc`
- Root health: `GET http://127.0.0.1:8000/`

## 6. API contract hiện tại

### `POST /chat/`

Request body:

```json
{
  "query": "Mình cần laptop học AI tầm 25 triệu"
}
```

Response thành công (`200`):

```json
{
  "assistant_message": "...nội dung tư vấn từ AI..."
}
```

Các mã lỗi chính:

- `400`: query rỗng.
- `500`: lỗi embedding / lỗi Qdrant / lỗi xử lý nội bộ.

## 7. Luồng xử lý (end-to-end)

1. Router nhận request tại `src/routers/chat.py`.
2. `advise_laptop()` trong `src/services/laptop_advisor.py` phân tích query:
   - Parse ngân sách (`25tr`, `25 triệu`, số VND).
   - Nhận diện intent gaming / AI.
3. Tạo embedding với Gemini.
4. Query Qdrant collection `laptops`:
   - `limit=32` với query gaming/AI.
   - `limit=16` với query thường.
5. Lọc kết quả theo brand, budget, loại GPU.
6. Tạo prompt từ:
   - Context sản phẩm từ Qdrant.
   - Budget context.
   - Rule trong `guidelines/compact_rules.md`.
7. Gọi Gemini sinh tư vấn và trả về `assistant_message`.

## 8. Rule nghiệp vụ nổi bật

- AI/training: chỉ ưu tiên máy có NVIDIA GPU.
- Gaming: ưu tiên máy có card rời.
- Mức vượt ngân sách cho phép: tối đa 2.000.000đ.
- Nếu có nêu thương hiệu cụ thể (ASUS, Lenovo, Dell, ...), hệ thống ưu tiên lọc theo brand trước.

## 9. Chạy test

Chạy test logic payload/filter:

```bash
python -m unittest tests.test_response_payload
```

Chạy script test endpoint bằng TestClient:

```bash
python tests/test_chat_response.py
```

## 10. Cấu trúc thư mục chính

```text
src/
  main.py
  core/
    config.py
  routers/
    chat.py
  schemas/
    chat.py
  services/
    laptop_advisor.py
    laptop_ai.py
    laptop_matching.py
    laptop_prompts.py
    laptop_recommendation.py
guidelines/
  compact_rules.md
tests/
  test_chat_response.py
  test_response_payload.py
```

## 11. Lưu ý vận hành

- Cần đảm bảo Qdrant đã có collection `laptops` với payload sản phẩm hợp lệ.
- Nếu thiếu `GOOGLE_API_KEY` hoặc key không hợp lệ, luồng gọi Gemini sẽ lỗi.
- Nếu không có dữ liệu phù hợp, API vẫn trả `200` nhưng nội dung trong `assistant_message` sẽ là thông báo không tìm thấy máy phù hợp.
