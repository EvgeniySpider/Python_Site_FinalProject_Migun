from http import HTTPStatus

import pytest
from django.test import Client
from django.urls import reverse

from ads.models import Ad, Category


@pytest.mark.django_db
def test_home_for_anonymous_user(
    approved_ad: Ad, pending_ad: Ad, inactive_ad: Ad, anon_client: Client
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
    approved_ad: Ad, pending_ad: Ad, inactive_ad: Ad, auth_client: Client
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


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("query_params", "expected_present", "expected_absent"),
    [
        # Поиск по заголовку
        ({"q": "платье"}, ["Вечернее платье"], ["Смокинг классический"]),
        # Поиск по описанию (без учёта регистра)
        ({"q": "СВАДЬБЫ"}, ["Смокинг классический"], ["Вечернее платье"]),
        # Поиск по городу (частичное совпадение)
        ({"city": "моск"}, ["Смокинг классический"], ["Вечернее платье"]),
        # Поиск по району/улице
        ({"district": "арбат"}, ["Смокинг классический"], ["Вечернее платье"]),
        # Диапазон цен
        (
            {"min_price": "1500", "max_price": "3000"},
            ["Смокинг классический"],
            ["Вечернее платье"],
        ),
        # Комбинация нескольких фильтров сразу
        (
            {
                "q": "платье",
                "city": "Калининград",
                "min_price": "500",
                "max_price": "1500",
            },
            ["Вечернее платье"],
            ["Смокинг классический"],
        ),
        # Поиск, по которому ничего нет
        (
            {"q": "несуществующий_товар"},
            [],
            ["Вечернее платье", "Смокинг классический"],
        ),
    ],
)
def test_home_search_filters(
    approved_ad: Ad,
    second_approved_ad: Ad,
    anon_client: Client,
    query_params: dict[str, str],
    expected_present: list[str],
    expected_absent: list[str],
):
    url = reverse("home")
    response = anon_client.get(url, data=query_params)

    assert response.status_code == HTTPStatus.OK
    html = response.content.decode()
    for title in expected_present:
        assert title in html
    for title in expected_absent:
        assert title not in html


@pytest.mark.django_db
def test_home_filter_by_category(
    approved_ad: Ad,
    second_approved_ad: Ad,
    category: Category,
    anon_client: Client,
):
    url = reverse("home")
    response = anon_client.get(url, data={"category": category.pk})

    assert response.status_code == HTTPStatus.OK
    assert list(response.context["ads"]) == [approved_ad]


@pytest.mark.django_db
def test_home_invalid_price_range_shows_error(
    approved_ad: Ad,
    anon_client: Client,
):
    url = reverse("home")
    response = anon_client.get(url, data={"min_price": "2000", "max_price": "500"})

    assert response.status_code == HTTPStatus.OK
    form = response.context["search_form"]
    assert not form.is_valid()
    assert list(form.non_field_errors()) == [
        "Цена «от» не может быть больше цены «до»."
    ]
    assert "Цена «от» не может быть больше цены «до»." in response.content.decode()
