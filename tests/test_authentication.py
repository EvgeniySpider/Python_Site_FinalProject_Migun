from http import HTTPStatus

import pytest
from django.test import Client
from django.urls import reverse

from users.forms import CustomLoginForm, CustomUserCreationForm
from users.models import User


def test_login_page_get(anon_client: Client):
    url: str = reverse("login")
    response = anon_client.get(url)

    assert response.status_code == HTTPStatus.OK
    assert "Вход в аккаунт".encode() in response.content
    assert "Имя пользователя".encode() in response.content
    assert "Пароль".encode() in response.content
    assert isinstance(response.context["form"], CustomLoginForm)

    form: CustomLoginForm = response.context["form"]
    assert form.fields.keys() == {"username", "password"}


def test_registration_page_get(anon_client: Client):
    url: str = reverse("register")

    response = anon_client.get(url)

    assert response.status_code == HTTPStatus.OK
    assert "Регистрация нового пользователя".encode() in response.content
    assert "Имя пользователя".encode() in response.content
    assert "Электронная почта".encode() in response.content
    assert "Имя".encode() in response.content
    assert "Фамилия".encode() in response.content
    assert "Пароль".encode() in response.content
    assert "Подтверждение пароля".encode() in response.content
    assert isinstance(response.context["form"], CustomUserCreationForm)

    form: CustomUserCreationForm = response.context["form"]
    assert form.fields.keys() == {
        "username",
        "email",
        "first_name",
        "last_name",
        "password1",
        "password2",
    }


@pytest.mark.django_db
@pytest.mark.parametrize(
    "form_data, exp_username, exp_first_name, exp_last_name, exp_email",
    [
        (
            {
                "username": "test_user",
                "email": "test_email@mail.ru",
                "first_name": "user",
                "last_name": "userov",
                "password1": "12345ABCDEF@!PP",
                "password2": "12345ABCDEF@!PP",
            },
            "test_user",
            "user",
            "userov",
            "test_email@mail.ru",
        ),
        (
            {
                "username": "test_user_minimal",
                "email": "TEST_email_minimal@mail.ru",
                "first_name": "",
                "last_name": "",
                "password1": "12345ABCDEF@!PP",
                "password2": "12345ABCDEF@!PP",
            },
            "test_user_minimal",
            "",
            "",
            "TEST_email_minimal@mail.ru",
        ),
    ],
)
def test_success_registration(
    anon_client: Client,
    form_data: dict,
    exp_username: str,
    exp_first_name: str,
    exp_last_name: str,
    exp_email: str,
):
    url: str = reverse("register")
    response = anon_client.post(url, data=form_data, follow=True)

    assert response.status_code == HTTPStatus.OK
    assert response.redirect_chain == [(reverse("home"), HTTPStatus.FOUND)]

    user = User.objects.get(username=exp_username)
    assert user.first_name == exp_first_name
    assert user.last_name == exp_last_name
    assert user.email == exp_email
    assert user.check_password(form_data["password1"])
    assert response.context["user"].is_authenticated
    assert f"Личный кабинет ({exp_username})".encode() in response.content


def test_success_login(anon_client: Client, user: User):
    url: str = reverse("login")
    data = {"username": user.username, "password": "StrongPassword123!"}

    response = anon_client.post(url, data=data, follow=True)
    assert response.status_code == HTTPStatus.OK
    assert response.redirect_chain == [(reverse("home"), HTTPStatus.FOUND)]
    assert response.context["user"].is_authenticated
    assert response.context["user"].pk == user.pk
    assert user.check_password("StrongPassword123!")
    assert f"Личный кабинет ({user.username})".encode() in response.content


@pytest.mark.parametrize(
    "key, value, expected_error_field",
    (
        ("username", "", "username"),
        ("username", "renter_user", "username"),
        ("email", "", "email"),
        ("email", "renter@example.com", "email"),
        ("password1", "incorrect_password", "password2"),
        ("password2", "incorrect_password", "password2"),
        ("password2", "short", "password2"),
    ),
)
def test_unsuccessful_registration(
    anon_client: Client, key: str, value: str, expected_error_field: str, user: User
):
    url: str = reverse("register")
    data = {
        "username": "user",
        "email": "user@gmail.com",
        "first_name": "Ivan",
        "last_name": "Ivanov",
        "password1": "123456789abcdef",
        "password2": "123456789abcdef",
    }
    data[key] = value
    if value == "short":
        data["password1"] = "short"
    response = anon_client.post(url, data=data)

    assert response.status_code == HTTPStatus.OK
    assert User.objects.count() == 1
    assert expected_error_field in response.context["form"].errors


