from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Q
from django.shortcuts import redirect, render
from django.views import View
from django.views.generic import DetailView

from ads.models import Ad

from .forms import CreateRentalModelForm


class AdListView(View):
    def get(self, request):
        ads = Ad.objects.filter(
            status=Ad.Status.APPROVED,
            is_active=True,
        ).select_related("author", "category")
        return render(request, "home.html", {"ads": ads})


class AdDetailView(DetailView):
    model = Ad
    context_object_name = "ad_object"

    def get_queryset(self):
        qs = Ad.objects.select_related("author", "category").prefetch_related(
            "reviews__author"
        )
        user = self.request.user
        if user.is_authenticated:
            if user.is_moderator:
                return qs
            return qs.filter(
                Q(status=Ad.Status.APPROVED, is_active=True) | Q(author=user)
            )
        return qs.filter(status=Ad.Status.APPROVED, is_active=True)


class CreateAdView(LoginRequiredMixin, View):
    def get(self, request):
        user = request.user

        initial_data = {
            "city": user.city,
            "district_or_street": user.street,
            "phone": user.phone_number,
            "email": user.email,
        }

        form = CreateRentalModelForm(initial=initial_data)

        return render(request, "ads/ad_form.html", {"form": form})

    def post(self, request):
        form = CreateRentalModelForm(request.POST, request.FILES)

        if not form.is_valid():
            messages.error(
                request, "Пожалуйста, исправьте ошибки в форме и повторите попытку"
            )
            return render(request, "ads/ad_form.html", {"form": form})

        ad = form.save(commit=False)
        ad.author = request.user
        ad.status = Ad.Status.PENDING
        ad.save()

        messages.success(request, f"Вы успешно создали объявление об аренде {ad.title}")
        return redirect(ad)
