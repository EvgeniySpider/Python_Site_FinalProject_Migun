from datetime import date, timedelta
from decimal import Decimal
from http import HTTPStatus
from pathlib import Path

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client
from django.urls import reverse
from django.utils import timezone
from django.utils.formats import number_format

from ads.models import Ad, Category
from core import settings
from rentals.models import Review
from users.models import User


@pytest.mark.parametrize("role", ("owner", "moderator", "authorized", "unauthorized"))
def test_get_ad_page(
    author_client: Client,
    moderator_client: Client,
    auth_client: Client,
    anon_client: Client,
    approved_ad: Ad,
    role: str,
):
    url: str = approved_ad.get_absolute_url()
    clients = {
        "owner": author_client,
        "moderator": moderator_client,
        "authorized": auth_client,
        "unauthorized": anon_client,
    }

    response = clients[role].get(url)
    assert response.status_code == HTTPStatus.OK

    html = response.content.decode()
    assert approved_ad.category.name in html
    assert approved_ad.title in html
    assert approved_ad.description in html
    assert approved_ad.size in html
    assert number_format(approved_ad.price) in html
    assert approved_ad.city in html
    assert approved_ad.district_or_street in html

    name = f"{approved_ad.author.first_name} {approved_ad.author.last_name}"
    assert name in html

    if role in {"owner", "moderator", "authorized"}:
        assert approved_ad.phone in html
        assert approved_ad.email in html
        if role != "owner":
            assert "Запросить аренду" in html
        else:
            assert "Запросить аренду" not in html
    elif role == "unauthorized":
        assert "Контакты видны только авторизованным пользователям" in html
        assert approved_ad.phone not in html
        assert approved_ad.email not in html

    date_from = approved_ad.available_from.strftime("%d.%m.%Y")
    date_to = approved_ad.available_to.strftime("%d.%m.%Y")
    assert f"с {date_from}" in html
    assert f"по {date_to}" in html
    if role == "owner":
        assert "Ваше объявление" in html


@pytest.mark.parametrize(
    "status, is_review_author",
    [
        ("PENDING", True),
        ("APPROVED", True),
        ("REJECTED", True),
        ("PENDING", False),
        ("APPROVED", False),
        ("REJECTED", False),
    ],
)
def test_review_on_ad_page(
    author_client: Client,
    auth_client: Client,
    submitted_review: Review,
    status: str,
    is_review_author: bool,
):
    url: str = submitted_review.ad.get_absolute_url()
    base_url: str = reverse("review_manage", args=[submitted_review.pk])
    edit_link, delete_link = f'{base_url}?action=edit"', f'{base_url}?action=delete"'

    submitted_review.status = Review.Status[status]
    submitted_review.save()

    response = auth_client.get(url) if is_review_author else author_client.get(url)
    html = response.content.decode()

    assert response.status_code == HTTPStatus.OK

    if submitted_review.status == Review.Status.APPROVED or is_review_author:
        assert len(response.context["ad_object"].visible_reviews) == 1
        assert response.context["ad_object"].visible_reviews[0] == submitted_review
        assert submitted_review.author.username in html
        assert submitted_review.get_deal_status_display() in html
        assert submitted_review.get_rating_display() in html
        assert submitted_review.review_title in html
        assert submitted_review.review_text in html
        assert submitted_review.created_at.strftime("%d.%m.%Y") in html
    else:
        assert submitted_review.author.username not in html
        assert submitted_review.review_title not in html
        assert submitted_review.review_text not in html
        assert not response.context["ad_object"].visible_reviews

    if is_review_author:
        assert edit_link in html
        assert delete_link in html
    else:
        assert edit_link not in html
        assert delete_link not in html