@pytest.mark.parametrize(
    "key, value",
    (
        ("username", "unexist_username"),
        ("password", "unexist_password"),
    ),
)
def test_unsuccessful_login(anon_client: Client, key: str, value: str, user: User):
    url: str = reverse("login")
    data = {"username": user.username, "password": "StrongPassword123!"}
    data[key] = value

    response = anon_client.post(url, data=data)

    assert response.status_code == HTTPStatus.OK
    assert not response.context["user"].is_authenticated
    assert "__all__" in response.context["form"].errors


def test_logout(auth_client: Client):
    url: str = reverse("logout")
    response = auth_client.post(url, follow=True)

    assert response.status_code == HTTPStatus.OK
    assert not response.context["user"].is_authenticated
    assert "Регистрация".encode() in response.content
    assert response.redirect_chain == [(reverse("home"), HTTPStatus.FOUND)]


def test_unsuccessful_logout(auth_client: Client):
    url: str = reverse("logout")
    response = auth_client.get(url, follow=True)
    assert response.status_code == HTTPStatus.METHOD_NOT_ALLOWED
    assert not response.redirect_chain


@pytest.mark.parametrize("action", ("login", "register"))
def test_redirect_authenticated_user(auth_client: Client, action: str):
    url: str = reverse(action)

    response = auth_client.get(url, follow=True)
    assert response.status_code == HTTPStatus.OK
    assert response.redirect_chain == [(reverse("home"), HTTPStatus.FOUND)]


def test_redirect_unauthorized_user(anon_client: Client):
    url_profile: str = reverse("user_profile")
    url_login: str = reverse("login")

    response = anon_client.get(url_profile, follow=True)
    assert response.status_code == HTTPStatus.OK
    assert response.redirect_chain == [
        (f"{url_login}?next={url_profile}", HTTPStatus.FOUND)
    ]


@pytest.mark.parametrize(
    (
        "first_name, last_name, patronymic, email, phone_number, "
        "city, street, house_number, apartment_number"
    ),
    (
        (
            "Евгений",
            "Петров",
            "Петрович",
            "my_mail@mail.ru",
            "+7 (999) 123-45-67",
            "Москва",
            "Расторгуевский пер.",
            "14",
            "14",
        ),
        ("", "", "", "my_mail@gmail.com", "", "", "", "", ""),
    ),
)
def test_successful_change_user_data(
    auth_client: Client,
    user: User,
    first_name: str,
    last_name: str,
    patronymic: str,
    email: str,
    phone_number: str,
    city: str,
    street: str,
    house_number: str,
    apartment_number: str,
):
    url: str = reverse("user_profile")
    data = {
        "first_name": first_name,
        "last_name": last_name,
        "patronymic": patronymic,
        "email": email,
        "phone_number": phone_number,
        "city": city,
        "street": street,
        "house_number": house_number,
        "apartment_number": apartment_number,
    }

    response = auth_client.post(url, data=data, follow=True)
    user.refresh_from_db()

    assert response.status_code == HTTPStatus.OK
    assert response.redirect_chain == [(url, HTTPStatus.FOUND)]
    assert user.first_name == first_name
    assert user.last_name == last_name
    assert user.patronymic == patronymic
    assert user.email == email
    expected_phone = "+79991234567" if phone_number else ""
    assert user.phone_number == expected_phone
    assert user.city == city
    assert user.street == street
    assert user.house_number == house_number
    assert user.apartment_number == apartment_number


@pytest.mark.parametrize(
    "key, value, expected_error_field",
    [
        ("email", "garbage", "email"),
        ("email", "author@example.com", "email"),
        ("phone_number", "garbage", "phone_number"),
        ("apartment_number", "A" * 21, "apartment_number"),
    ],
)
def test_unsuccessful_change_user_data(
    auth_client: Client,
    user: User,
    author: User,
    key: str,
    value: str,
    expected_error_field: str,
):

    url: str = reverse("user_profile")
    data = {
        "first_name": user.first_name,
        "last_name": user.last_name,
        "patronymic": user.patronymic,
        "email": user.email,
        "phone_number": user.phone_number,
        "city": user.city,
        "street": user.street,
        "house_number": user.house_number,
        "apartment_number": user.apartment_number,
    }
    data[key] = value

    response = auth_client.post(url, data=data)

    assert response.status_code == HTTPStatus.OK
    assert expected_error_field in response.context["form"].errors
    assert len(response.context["form"].errors) == 1
