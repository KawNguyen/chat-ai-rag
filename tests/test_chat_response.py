from fastapi.testclient import TestClient

from src.main import app


client = TestClient(app)


def main() -> None:
    payload = {
        "query": "Tôi làm kế toán, có budget 20 triệu đổ xuống, muốn mua một con máy có thể cân được các thao tác excel, word, mở nhiều tab ổn"
    }

    response = client.post("/chat/", json=payload)
    print("Status:", response.status_code)
    print("Response JSON:")
    print(response.json())


if __name__ == "__main__":
    main()