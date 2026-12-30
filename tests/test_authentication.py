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
