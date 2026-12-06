from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models

from ads.models import Ad


class RentalRequest(models.Model):
    """Запрос пользователя на аренду одежды."""

    class Status(models.TextChoices):
        PENDING = "pending", "На рассмотрении"
        APPROVED = "approved", "Одобрено"
        REJECTED = "rejected", "Отклонено"
        CANCELLED = "cancelled", "Отменено"

    class DeliveryType(models.TextChoices):
        SELF_PICKUP = "self_pickup", "Самовывоз"
        DELIVERY = "delivery", "Доставка"

    ad = models.ForeignKey(
        Ad,
        on_delete=models.CASCADE,
        related_name="rental_requests",
        verbose_name="Объявление",
    )
    renter = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="rental_requests",
        verbose_name="Арендатор",
    )

    start_date = models.DateField(verbose_name="Дата начала аренды")
    end_date = models.DateField(verbose_name="Дата окончания аренды")
    quantity = models.PositiveIntegerField(
        default=1,
        validators=[MinValueValidator(1)],
        verbose_name="Количество",
    )

    delivery_type = models.CharField(
        max_length=20,
        choices=DeliveryType.choices,
        default=DeliveryType.SELF_PICKUP,
        verbose_name="Способ получения",
    )
    delivery_address = models.CharField(
        max_length=255,
        blank=True,
        default="",
        verbose_name="Адрес доставки",
    )
    renter_phone = models.CharField(
        max_length=30,
        verbose_name="Телефон арендатора",
    )

    comment = models.TextField(
        max_length=4000,
        blank=True,
        default="",
        verbose_name="Комментарий",
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        verbose_name="Статус заявки",
    )
    owner_reply = models.TextField(
        max_length=2000,
        blank=True,
        default="",
        verbose_name="Ответ арендодателя",
    )

    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата создания")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Дата обновления")

    class Meta:
        verbose_name = "Запрос на аренду"
        verbose_name_plural = "Запросы на аренду"
        ordering = ["-created_at"]

    def clean(self) -> None:
        super().clean()
        if self.start_date and self.end_date and self.start_date > self.end_date:
            raise ValidationError(
                {"end_date": "Дата окончания не может быть раньше даты начала."}
            )
        if (
            self.delivery_type == self.DeliveryType.DELIVERY
            and not self.delivery_address.strip()
        ):
            raise ValidationError({"delivery_address": "Укажите адрес для доставки."})

    @property
    def rental_days(self) -> int:
        return (self.end_date - self.start_date).days + 1

    @property
    def total_price(self):
        return self.ad.price * self.rental_days * self.quantity

    def __str__(self) -> str:
        return f"Заявка #{self.pk} на «{self.ad.title}» от {self.renter}"
