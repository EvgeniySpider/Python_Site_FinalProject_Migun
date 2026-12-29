from http import HTTPStatus

import pytest
from django.test import Client
from django.urls import reverse

from ads.models import Ad


@pytest.mark.django_db
def test_home_for_anonymous_user(
    approved_ad: Ad, pending_ad: Ad, inactive_ad, anon_client: Client
):
    url: str = reverse("home")
    response = anon_client.get(url)

    assert response.status_code == HTTPStatus.OK
    assert "Вход".encode() in response.content
    assert "Регистрация".encode() in response.content
    assert "Вечернее платье".encode() in response.content
    assert "Зимнее пальто".encode() not in response.content
    assert "Балахон «Гуси»".encode() not in response.content
    assert "Заявки" not in response.content.decode()
    assert "Личный кабинет".encode() not in response.content
    assert "Выход".encode() not in response.content


@pytest.mark.django_db
def test_home_for_authenticated_user(
    approved_ad: Ad, pending_ad: Ad, inactive_ad, auth_client: Client
):
    url: str = reverse("home")
    response = auth_client.get(url)

    assert response.status_code == HTTPStatus.OK
    assert "Вход".encode() not in response.content
    assert "Регистрация".encode() not in response.content
    assert "Вечернее платье".encode() in response.content
    assert "Зимнее пальто".encode() not in response.content
    assert "Балахон «Гуси»".encode() not in response.content
    assert "Заявки".encode() in response.content
    assert "Личный кабинет".encode() in response.content
    assert "Выход".encode() in response.content
