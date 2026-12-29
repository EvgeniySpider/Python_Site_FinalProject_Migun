import logging

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib.auth.views import LoginView
from django.shortcuts import redirect, render
from django.urls import reverse_lazy
from django.views import View
from django.views.generic import CreateView

from .forms import CustomLoginForm, CustomUserCreationForm, UserDataForm

logger = logging.getLogger(__name__)


class SignUpView(UserPassesTestMixin, CreateView):
    form_class = CustomUserCreationForm
    success_url = reverse_lazy("home")
    template_name = "users/register.html"

    def test_func(self):
        # Доступ разрешен ТОЛЬКО анонимным пользователям (неавторизованным)
        return not self.request.user.is_authenticated

    def handle_no_permission(self):
        # Если пользователь УЖЕ залогинен — кидаем его на главную страницу
        return redirect("home")

    def form_valid(self, form):
        response = super().form_valid(form)
        login(self.request, self.object)
        messages.success(self.request, f"Добро пожаловать, {self.object.username}!")
        logger.info(
            "Зарегистрирован новый пользователь: %s (id=%s)",
            self.object.username,
            self.object.pk,
        )
        return response


class CustomLoginView(LoginView):
    authentication_form = CustomLoginForm
    template_name = "users/login.html"
    redirect_authenticated_user = (
        True  # Если юзер УЖЕ залогинен, не пускаем его на форму входа
    )


class UserDataView(LoginRequiredMixin, View):
    def get(self, request):
        form = UserDataForm(instance=request.user)
        return render(request, "users/user_profile.html", {"form": form})

    def post(self, request):
        # Передаем и данные из формы, и экземпляр, который надо обновить
        form = UserDataForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Данные в профиле успешно обновлены!")
            logger.info(
                "Пользователь %s обновил следующие данные в своём профиле: %s",
                request.user.username,
                form.changed_data,
            )
            return redirect("user_profile")

        messages.error(request, "Пожалуйста, исправьте ошибки в форме.")
        logger.debug(
            "Пользователь %s пытался обновить свой профиль (ошибки в форме)",
            request.user.username,
        )
        return render(request, "users/user_profile.html", {"form": form})
