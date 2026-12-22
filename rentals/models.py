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
        return f"Заявка №{self.pk} на «{self.ad.title}» от {self.renter}"


class Transaction(models.Model):
    """Финансовая транзакция по одобренной заявке на аренду."""

    class Status(models.TextChoices):
        PENDING = "pending", "Ожидает оплаты"
        SUCCESS = "success", "Успешно"
        FAILURE = "failure", "Неудачно"

    rental_request = models.OneToOneField(
        RentalRequest,
        on_delete=models.PROTECT,
        related_name="transaction",
        verbose_name="Запрос на аренду",
    )
    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)],
        verbose_name="Итоговая сумма аренды",
    )
    rental_days = models.PositiveIntegerField(
        validators=[MinValueValidator(1)],
        verbose_name="Дней аренды",
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.SUCCESS,
        verbose_name="Статус транзакции",
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата создания")

    class Meta:
        verbose_name = "Транзакция"
        verbose_name_plural = "Транзакции"
        ordering = ["-created_at"]

    @property
    def lessor(self):
        return self.rental_request.ad.author

    @property
    def renter(self):
        return self.rental_request.renter

    def __str__(self) -> str:
        return f"Транзакция #{self.pk} ({self.amount} ₽) — {self.get_status_display()}"


class Review(models.Model):
    """Отзыв арендатора об объявлении и продавце."""

    class Rating(models.IntegerChoices):
        ONE = 1, "⭐"
        TWO = 2, "⭐⭐"
        THREE = 3, "⭐⭐⭐"
        FOUR = 4, "⭐⭐⭐⭐"
        FIVE = 5, "⭐⭐⭐⭐⭐"

    class Status(models.TextChoices):
        PENDING = "pending", "На модерации"
        APPROVED = "approved", "Одобрено"
        REJECTED = "rejected", "Отклонено"

    class DealStatus(models.TextChoices):
        COMPLETED = "completed", "Сделка состоялась"
        NOT_COMPLETED = "not_completed", "Сделка не состоялась"

    ad = models.ForeignKey(
        Ad,
        on_delete=models.CASCADE,
        related_name="reviews",
        verbose_name="Объявление",
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="reviews",
        verbose_name="Автор отзыва",
    )
    rating = models.IntegerField(
        choices=Rating.choices,
        verbose_name="Оценка",
    )
    review_title = models.CharField(
        max_length=100,
        blank=True,
        default="",
        verbose_name="Заголовок",
    )
    review_text = models.TextField(
        max_length=2000,
        verbose_name="Текст отзыва",
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Дата создания",
    )

    deal_status = models.CharField(
        max_length=20,
        choices=DealStatus.choices,
        default=DealStatus.NOT_COMPLETED,
        verbose_name="Статус сделки",
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        verbose_name="Статус модерации",
    )
    moderation_comment = models.TextField(
        blank=True,
        default="",
        verbose_name="Комментарий модератора",
    )

    class Meta:
        verbose_name = "Отзыв"
        verbose_name_plural = "Отзывы"
        ordering = ["deal_status", "-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["ad", "author"],
                name="unique_review_per_ad_author",
            )
        ]

    def clean(self) -> None:
        super().clean()
        if self.ad_id and self.author_id and self.ad.author_id == self.author_id:
            raise ValidationError("Нельзя оставить отзыв на собственное объявление.")

    @property
    def author_of_the_ad(self):
        return self.ad.author

    def __str__(self) -> str:
        return f"Отзыв к «{self.ad.title}» — {self.get_rating_display()}"
