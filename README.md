# Chat AI RAG - Laptop Advisor API

API tu van laptop su dung RAG voi Qdrant + Gemini, tra ve payload co cau truc de frontend hien thi danh sach goi y.

## 1. Chuc nang chinh

- Nhan cau hoi nguoi dung qua endpoint `/chat/`.
- Tao embedding cho query bang Gemini (`models/gemini-embedding-001`).
- Tim san pham gan nghia trong Qdrant collection `laptops`.
- Loc theo ngan sach (neu nguoi dung de cap trong cau hoi).
- Goi Gemini (`models/gemini-3-flash-preview`) de tao loi tu van.
- Tra ve payload JSON co `summary`, `recommendations`, `assistant_message`.

## 2. Thu vien su dung

Danh sach duoc khai bao trong `requirements.txt`:

- `fastapi`: Web framework cho API.
- `uvicorn`: ASGI server de chay FastAPI.
- `pydantic`: Validate request/response schema.
- `google-generativeai`: Goi Gemini LLM va embedding.
- `qdrant-client`: Ket noi va truy van Vector DB Qdrant.
- `python-dotenv`: Nap bien moi truong tu file `.env`.
- `sqlalchemy`: Ket noi va thao tac PostgreSQL.
- `pandas`: Doc/xu ly du lieu bang va Excel.
- `openpyxl`: Engine doc/ghi file `.xlsx` cho pandas.
- `requests`: Crawl du lieu san pham tu website.

## 3. Yeu cau he thong

- Python 3.10+ (khuyen nghi 3.11).
- Qdrant Cloud hoac Qdrant server.
- PostgreSQL (vd: Neon).
- Google AI API key (Gemini).

## 4. Cai dat nhanh

### Buoc 1: Tao virtual environment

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

### Buoc 2: Cai dependencies

```bash
pip install -r requirements.txt
```

### Buoc 3: Tao file `.env`

Copy tu `.env.example` va dien gia tri that:

```env
GOOGLE_API_KEY="your_google_api_key"
QDRANT_URL="https://your-qdrant-url"
QDRANT_API_KEY="your_qdrant_api_key"
DB_URL="postgresql://user:password@host:port/database"
```

## 5. Chuan bi du lieu (pipeline)

Project co 3 script ETL:

1. Crawl laptop va tao file excel:

```bash
python data.py
```

Ket qua: tao file `data/Laptop_GearVN_Dataset.xlsx`.

2. Import du lieu excel vao PostgreSQL:

```bash
python import_to_db.py
```

3. Vector hoa va import du lieu len Qdrant:

```bash
python import_to_qdrant.py
```

Luu y:

- `import_to_db.py` dang `drop_all` + `create_all` (reset bang) moi lan chay.
- Qdrant collection mac dinh la `laptops` voi vector size 768.

## 6. Chay API

```bash
uvicorn src.main:app --reload
```

Sau khi chay:

- Swagger UI: `http://127.0.0.1:8000/docs`
- ReDoc: `http://127.0.0.1:8000/redoc`
- Health/root: `GET http://127.0.0.1:8000/`

## 7. API su dung

### Endpoint chat

- Method: `POST`
- URL: `/chat/`
- Body:

```json
{
  "query": "Toi hoc AI, ngan sach 25 trieu, can may co GPU manh"
}
```

### Mau response

```json
{
  "summary": "Goi y may phu hop theo nhu cau va ngan sach 25.000.000đ.",
  "recommendations": [
    {
      "rank": 1,
      "name": "Laptop XYZ",
      "brand": "ASUS",
      "generation": "Intel the he 13",
      "cpu": "Intel Core i7-13620H",
      "gpu": "RTX 4060",
      "ram": "16GB",
      "ssd": "512GB SSD",
      "screen": "15.6 INCHES",
      "price": "24.990.000đ",
      "link": "https://...",
      "usage": "Lap trinh (IT), Do hoa 2D",
      "content_search": "...",
      "upgrade": {
        "ram": "Co ho tro nang cap",
        "ssd": "Co the thay the/nang cap SSD"
      }
    }
  ],
  "assistant_message": "Tom tat cau hinh..."
}
```

