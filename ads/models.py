from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.urls import reverse


class Category(models.Model):
    """Категория или стиль одежды для проката."""

    name = models.CharField(max_length=100, unique=True, verbose_name="Название")
    slug = models.SlugField(max_length=120, unique=True, verbose_name="URL-слаг")
    description = models.TextField(blank=True, default="", verbose_name="Описание")

    class Meta:
        verbose_name = "Категория"
        verbose_name_plural = "Категории"
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class Ad(models.Model):
    """Объявление об аренде одежды."""

    class Status(models.TextChoices):
        PENDING = "pending", "На модерации"
        APPROVED = "approved", "Одобрено"
        REJECTED = "rejected", "Отклонено"

    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="ads",
        verbose_name="Автор",
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="ads",
        verbose_name="Категория",
    )
    title = models.CharField(max_length=200, verbose_name="Заголовок")
    description = models.TextField(verbose_name="Описание")
    size = models.CharField(
        max_length=30, blank=True, default="", verbose_name="Размер"
    )
    price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)],
        verbose_name="Стоимость аренды (в день)",
    )

    city = models.CharField(max_length=100, verbose_name="Город")
    district_or_street = models.CharField(
        max_length=150,
        blank=True,
        default="",
        verbose_name="Район или улица",
    )

    phone = models.CharField(
        max_length=30,
        verbose_name="Телефон для связи",
    )
    email = models.EmailField(
        blank=True,
        default="",
        verbose_name="Электронная почта",
    )

    image = models.ImageField(
        upload_to="clothes/",
        blank=True,
        null=True,
        verbose_name="Фотография",
    )

    available_from = models.DateField(blank=True, null=True, verbose_name="Доступно с")
    available_to = models.DateField(blank=True, null=True, verbose_name="Доступно по")

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        verbose_name="Статус модерации",
    )
    moderation_comment = models.TextField(
        blank=True, default="", verbose_name="Комментарий модератора"
    )
    is_active = models.BooleanField(default=True, verbose_name="Активно")

    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата создания")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Дата обновления")

    class Meta:
        verbose_name = "Объявление"
        verbose_name_plural = "Объявления"
        ordering = ["-created_at"]

    @property
    def full_location(self) -> str:
        if self.district_or_street:
            return f"{self.city}, {self.district_or_street}"
        return self.city

    def clean(self) -> None:
        super().clean()
        if (
            self.available_from
            and self.available_to
            and self.available_from > self.available_to
        ):
            raise ValidationError(
                {"available_to": "Дата окончания не может быть раньше даты начала."}
            )

    def get_absolute_url(self) -> str:
        if self.category_id and self.category:
            return reverse(
                "ad_detail",
                kwargs={"category_slug": self.category.slug, "pk": self.pk},
            )
        return reverse("ad_detail_short", kwargs={"pk": self.pk})

    def __str__(self) -> str:
        return self.title
