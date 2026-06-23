from datetime import datetime
from decimal import Decimal, InvalidOperation
import xml.etree.ElementTree as ET


CATEGORIES = [
    {
        "id": 1,
        "name": "Чай",
        "is_active": True,
    },
    {
        "id": 2,
        "name": "Посуда",
        "is_active": True,
    },
    {
        "id": 3,
        "name": "Подарочные наборы",
        "is_active": False,
    },
]


PRODUCTS = [
    {
        "id": 101,
        "name": 'Чай "Лес & травы" <сбор №1>',
        "slug": "les-i-travy",
        "category_id": 1,
        "price": "490.00",
        "old_price": "590.00",
        "stock": 12,
        "description": "Вкус: мята & чабрец > классический чай",
        "image_url": "https://example.test/media/tea-101.jpg",
        "is_active": True,
    },
    {
        "id": 102,
        "name": "Чайник стеклянный",
        "slug": "glass-teapot",
        "category_id": 2,
        "price": "1500.00",
        "old_price": "1400.00",
        "stock": 0,
        "description": "Стеклянный чайник объёмом 800 мл",
        "image_url": "https://example.test/media/teapot-102.jpg",
        "is_active": True,
    },
    {
        "id": 103,
        "name": "Скрытый товар",
        "slug": "hidden-product",
        "category_id": 1,
        "price": "350.00",
        "old_price": None,
        "stock": 5,
        "description": "Товар отключён администратором",
        "image_url": "https://example.test/media/product-103.jpg",
        "is_active": False,
    },
    {
        "id": 104,
        "name": "Пробник чая",
        "slug": "tea-sample",
        "category_id": 1,
        "price": "0.00",
        "old_price": None,
        "stock": 30,
        "description": "Бесплатный пробник",
        "image_url": "https://example.test/media/product-104.jpg",
        "is_active": True,
    },
    {
        "id": 105,
        "name": "Чашка фарфоровая",
        "slug": "porcelain-cup",
        "category_id": 2,
        "price": "700.00",
        "old_price": "900.00",
        "stock": 4,
        "description": "Фарфоровая чашка",
        "image_url": None,
        "is_active": True,
    },
    {
        "id": 106,
        "name": "Подарочный набор",
        "slug": "gift-set",
        "category_id": 3,
        "price": "2500.00",
        "old_price": "3000.00",
        "stock": 2,
        "description": "Товар находится в неактивной категории",
        "image_url": "https://example.test/media/product-106.jpg",
        "is_active": True,
    },
    {
        "id": 107,
        "name": "Чай улун молочный",
        "slug": "milk-oolong",
        "category_id": 1,
        "price": "700.50",
        "old_price": None,
        "stock": 3,
        "description": "",
        "image_url": "https://example.test/media/product-107.jpg",
        "is_active": True,
    },
]


MONEY_QUANT = Decimal("0.01")


def _to_decimal(value):
    if value is None:
        return None

    try:
        return Decimal(str(value)).quantize(MONEY_QUANT)
    except (InvalidOperation, ValueError, TypeError):
        return None


def _to_int(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0


def _format_money(value):
    return f"{value:.2f}"


def _format_generated_at(generated_at):
    if isinstance(generated_at, datetime):
        return generated_at.strftime("%Y-%m-%d %H:%M")

    return str(generated_at)


def _has_text(value):
    return isinstance(value, str) and bool(value.strip())


def _is_valid_image_url(value):
    return isinstance(value, str) and value.startswith(("http://", "https://"))


def _get_valid_old_price(product, price):
    old_price = _to_decimal(product.get("old_price"))

    if old_price is None or old_price <= 0 or old_price <= price:
        return None

    return old_price


def _find_valid_products(products, categories_by_id):
    valid_products = []

    for product in products:
        category = categories_by_id.get(product.get("category_id"))
        price = _to_decimal(product.get("price"))

        if not product.get("is_active"):
            continue
        if not category or not category.get("is_active"):
            continue
        if not _has_text(product.get("name")):
            continue
        if price is None or price <= 0:
            continue
        if not _is_valid_image_url(product.get("image_url")):
            continue

        old_price = _get_valid_old_price(product, price)
        valid_products.append((product, price, old_price))

    return sorted(valid_products, key=lambda item: item[0]["id"])


def build_yml(products, categories, generated_at):
    categories_by_id = {category["id"]: category for category in categories}
    valid_products = _find_valid_products(products, categories_by_id)

    root = ET.Element("yml_catalog", {"date": _format_generated_at(generated_at)})
    shop = ET.SubElement(root, "shop")

    ET.SubElement(shop, "name").text = "Test Shop"
    ET.SubElement(shop, "company").text = "Test Company"
    ET.SubElement(shop, "url").text = "https://example.test"

    currencies = ET.SubElement(shop, "currencies")
    ET.SubElement(currencies, "currency", {"id": "RUB", "rate": "1"})

    categories_element = ET.SubElement(shop, "categories")
    used_category_ids = sorted({product["category_id"] for product, _, _ in valid_products})

    for category_id in used_category_ids:
        category = categories_by_id[category_id]
        ET.SubElement(
            categories_element,
            "category",
            {"id": str(category["id"])},
        ).text = category["name"]

    offers = ET.SubElement(shop, "offers")

    for product, price, old_price in valid_products:
        stock = _to_int(product.get("stock"))
        available = "true" if stock > 0 else "false"

        offer = ET.SubElement(
            offers,
            "offer",
            {
                "id": str(product["id"]),
                "available": available,
            },
        )

        ET.SubElement(offer, "url").text = (
            f'https://example.test/products/{product["slug"]}/'
        )
        ET.SubElement(offer, "price").text = _format_money(price)

        if old_price is not None:
            ET.SubElement(offer, "oldprice").text = _format_money(old_price)

        ET.SubElement(offer, "currencyId").text = "RUB"
        ET.SubElement(offer, "categoryId").text = str(product["category_id"])
        ET.SubElement(offer, "picture").text = product["image_url"]
        ET.SubElement(offer, "name").text = product["name"]

        description = product.get("description")
        if _has_text(description):
            ET.SubElement(offer, "description").text = description

    xml_body = ET.tostring(root, encoding="unicode", short_empty_elements=False)
    return f'<?xml version="1.0" encoding="UTF-8"?>\n{xml_body}'


if __name__ == "__main__":
    result = build_yml(
        products=PRODUCTS,
        categories=CATEGORIES,
        generated_at=datetime(2026, 6, 18, 12, 0),
    )

    print(result)
