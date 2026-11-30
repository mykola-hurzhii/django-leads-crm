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
    price = models.DecimalField("Ціна за одиницю (грн)", max_digits=10, decimal_places=2)
    in_stock = models.BooleanField("В наявності", default=True)
    updated_at = models.DateTimeField("Оновлено", auto_now=True)

    class Meta:
        verbose_name = "Товар"
        verbose_name_plural = "Каталог товарів"
        ordering = ['category', 'name']

    def __str__(self):
        return f"{self.name} ({self.price} грн/{self.unit})"