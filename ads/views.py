from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import ProtectedError, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views import View
from django.views.generic import DetailView

from ads.models import Ad

from .forms import CreateRentalModelForm, EditAdForm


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

        ad: Ad = form.save(commit=False)
        ad.author = request.user
        ad.status = Ad.Status.PENDING
        ad.save()

        messages.success(request, f"Вы успешно создали объявление об аренде {ad.title}")
        return redirect(ad)


class EditAdView(LoginRequiredMixin, View):
    def get(self, request, pk):
        ad = get_object_or_404(Ad, pk=pk, author=request.user)
        form = EditAdForm(instance=ad)
        return render(request, "ads/ad_form.html", {"form": form})

    def post(self, request, pk):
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
        elif "is_active" in form.changed_data:
            ad.save()
            action_text = "опубликовано" if ad.is_active else "снято с публикации"
            messages.success(request, f"Объявление «{ad.title}» {action_text}.")
        else:
            messages.info(request, "Вы не внесли никаких изменений.")

        return redirect(ad)


class DeleteAdView(LoginRequiredMixin, View):
    def get(self, request, pk):
        ad = get_object_or_404(Ad, pk=pk, author=request.user)
        return render(request, "ads/ad_confirm_delete.html", {"ad_object": ad})

    def post(self, request, pk):
        ad = get_object_or_404(Ad, pk=pk, author=request.user)
        title = ad.title
        try:
            ad.delete()
            messages.success(request, f"Объявление «{title}» успешно удалено.")
        except ProtectedError:
            ad.is_active = False
            ad.save(update_fields=["is_active"])
            messages.warning(
                request,
                f"По объявлению «{title}» уже есть оформленные сделки, поэтому оно не удалено, а снято с публикации.",
            )
        return redirect("home")
