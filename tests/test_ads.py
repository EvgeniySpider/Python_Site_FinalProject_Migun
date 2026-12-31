from http import HTTPStatus

import pytest
from django.test import Client
from django.utils.formats import number_format

from ads.models import Ad
from rentals.models import Review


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


@pytest.mark.parametrize("status", ("PENDING", "APPROVED", "REJECTED"))
def test_review_on_ad_page(
    author_client: Client, submitted_review: Review, status: str
):
    url: str = submitted_review.ad.get_absolute_url()

    submitted_review.status = Review.Status.__dict__[status]
    submitted_review.save()
    submitted_review.refresh_from_db()

    response = author_client.get(url)
    html = response.content.decode()
    assert response.status_code == HTTPStatus.OK

    if submitted_review.status == Review.Status.APPROVED:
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
