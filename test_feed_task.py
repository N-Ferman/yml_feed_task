from copy import deepcopy
from datetime import datetime
import unittest
import xml.etree.ElementTree as ET

from feed_task import CATEGORIES, PRODUCTS, build_yml


class BuildYmlTestCase(unittest.TestCase):
    def setUp(self):
        self.result = build_yml(
            products=PRODUCTS,
            categories=CATEGORIES,
            generated_at=datetime(2026, 6, 18, 12, 0),
        )
        self.root = ET.fromstring(self.result)
        self.shop = self.root.find("shop")
        self.offers = self.shop.find("offers").findall("offer")

    def _offer_by_id(self, offer_id):
        for offer in self.offers:
            if offer.attrib["id"] == str(offer_id):
                return offer
        raise AssertionError(f"Offer {offer_id} not found")

    def test_xml_is_parseable_and_has_correct_root_date(self):
        self.assertEqual(self.root.tag, "yml_catalog")
        self.assertEqual(self.root.attrib["date"], "2026-06-18 12:00")

    def test_only_valid_products_are_included_and_sorted_by_id(self):
        offer_ids = [offer.attrib["id"] for offer in self.offers]
        self.assertEqual(offer_ids, ["101", "102", "107"])

    def test_categories_are_unique_and_only_for_included_products(self):
        category_elements = self.shop.find("categories").findall("category")
        self.assertEqual(
            [(category.attrib["id"], category.text) for category in category_elements],
            [("1", "Чай"), ("2", "Посуда")],
        )

    def test_availability_is_true_or_false_string(self):
        self.assertEqual(self._offer_by_id(101).attrib["available"], "true")
        self.assertEqual(self._offer_by_id(102).attrib["available"], "false")
        self.assertEqual(self._offer_by_id(107).attrib["available"], "true")

    def test_prices_are_positive_and_have_dot_decimal_separator(self):
        self.assertEqual(self._offer_by_id(101).findtext("price"), "490.00")
        self.assertEqual(self._offer_by_id(102).findtext("price"), "1500.00")
        self.assertEqual(self._offer_by_id(107).findtext("price"), "700.50")

    def test_oldprice_is_added_only_when_it_is_greater_than_price(self):
        self.assertEqual(self._offer_by_id(101).findtext("oldprice"), "590.00")
        self.assertIsNone(self._offer_by_id(102).find("oldprice"))
        self.assertIsNone(self._offer_by_id(107).find("oldprice"))

    def test_special_symbols_are_preserved_after_xml_parsing(self):
        offer = self._offer_by_id(101)
        self.assertEqual(offer.findtext("name"), 'Чай "Лес & травы" <сбор №1>')
        self.assertEqual(
            offer.findtext("description"),
            "Вкус: мята & чабрец > классический чай",
        )

    def test_empty_description_is_not_rendered(self):
        self.assertIsNone(self._offer_by_id(107).find("description"))

    def test_source_data_is_not_modified(self):
        products_before = deepcopy(PRODUCTS)
        categories_before = deepcopy(CATEGORIES)

        build_yml(PRODUCTS, CATEGORIES, datetime(2026, 6, 18, 12, 0))

        self.assertEqual(PRODUCTS, products_before)
        self.assertEqual(CATEGORIES, categories_before)

    def test_invalid_extra_products_do_not_break_feed(self):
        products = PRODUCTS + [
            {
                "id": 200,
                "name": "Invalid price",
                "slug": "invalid-price",
                "category_id": 1,
                "price": "not-a-price",
                "old_price": None,
                "stock": 1,
                "description": "",
                "image_url": "https://example.test/media/invalid.jpg",
                "is_active": True,
            },
            {
                "id": 201,
                "name": "Invalid image",
                "slug": "invalid-image",
                "category_id": 1,
                "price": "100.00",
                "old_price": None,
                "stock": 1,
                "description": "",
                "image_url": "ftp://example.test/media/invalid.jpg",
                "is_active": True,
            },
        ]

        root = ET.fromstring(
            build_yml(products, CATEGORIES, datetime(2026, 6, 18, 12, 0))
        )
        offer_ids = [offer.attrib["id"] for offer in root.findall(".//offer")]

        self.assertEqual(offer_ids, ["101", "102", "107"])

    def test_stock_string_values_are_handled_correctly(self):
        products = deepcopy(PRODUCTS)
        products[0]["stock"] = "12"
        products[1]["stock"] = "0"
        products[6]["stock"] = "not-a-number"

        root = ET.fromstring(
            build_yml(products, CATEGORIES, datetime(2026, 6, 18, 12, 0))
        )
        offers_by_id = {offer.attrib["id"]: offer for offer in root.findall(".//offer")}

        self.assertEqual(offers_by_id["101"].attrib["available"], "true")
        self.assertEqual(offers_by_id["102"].attrib["available"], "false")
        self.assertEqual(offers_by_id["107"].attrib["available"], "false")


if __name__ == "__main__":
    unittest.main()