@pytest.mark.parametrize(
    "ad_status, client_type",
    [
        ("inactive", "anon"),
        ("inactive", "auth"),
        ("inactive", "author"),
        ("inactive", "moderator"),
        ("pending", "anon"),
        ("pending", "auth"),
        ("pending", "author"),
        ("pending", "moderator"),
        ("rejected", "anon"),
        ("rejected", "auth"),
        ("rejected", "author"),
        ("rejected", "moderator"),
    ],
)
def test_inactive_pending_and_rejected_ad_page(
    inactive_ad: Ad,
    pending_ad: Ad,
    rejected_ad: Ad,
    anon_client: Client,
    auth_client: Client,
    author_client: Client,
    moderator_client: Client,
    ad_status: str,
    client_type: str,
):
    ads = {
        "inactive": inactive_ad,
        "pending": pending_ad,
        "rejected": rejected_ad,
    }

    clients = {
        "anon": anon_client,
        "auth": auth_client,
        "author": author_client,
        "moderator": moderator_client,
    }

    url: str = ads[ad_status].get_absolute_url()
    response = clients[client_type].get(url)
    ad: Ad = ads[ad_status]
    html = response.content.decode()

    expected_status = (
        HTTPStatus.OK
        if client_type in {"author", "moderator"}
        else HTTPStatus.NOT_FOUND
    )
    assert response.status_code == expected_status

    if client_type in {"author", "moderator"}:
        assert ad.title in html
        assert ad.description in html
        assert f"{ad.author.first_name} {ad.author.last_name}" in html
        assert ad.created_at.strftime("%d.%m.%Y") in html
        assert response.context["ad_object"] == ad
        assert f"Статус объявления: {ad.get_status_display()}" in html

        if client_type == "author":
            assert "Ваше объявление" in html
        else:
            assert "Ваше объявление" not in html
        if ad_status == "inactive":
            assert "Снято с публикации" in html
        if ad_status == "rejected":
            assert ad.moderation_comment in html
    else:
        assert response.context is None or "ad_object" not in response.context
        assert ad.title not in html


TINY_PNG = (
    b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
    b"\x08\x02\x00\x00\x00\x90wS\xde\x00\x00\x00\x0cIDATx\x9cc```\x00\x00"
    b"\x00\x04\x00\x01\xf6\x178U\x00\x00\x00\x00IEND\xaeB`\x82"
)


@pytest.mark.parametrize(
    (
        "is_category, title, description, size, price, city, district_or_street,"
        " phone, email, with_image, available_from, available_to"
    ),
    [
        (
            True,
            "Шапка",
            "Зимняя шапка-ушанка",
            "XL",
            Decimal("300.00"),
            "Москва",
            "Пушкина",
            "+7 (999) 123-45-67",
            "renter@example.com",
            True,
            timezone.localdate(),
            timezone.localdate() + timedelta(days=30),
        ),
        (
            False,
            "Шапка",
            "Зимняя шапка-ушанка",
            "",
            Decimal("200.00"),
            "Псков",
            "",
            "+79521181234",
            "",
            False,
            "",
            "",
        ),
    ],
)
def test_ad_create_success(
    tmp_path: Path,
    settings: settings,
    category: Category,
    auth_client: Client,
    user: User,
    is_category: bool,
    title: str,
    description: str,
    size: str,
    price: Decimal,
    city: str,
    district_or_street: str,
    phone: str,
    email: str,
    with_image: bool,
    available_from: date | str,
    available_to: date | str,
):
    url: str = reverse("ad_create")
    settings.MEDIA_ROOT = tmp_path
    data = {
        "category": category.pk if is_category else "",
        "title": title,
        "description": description,
        "size": size,
        "price": price,
        "city": city,
        "district_or_street": district_or_street,
        "phone": phone,
        "email": email,
        "available_from": available_from,
        "available_to": available_to,
    }

    if with_image:
        data["image"] = SimpleUploadedFile(
            "cool_shapka.png",
            TINY_PNG,
            content_type="image/png",
        )

    assert Ad.objects.count() == 0
    response = auth_client.post(url, data=data, follow=True)
    ad: Ad = response.context["ad_object"]
    ad_edit_url = reverse("ad_edit", kwargs={"pk": ad.pk})
    ad_delete_url = reverse("ad_delete", kwargs={"pk": ad.pk})

    html = response.content.decode()

    assert response.status_code == HTTPStatus.OK
    assert response.redirect_chain == [(ad.get_absolute_url(), HTTPStatus.FOUND)]
    assert Ad.objects.count() == 1

    assert ad.title in html
    assert ad.description in html
    assert f"{ad.author.first_name} {ad.author.last_name}" in html
    assert ad.created_at.strftime("%d.%m.%Y") in html
    assert "Ваше объявление" in html
    assert ad_edit_url in html
    assert ad_delete_url in html
    assert ad.author == user
    assert ad.status == Ad.Status.PENDING
    assert ad.is_active is True
    assert ad.price == price
    assert ad.city == city
    assert ad.phone == phone
    assert ad.email == email
    assert ad.category == (category if is_category else None)
    if ad.available_from and ad.available_to:
        assert f"с {ad.available_from.strftime('%d.%m.%Y')}" in html
        assert f"по {ad.available_to.strftime('%d.%m.%Y')}" in html

    if with_image:
        assert ad.image.name
        assert ad.image.name.startswith("clothes/")
        assert f'src="{ad.image.url}"' in html
        assert f'alt="{ad.title}"' in html

        saved_path = Path(ad.image.path)
        assert saved_path.is_file()
        assert saved_path.stat().st_size > 0
    else:
        assert not ad.image
        assert ad.image.name == ""
