from django.db import models


class Lead(models.Model):
    STATUS_CHOICES = [
        ("new", "Нова заявка"),
        ("in_progress", "В роботі"),
        ("completed", "Виконано"),
    ]

    client_name = models.CharField("Ім'я клієнта", max_length=100)
    phone = models.CharField("Телефон", max_length=30)
    product = models.CharField("Товар / запит", max_length=200)
    area_ha = models.PositiveIntegerField("Площа (га)", default=0)
    status = models.CharField("Статус", max_length=20, choices=STATUS_CHOICES, default="new")
    created_at = models.DateTimeField("Дата звернення", auto_now_add=True)

    class Meta:
        verbose_name = "Заявка"
        verbose_name_plural = "Заявки клієнтів"

    def __str__(self):
        return f"{self.client_name} ({self.phone}) — {self.product}"