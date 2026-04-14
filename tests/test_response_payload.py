import unittest

from src.services.laptop.matching import (
    classify_gpu_type,
    filter_results_for_query,
    is_gaming_query,
    is_light_gaming_query,
    parse_budget_from_message,
)
from src.services.laptop.recommendation import extract_spec_from_content
from src.services.laptop.recommendation import build_recommendation


SAMPLE_CONTENT_SEARCH = """
    Hãng sản xuất: ASUS
    Tên sản phẩm: Laptop ASUS Vivobook 15 X1502VA-BQ886W
    Nhu cầu phù hợp: Lập trình (IT), Đồ họa 2D, Học tập kỹ thuật
    Sức mạnh CPU: Intel Core i5
    Dung lượng RAM: 16GB. Khả năng nâng cấp RAM: Có hỗ trợ nâng cấp (1 RAM Onboard + 1 khe SO-DIMM, Max 24GB)
    Dung lượng Ổ cứng SSD: 512GB SSD. Khả năng nâng cấp SSD: Thay thế được (1 khe M.2 NVMe, Max 1TB)
    Card đồ hoạ GPU: Intel Iris Xe Graphics
    Màn hình: 15.6 INCHES
    Giá tham khảo: 20.990.000đ
"""


class ResponsePayloadTest(unittest.TestCase):
    def test_parse_budget_from_message(self) -> None:
        self.assertEqual(
            parse_budget_from_message("tôi muốn mua 1 máy chơi cs2 trên 200 fps, budget khoảng 25 triệu"),
            25_000_000,
        )
        self.assertEqual(
            parse_budget_from_message("budget 25tr, cần máy pin tốt"),
            25_000_000,
        )

    def test_is_gaming_query(self) -> None:
        self.assertTrue(is_gaming_query("tôi muốn mua 1 máy chơi cs2 trên 200 fps, budget khoảng 25 triệu"))
        self.assertTrue(is_gaming_query("cần laptop gaming cho valorant"))
        self.assertFalse(is_gaming_query("cần laptop văn phòng, pin tốt"))

    def test_is_light_gaming_query(self) -> None:
        self.assertTrue(is_light_gaming_query("20 triệu đánh cờ tft"))
        self.assertTrue(is_light_gaming_query("cần máy chơi LMHT, ngân sách 15tr"))
        self.assertFalse(is_light_gaming_query("chơi cs2 200 fps"))

    def test_extract_spec_from_content(self) -> None:
        self.assertEqual(
            extract_spec_from_content(SAMPLE_CONTENT_SEARCH, "Dung lượng RAM", ["Khả năng nâng cấp RAM"]),
            "16GB",
        )
        self.assertEqual(
            extract_spec_from_content(SAMPLE_CONTENT_SEARCH, "Dung lượng Ổ cứng SSD", ["Khả năng nâng cấp SSD"]),
            "512GB SSD",
        )
        self.assertEqual(
            extract_spec_from_content(SAMPLE_CONTENT_SEARCH, "Nhu cầu phù hợp"),
            "Lập trình (IT), Đồ họa 2D, Học tập kỹ thuật",
        )
        self.assertEqual(
            extract_spec_from_content(SAMPLE_CONTENT_SEARCH, "Màn hình"),
            "15.6 INCHES",
        )

    def test_build_recommendation_uses_fallback_content(self) -> None:
        payload = {
            "name": "Laptop ASUS Vivobook 15 X1502VA-BQ886W",
            "brand": "ASUS",
            "cpu": "Intel Core i5",
            "gpu": "Intel Iris Xe Graphics",
            "price": "20.990.000đ",
            "link": "https://cellphones.com.vn/laptop-asus-vivobook-15-x1502va-bq886w.html",
            "content_search": SAMPLE_CONTENT_SEARCH,
        }

        recommendation = build_recommendation(payload, 1)

        self.assertEqual(recommendation["ram"], "16GB")
        self.assertEqual(recommendation["ssd"], "512GB SSD")
        self.assertEqual(recommendation["usage"], "Lập trình (IT), Đồ họa 2D, Học tập kỹ thuật")
        self.assertEqual(recommendation["upgrade"]["ram"], "Có hỗ trợ nâng cấp (1 RAM Onboard + 1 khe SO-DIMM, Max 24GB)")
        self.assertEqual(recommendation["upgrade"]["ssd"], "Thay thế được (1 khe M.2 NVMe, Max 1TB)")
        self.assertEqual(recommendation["gpu_type"], "card onboard")

    def test_classify_gpu_type(self) -> None:
        self.assertEqual(
            classify_gpu_type({"gpu": "Intel Iris Xe Graphics", "content_search": "Card đồ hoạ GPU: Intel Iris Xe Graphics"}),
            "card onboard",
        )
        self.assertEqual(
            classify_gpu_type({"gpu": "NVIDIA GeForce RTX 4060", "content_search": "Card đồ hoạ GPU: NVIDIA GeForce RTX 4060"}),
            "card rời",
        )
        self.assertEqual(
            classify_gpu_type({"gpu": "AMD Radeon RX 7600S", "content_search": "Card đồ hoạ GPU: AMD Radeon RX 7600S"}),
            "card rời",
        )
        self.assertEqual(
            classify_gpu_type({"gpu": "AMD Radeon 780M", "content_search": "Card đồ hoạ GPU: AMD Radeon 780M"}),
            "card onboard",
        )

    def test_filter_results_for_query_excludes_integrated_gpu_for_gaming(self) -> None:
        class DummyHit:
            def __init__(self, payload: dict) -> None:
                self.payload = payload

        gaming_query = "tôi muốn mua 1 máy chơi cs2 trên 200 fps, budget khoảng 25 triệu"
        hits = [
            DummyHit(
                {
                    "gpu": "Intel Iris Xe Graphics",
                    "price": "16.490.000đ",
                    "content_search": "Card đồ hoạ GPU: Intel Iris Xe Graphics",
                }
            ),
            DummyHit(
                {
                    "gpu": "NVIDIA GeForce RTX 4060",
                    "price": "24.990.000đ",
                    "content_search": "Card đồ hoạ GPU: NVIDIA GeForce RTX 4060",
                }
            ),
        ]

        filtered = filter_results_for_query(hits, gaming_query, 25_000_000, max_items=4)

        self.assertEqual(len(filtered), 1)
        self.assertEqual(filtered[0].payload["gpu"], "NVIDIA GeForce RTX 4060")

    def test_filter_results_for_query_allows_integrated_gpu_for_light_gaming(self) -> None:
        class DummyHit:
            def __init__(self, payload: dict) -> None:
                self.payload = payload

        light_gaming_query = "20 triệu đánh cờ tft"
        hits = [
            DummyHit(
                {
                    "gpu": "Intel Iris Xe Graphics",
                    "price": "19.990.000đ",
                    "content_search": "Card đồ hoạ GPU: Intel Iris Xe Graphics",
                }
            ),
            DummyHit(
                {
                    "gpu": "NVIDIA GeForce RTX 4060",
                    "price": "21.990.000đ",
                    "content_search": "Card đồ hoạ GPU: NVIDIA GeForce RTX 4060",
                }
            ),
        ]

        filtered = filter_results_for_query(hits, light_gaming_query, 20_000_000, max_items=4)

        self.assertEqual(len(filtered), 2)
        self.assertEqual(filtered[0].payload["gpu"], "Intel Iris Xe Graphics")


if __name__ == "__main__":
    unittest.main()