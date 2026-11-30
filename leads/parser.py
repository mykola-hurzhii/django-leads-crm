from decimal import Decimal, InvalidOperation
import json
import re
import urllib.request
from django.utils import timezone


def _clean_price(raw_value):
    """Перетворює рядок на кшталт '27 500,50 грн' у Decimal('27500.50')."""
    if raw_value is None:
        return None
    text = str(raw_value).replace("\xa0", " ").replace(" ", "").replace(",", ".")
    match = re.search(r"(\d+(?:\.\d{1,2})?)", text)
    if not match:
        return None
    try:
        val = Decimal(match.group(1))
        return val if val > 0 else None
    except InvalidOperation:
        return None


def _extract_from_json_ld(html):
    """Шукає ціну у стандартній SEO-розмітці Schema.org (JSON-LD)."""
    scripts = re.findall(
        r'<script[^>]+type=["\']application/ld\+json["\'][^>]*>(.*?)</script>',
        html,
        flags=re.DOTALL | re.IGNORECASE,
    )
    for block in scripts:
        try:
            data = json.loads(block.strip())
        except json.JSONDecodeError:
            continue

        stack = [data]
        while stack:
            node = stack.pop()
            if isinstance(node, dict):
                if "price" in node:
                    price = _clean_price(node["price"])
                    if price:
                        return price
                if "lowPrice" in node:
                    price = _clean_price(node["lowPrice"])
                    if price:
                        return price
                stack.extend(node.values())
            elif isinstance(node, list):
                stack.extend(node)
    return None


def _extract_from_meta_and_microdata(html):
    """Шукає ціну в OpenGraph, мета-тегах та атрибутах itemprop='price' / data-price."""
    patterns = [
        r'<meta[^>]+property=["\']product:price:amount["\'][^>]+content=["\']([^"\']+)["\']',
        r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']product:price:amount["\']',
        r'itemprop=["\']price["\'][^>]+content=["\']([^"\']+)["\']',
        r'content=["\']([^"\']+)["\'][^>]+itemprop=["\']price["\']',
        r'itemprop=["\']price["\'][^>]*>([^<]+)<',
        r'data-price=["\']([^"\']+)["\']',
    ]
    for pattern in patterns:
        match = re.search(pattern, html, flags=re.IGNORECASE)
        if match:
            price = _clean_price(match.group(1))
            if price:
                return price
    return None


def _extract_by_css_selector(html, css_selector):
    """Якщо вказано ручний CSS-селектор — шукає елемент за класом або ID."""
    selector = css_selector.strip()
    if not selector:
        return None

    if selector.startswith("."):
        cls_name = re.escape(selector[1:])
        pattern = rf'class=["\'][^"\']*\b{cls_name}\b[^"\']*["\'][^>]*>(.*?)</'
    elif selector.startswith("#"):
        id_name = re.escape(selector[1:])
        pattern = rf'id=["\']{id_name}["\'][^>]*>(.*?)</'
    else:
        return None

    match = re.search(pattern, html, flags=re.DOTALL | re.IGNORECASE)
    if match:
        clean_text = re.sub(r"<[^>]+>", " ", match.group(1))
        return _clean_price(clean_text)
    return None


def _extract_from_currency_text(html):
    """Резервний пошук числа безпосередньо перед 'грн' або '₴'."""
    visible_text = re.sub(r"<script.*?</script>", " ", html, flags=re.DOTALL | re.IGNORECASE)
    visible_text = re.sub(r"<style.*?</style>", " ", visible_text, flags=re.DOTALL | re.IGNORECASE)
    visible_text = re.sub(r"<[^>]+>", " ", visible_text)

    match = re.search(r"(\d[\d\s\xa0]{1,10}(?:[.,]\d{1,2})?)\s*(?:грн|₴)", visible_text, flags=re.IGNORECASE)
    if match:
        return _clean_price(match.group(1))
    return None


def fetch_price_from_url(url, css_selector=""):
    """Завантажує сторінку товару та витягує актуальну ціну."""
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
            ),
            "Accept-Language": "uk-UA,uk;q=0.9,en;q=0.8",
        },
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        html = resp.read().decode("utf-8", errors="ignore")

    if css_selector:
        price = _extract_by_css_selector(html, css_selector)
        if price:
            return price

    for extractor in (_extract_from_json_ld, _extract_from_meta_and_microdata, _extract_from_currency_text):
        price = extractor(html)
        if price:
            return price

    return None


def update_product_price(product):
    """Оновлює спарсену ціну для одного товару. Повертає (success: bool, message: str)."""
    if not product.source_url:
        return False, f"{product.name}: не вказано посилання"

    try:
        price = fetch_price_from_url(product.source_url, product.css_selector)
        if price is None:
            return False, f"{product.name}: не вдалося знайти ціну на сторінці"

        product.parsed_price = price
        product.last_parsed_at = timezone.now()
        product.save(update_fields=["parsed_price", "last_parsed_at"])
        return True, f"{product.name}: оновлено -> {price} грн"
    except Exception as e:
        return False, f"{product.name}: помилка завантаження ({e})"
