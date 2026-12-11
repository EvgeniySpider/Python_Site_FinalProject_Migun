from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.mixins import UserPassesTestMixin
from django.contrib.auth.views import LoginView
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.views.generic import CreateView

from .forms import CustomUserCreationForm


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
        return response


class CustomLoginView(LoginView):
    template_name = "users/login.html"
    redirect_authenticated_user = (
        True  # Если юзер УЖЕ залогинен, не пускаем его на форму входа
    )