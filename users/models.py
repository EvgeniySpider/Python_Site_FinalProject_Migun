from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Кастомная модель пользователя сервиса аренды одежды."""

    class Role(models.TextChoices):
        USER = "user", "Пользователь"
        MODERATOR = "moderator", "Модератор"
        ADMIN = "admin", "Администратор"

    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.USER,
        verbose_name="Роль",
    )
    email = models.EmailField(unique=True, verbose_name="Электронная почта")

    patronymic = models.CharField(
        max_length=150, blank=True, default="", verbose_name="Отчество"
    )

    # Контактная информация
    phone_number = models.CharField(
        max_length=20, blank=True, default="", verbose_name="Номер телефона"
    )

    # Адрес по умолчанию (для автоподстановки в объявления)
    city = models.CharField(
        max_length=100, blank=True, default="", verbose_name="Город"
    )
    street = models.CharField(
        max_length=150, blank=True, default="", verbose_name="Улица"
    )
    house_number = models.CharField(
        max_length=20, blank=True, default="", verbose_name="Номер дома"
    )
    apartment_number = models.CharField(
        max_length=20, blank=True, default="", verbose_name="Квартира/Офис"
    )

    class Meta:
        verbose_name = "Пользователь"
        verbose_name_plural = "Пользователи"

    @property
    def is_moderator(self) -> bool:
        return self.role in {self.Role.MODERATOR, self.Role.ADMIN} or self.is_superuser

    def get_full_address(self) -> str:
        """Полный адрес пользователя (для доставки при аренде)."""
        parts = [self.city, self.street, self.house_number, self.apartment_number]
        return ", ".join(part for part in parts if part)

    def __str__(self) -> str:
        return self.username