## 8. Chay test

Chay test unit:

```bash
python -m unittest tests/test_response_payload.py
```

Chay test request thu cong:

```bash
python tests/test_chat_response.py
```

## 9. Cau truc thu muc nhanh

```text
src/
  main.py
  core/config.py
  routers/chat.py
  schemas/chat.py
  services/laptop_advisor.py
data.py
import_to_db.py
import_to_qdrant.py
tests/
  test_chat_response.py
  test_response_payload.py
```

## 10. Loi thuong gap

- Loi `GOOGLE_API_KEY` rong:
  - Kiem tra file `.env` da co key hop le.
- Loi ket noi DB/Qdrant:
  - Kiem tra `DB_URL`, `QDRANT_URL`, `QDRANT_API_KEY`.
- Khong tra ve goi y:
  - Dam bao da chay `import_to_db.py` va `import_to_qdrant.py` sau khi co du lieu.
- Loi doc excel:
  - Dam bao da cai `openpyxl` va file excel nam dung duong dan `data/Laptop_GearVN_Dataset.xlsx`.

## 11. Cach hoat dong cua du an (end-to-end)

Duoi day la luong xu ly khi frontend goi API `POST /chat/`:

1. Nhan request tu nguoi dung

- `src/routers/chat.py` nhan body theo schema `QueryRequest`.
- Neu `query` rong, API tra `400`.

2. Trich xuat ngan sach tu cau hoi

- `advise_laptop()` trong `src/services/laptop_advisor.py` phan tich chuoi query.
- Ho tro cac dang nhu `25 trieu`, `25tr`, hoac so VND truc tiep.

3. Tao embedding cho query

- Goi Gemini embedding model `models/gemini-embedding-001`.
- Tra ve vector 768 chieu de tim kiem semantic.

4. Truy van Qdrant de lay ung vien

- Query collection `laptops` voi `limit=16`.
- Lay danh sach cac laptop gan nghia nhat voi nhu cau.

5. Loc theo ngan sach

- Neu co ngan sach: uu tien may <= budget.
- Cho phep toi da 1 may vuot budget, nhung khong qua 1.000.000d.
- Cat ket qua cuoi cung toi da 4 goi y.

6. Chuan hoa payload recommendation

- Trich cac truong quan trong: `cpu`, `gpu`, `ram`, `ssd`, `screen`, `price`, `link`.
- Suy luan `generation` CPU (Intel the he xx, Ryzen series, Apple Silicon).
- Neu du lieu thieu, bo sung bang cach parse tu `content_search`.

7. Tao prompt tu van cho Gemini

- Gom 4 phan: kho hang (context), rang buoc ngan sach, cam nang (`guidelines/hardware_benchmark.md`), va cau hoi khach hang.
- Prompt bat buoc AI:
  - Khong duoc bia may ngoai kho.
  - Giai thich ly do chon may theo nhu cau.
  - Trinh bay ro ten may, CPU, GPU, RAM, SSD, gia, link, goi y nang cap.

8. Sinh cau tra loi va tra ve API response

- Gemini `models/gemini-3-flash-preview` sinh `assistant_message`.
- API tra JSON theo `QueryResponse` gom:
  - `summary`: tom tat ket qua.
  - `recommendations`: danh sach may co cau truc de frontend render.
  - `assistant_message`: doan tu van tu AI.

### Tom tat kien truc

- Entry point API: `src/main.py`
- Router chat: `src/routers/chat.py`
- Business + RAG orchestration: `src/services/laptop_advisor.py`
- Schema request/response: `src/schemas/chat.py`
- Rule nghiep vu: `guidelines/hardware_benchmark.md`

### So do luong nhanh

```text
User/Frontend
    -> POST /chat/
    -> FastAPI Router
    -> advise_laptop()
    -> Gemini Embedding
    -> Qdrant Search
    -> Budget Filter + Payload Builder
    -> Gemini Generation (advice text)
    -> JSON Response (summary + recommendations + assistant_message)
```
