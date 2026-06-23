from django.http import HttpResponse
from django.utils import timezone

from .feed_task import build_yml
from .models import Category, Product


def yandex_direct_yml_feed(request):
    categories = list(
        Category.objects.values(
            "id",
            "name",
            "is_active",
        )
    )
    products = list(
        Product.objects.values(
            "id",
            "name",
            "slug",
            "category_id",
            "price",
            "old_price",
            "stock",
            "description",
            "image_url",
            "is_active",
        )
    )

    xml = build_yml(
        products=products,
        categories=categories,
        generated_at=timezone.now(),
    )

    return HttpResponse(xml, content_type="application/xml; charset=utf-8")
