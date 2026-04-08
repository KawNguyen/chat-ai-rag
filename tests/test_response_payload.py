import unittest

from src.services.laptop_advisor import build_recommendation, extract_spec_from_content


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


if __name__ == "__main__":
    unittest.main()