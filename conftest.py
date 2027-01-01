from datetime import timedelta
from decimal import Decimal

import pytest
from django.test import Client
from django.utils import timezone

from ads.models import Ad, Category
from rentals.models import RentalRequest, Review, Transaction
from users.models import User


@pytest.fixture
def user(db, django_user_model: type[User]) -> User:
    """Обычный пользователь (потенциальный арендатор) с заполненным профилем."""
    return django_user_model.objects.create_user(
        username="renter_user",
        email="renter@example.com",
        password="StrongPassword123!",
        first_name="Иван",
        last_name="Петров",
        phone_number="+79991112233",
        city="Калининград",
        street="Пушкина",
        house_number="10",
        apartment_number="5",
    )


@pytest.fixture
def author(db, django_user_model: type[User]) -> User:
    """Второй обычный пользователь (владелец объявлений / арендодатель)."""
    return django_user_model.objects.create_user(
        username="author_user",
        email="author@example.com",
        password="StrongPassword123!",
        first_name="Анна",
        last_name="Смирнова",
        phone_number="+79994445566",
        city="Санкт-Петербург",
        street="Невский проспект",
        house_number="25",
    )


@pytest.fixture
def moderator(db, django_user_model: type[User]) -> User:
    """Пользователь с ролью модератора."""
    return django_user_model.objects.create_user(
        username="mod_user",
        email="moderator@example.com",
        password="StrongPassword123!",
        role=User.Role.MODERATOR,
    )


@pytest.fixture
def anon_client(db) -> Client:
    """Неавторизованный клиент."""
    return Client()


@pytest.fixture
def auth_client(user: User) -> Client:
    """Авторизованный клиент (арендатор)."""
    client = Client()
    client.force_login(user)
    return client


@pytest.fixture
def author_client(author: User) -> Client:
    """Авторизованный клиент (владелец объявлений)."""
    client = Client()
    client.force_login(author)
    return client


@pytest.fixture
def moderator_client(moderator: User) -> Client:
    """Авторизованный клиент (модератор)."""
    client = Client()
    client.force_login(moderator)
    return client


@pytest.fixture
def category(db) -> Category:
    """Тестовая категория одежды."""
    return Category.objects.create(
        name="Платья",
        slug="platya",
        description="Вечерние и повседневные платья",
    )


@pytest.fixture
def second_category(db) -> Category:
    return Category.objects.create(name="Костюмы", slug="kostyumy")


@pytest.fixture
def approved_ad(author: User, category: Category) -> Ad:
    """Одобренное и активное объявление (видно в каталоге)."""
    today = timezone.localdate()
    return Ad.objects.create(
        author=author,
        category=category,
        title="Вечернее платье",
        description="Красивое шёлковое платье для мероприятия",
        size="M",
        price=Decimal("1000.00"),
        city="Калининград",
        district_or_street="Ленинградский район",
        phone="+79994445566",
        email="author@example.com",
        available_from=today,
        available_to=today + timedelta(days=30),
        status=Ad.Status.APPROVED,
        is_active=True,
    )


@pytest.fixture
def second_approved_ad(author: User, second_category: Category) -> Ad:
    return Ad.objects.create(
        author=author,
        category=second_category,
        title="Смокинг классический",
        description="Чёрный костюм для свадьбы и торжеств",
        size="L",
        price=Decimal("2500.00"),
        city="Москва",
        district_or_street="Арбат",
        phone="+79994445566",
        status=Ad.Status.APPROVED,
        is_active=True,
    )


@pytest.fixture
def pending_ad(author: User, category: Category) -> Ad:
    """Объявление на модерации (не должно быть видно в каталоге)."""
    return Ad.objects.create(
        author=author,
        category=category,
        title="Зимнее пальто",
        description="Тёплое шерстяное пальто",
        size="L",
        price=Decimal("1500.00"),
        city="Москва",
        phone="+79994445566",
        status=Ad.Status.PENDING,
        is_active=True,
    )


@pytest.fixture
def inactive_ad(author: User, category: Category) -> Ad:
    """Одобренное но неактивное объявление (не должно быть видно в каталоге)."""
    today = timezone.localdate()
    return Ad.objects.create(
        author=author,
        category=category,
        title="Балахон «Гуси»",
        description="Балахон от известной фирмы «Гуси»",
        size="50-52",
        price=Decimal("600.00"),
        city="Калининград",
        district_or_street="Ленинградский район",
        phone="+79994445566",
        email="author@example.com",
        available_from=today,
        available_to=today + timedelta(days=29),
        status=Ad.Status.APPROVED,
        is_active=False,
    )


@pytest.fixture
def rejected_ad(author: User, category: Category) -> Ad:
    """Объявление отклонено модератором (не должно быть видно в каталоге)."""
    return Ad.objects.create(
        author=author,
        category=category,
        title="Зимняя шапка",
        description="Зимняя шапка-ушанка - ушам будет тепло",
        size="XL",
        price=Decimal("250.00"),
        city="Москва",
        phone="+79994445566",
        status=Ad.Status.REJECTED,
        is_active=True,
        moderation_comment="Нечёткое фото",
    )


@pytest.fixture
def rental_request(user: User, approved_ad: Ad) -> RentalRequest:
    """Входящая заявка на аренду в статусе «На рассмотрении»."""
    start = timezone.localdate() + timedelta(days=1)
    return RentalRequest.objects.create(
        ad=approved_ad,
        renter=user,
        start_date=start,
        end_date=start + timedelta(days=2),
        quantity=1,
        delivery_type=RentalRequest.DeliveryType.SELF_PICKUP,
        renter_phone="+79991112233",
        comment="Хочу взять на выходные",
        status=RentalRequest.Status.PENDING,
    )


@pytest.fixture
def completed_rental(user: User, approved_ad: Ad) -> RentalRequest:
    """Одобренная заявка с успешно оплаченной транзакцией."""
    start = timezone.localdate() + timedelta(days=5)
    req = RentalRequest.objects.create(
        ad=approved_ad,
        renter=user,
        start_date=start,
        end_date=start + timedelta(days=2),
        quantity=1,
        delivery_type=RentalRequest.DeliveryType.DELIVERY,
        delivery_address="Калининград, Пушкина, 10, 5",
        renter_phone="+79991112233",
        status=RentalRequest.Status.APPROVED,
    )
    Transaction.objects.create(
        rental_request=req,
        amount=req.total_price,
        rental_days=req.rental_days,
        status=Transaction.Status.SUCCESS,
    )
    return req


@pytest.fixture
def submitted_review(completed_rental: RentalRequest) -> Review:
    return Review.objects.create(
        ad=completed_rental.ad,
        author=completed_rental.renter,
        rating=Review.Rating.FIVE,
        review_title="Шикарное платье",
        review_text="Заказывали платье для дня рождения, оно нас не подвело",
        deal_status=Review.DealStatus.COMPLETED,
        status=Review.Status.APPROVED,
    )
