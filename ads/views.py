import logging

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Prefetch, ProtectedError, Q
from django.http import HttpRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.views import View
from django.views.generic import DetailView

from ads.models import Ad
from rentals.models import Review

from .forms import AdSearchForm, CreateRentalModelForm, EditAdForm

logger = logging.getLogger(__name__)


class AdListView(View):
    def get(self, request):
        base_qs = Ad.objects.filter(
            status=Ad.Status.APPROVED,
            is_active=True,
        )
        ads = base_qs.select_related("author", "category")

        form = AdSearchForm(request.GET)
        if form.is_valid():
            data = form.cleaned_data
            if data.get("q"):
                ads = ads.filter(
                    Q(title__icontains=data["q"]) | Q(description__icontains=data["q"])
                )
            if data.get("category"):
                ads = ads.filter(category=data["category"])
            if data.get("city"):
                ads = ads.filter(city__icontains=data["city"])
            if data.get("district"):
                ads = ads.filter(district_or_street__icontains=data["district"])
            if data.get("min_price") is not None:
                ads = ads.filter(price__gte=data["min_price"])
            if data.get("max_price") is not None:
                ads = ads.filter(price__lte=data["max_price"])

        cities = base_qs.values_list("city", flat=True).distinct().order_by("city")
        return render(
            request,
            "home.html",
            {"ads": ads, "search_form": form, "cities": cities},
        )


class AdDetailView(DetailView):
    model = Ad
    context_object_name = "ad_object"

    def get_queryset(self):
        user = self.request.user

        # 1. Фильтр отзывов: одобренные видят все, свои — автор, все — модератор
        if user.is_authenticated:
            if user.is_moderator:
                reviews_qs = Review.objects.all()
            else:
                reviews_qs = Review.objects.filter(
                    Q(status=Review.Status.APPROVED) | Q(author=user)
                )
        else:
            reviews_qs = Review.objects.filter(status=Review.Status.APPROVED)

        reviews_qs = reviews_qs.select_related("author")

        # 2. Основной запрос объявлений + прикрепление отфильтрованных отзывов
        qs = Ad.objects.select_related("author", "category").prefetch_related(
            Prefetch("reviews", queryset=reviews_qs, to_attr="visible_reviews")
        )

        if user.is_authenticated:
            if user.is_moderator:
                return qs
            return qs.filter(
                Q(status=Ad.Status.APPROVED, is_active=True) | Q(author=user)
            )
        return qs.filter(status=Ad.Status.APPROVED, is_active=True)


class CreateAdView(LoginRequiredMixin, View):
    def get(self, request: HttpRequest):
        user = request.user

        initial_data = {
            "city": user.city,
            "district_or_street": user.street,
            "phone": user.phone_number,
            "email": user.email,
        }

        form = CreateRentalModelForm(initial=initial_data)

        return render(request, "ads/ad_form.html", {"form": form})

    def post(self, request: HttpRequest):
        form = CreateRentalModelForm(request.POST, request.FILES)

        if not form.is_valid():
            messages.error(
                request, "Пожалуйста, исправьте ошибки в форме и повторите попытку"
            )
            return render(request, "ads/ad_form.html", {"form": form})

        ad: Ad = form.save(commit=False)
        ad.author = request.user
        ad.status = Ad.Status.PENDING
        ad.save()

        messages.success(request, f"Вы успешно создали объявление об аренде {ad.title}")
        logger.info(
            "Создано объявление #%s «%s» автором %s",
            ad.pk,
            ad.title,
            request.user.username,
        )
        return redirect(ad)


class EditAdView(LoginRequiredMixin, View):
    def get(self, request: HttpRequest, pk: int):
        ad = get_object_or_404(Ad, pk=pk, author=request.user)
        form = EditAdForm(instance=ad)
        return render(request, "ads/ad_form.html", {"form": form})

    def post(self, request: HttpRequest, pk: int):
        ad = get_object_or_404(Ad, pk=pk, author=request.user)
        form = EditAdForm(request.POST, request.FILES, instance=ad)

        if not form.is_valid():
            messages.error(
                request, "Пожалуйста, исправьте ошибки в форме и повторите попытку"
            )
            return render(request, "ads/ad_form.html", {"form": form})

        ad: Ad = form.save(commit=False)

        if ad.status == Ad.Status.REJECTED or (set(form.changed_data) - {"is_active"}):
            ad.status = Ad.Status.PENDING
            ad.moderation_comment = ""
            ad.save()
            messages.success(request, "Объявление обновлено и отправлено на модерацию.")
            logger.info(
                "Обновлено объявление #%s арендодателем %s (status=%s) и отправлено на модерацию",
                ad.pk,
                request.user.username,
                ad.status,
            )
        elif "is_active" in form.changed_data:
            ad.save()
            action_text = "опубликовано" if ad.is_active else "снято с публикации"
            messages.success(request, f"Объявление «{ad.title}» {action_text}.")
            logger.info(
                "Объявление #%s %s арендодателем %s (status=%s)",
                ad.pk,
                action_text,
                request.user.username,
                ad.status,
            )
        else:
            messages.info(request, "Вы не внесли никаких изменений.")

        return redirect(ad)


class DeleteAdView(LoginRequiredMixin, View):
    def get(self, request: HttpRequest, pk: int):
        ad = get_object_or_404(Ad, pk=pk, author=request.user)
        return render(request, "ads/ad_confirm_delete.html", {"ad_object": ad})

    def post(self, request: HttpRequest, pk: int):
        ad = get_object_or_404(Ad, pk=pk, author=request.user)
        title = ad.title
        try:
            ad.delete()
            messages.success(request, f"Объявление «{title}» успешно удалено.")
            logger.info(
                "Удалено объявление #%s «%s» автором %s",
                pk,
                title,
                request.user.username,
            )
        except ProtectedError:
            ad.is_active = False
            ad.save(update_fields=["is_active"])
            messages.warning(
                request,
                f"По объявлению «{title}» уже есть оформленные сделки, поэтому оно не удалено, а снято с публикации.",
            )
            logger.warning(
                "Объявление #%s нельзя удалить (есть сделки), снято с публикации", ad.pk
            )
        return redirect("home")


class MyAdsView(LoginRequiredMixin, View):
    def get(self, request: HttpRequest):
        ads = Ad.objects.filter(author=request.user).select_related("category")

        current_filter = request.GET.get("filter", "all")

        if current_filter == "active":
            ads = ads.filter(status=Ad.Status.APPROVED, is_active=True)
        elif current_filter == "pending":
            ads = ads.filter(status=Ad.Status.PENDING)
        elif current_filter == "rejected":
            ads = ads.filter(status=Ad.Status.REJECTED)
        elif current_filter == "inactive":
            ads = ads.filter(is_active=False)

        context = {"ads": ads, "current_filter": current_filter}

        return render(request, "ads/my_ads.html", context)
