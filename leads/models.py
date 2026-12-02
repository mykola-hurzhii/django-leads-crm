from decimal import Decimal, ROUND_HALF_UP
from django.db import models


class Lead(models.Model):
    STATUS_CHOICES = [
        ('new', 'Нова заявка'),
        ('in_progress', 'В роботі'),
        ('done', 'Виконано'),
    ]

    client_name = models.CharField("Ім'я клієнта", max_length=150)
    phone = models.CharField("Телефон", max_length=30)
    product = models.TextField("Товар / Запит")
    area_ha = models.IntegerField("Площа (га)", default=0)
    status = models.CharField("Статус", max_length=20, choices=STATUS_CHOICES, default='new')
    created_at = models.DateTimeField("Дата звернення", auto_now_add=True)

    class Meta:
        verbose_name = "Заявка"
        verbose_name_plural = "Заявки клієнтів"
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.client_name} ({self.phone})"


class Product(models.Model):
    CATEGORY_CHOICES = [
        ('seeds', 'Насіння'),
        ('fertilizers', 'Мінеральні добрива'),
        ('protection', 'Засоби захисту рослин (ЗЗР)'),
    ]

    name = models.CharField("Назва товару", max_length=200)
    category = models.CharField("Категорія", max_length=20, choices=CATEGORY_CHOICES)
    unit = models.CharField("Одиниця виміру", max_length=20, default="т")
    norm_per_ha = models.FloatField("Норма витрати на 1 га")

    # Двоконтурне ціноутворення: ручна ціна + автопарсер + коригування %
    price = models.DecimalField("Моя ціна (грн)", max_digits=10, decimal_places=2)
    parsed_price = models.DecimalField(
        "Ціна з інтернету (грн)", max_digits=10, decimal_places=2, blank=True, null=True
    )
    price_adjustment = models.DecimalField(
        "Коригування ціни (%)",
        max_digits=5,
        decimal_places=2,
        default=Decimal("0.00"),
        help_text="Відсоток від ціни з інтернету. Наприклад: -3.00 (знижка 3% від ринку) або 5.00 (націнка 5%).",
    )
    use_parsed_price = models.BooleanField(
        "Брати ціну з інтернету",
        default=False,
        help_text="Якщо увімкнено — на сайт і в бот передається ціна з інтернету (з урахуванням коригування %).",
    )
    source_url = models.URLField(
        "Посилання на товар (для парсингу)",
        max_length=500,
        blank=True,
        null=True,
        help_text="Вставте посилання на сторінку товару на агромаркетплейсі.",
    )
    css_selector = models.CharField(
        "CSS-селектор ціни (необов'язково)",
        max_length=150,
        blank=True,
        default="",
        help_text="Залиште порожнім для автопошуку. Приклад для нестандартних сайтів: .product-price__big",
    )
    last_parsed_at = models.DateTimeField("Останній парсинг", blank=True, null=True)

    in_stock = models.BooleanField("В наявності", default=True)
    updated_at = models.DateTimeField("Оновлено", auto_now=True)

    class Meta:
        verbose_name = "Товар"
        verbose_name_plural = "Каталог товарів"
        ordering = ['category', 'name']

    @property
    def active_price(self):
        """Повертає ціну з інтернету з урахуванням відсотка коригування або ручну ціну."""
        if self.use_parsed_price and self.parsed_price is not None:
            multiplier = Decimal("1") + (self.price_adjustment / Decimal("100"))
            return (self.parsed_price * multiplier).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        return self.price

    def __str__(self):
        mode = "авто" if (self.use_parsed_price and self.parsed_price) else "ручна"
        return f"{self.name} ({self.active_price} грн/{self.unit} [{mode}])"
