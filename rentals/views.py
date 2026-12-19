from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied
from django.http import HttpRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.views import View

from ads.models import Ad

from .forms import RentalRequestForm
from .models import RentalRequest


class ModerationView(View):
    def dispatch(self, request: HttpRequest, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect("login")
        if not request.user.is_moderator:
            raise PermissionDenied
        return super().dispatch(request, *args, **kwargs)

    def get(self, request: HttpRequest, pk: int | None = None):
        if pk is not None:
            return redirect("ad_moderate")

        ads = (
            Ad.objects.filter(status=Ad.Status.PENDING, is_active=True)
            .select_related("author", "category")
            .order_by("created_at")
        )
        return render(request, "rentals/moderate.html", {"ads": ads})

    def post(self, request: HttpRequest, pk: int | None = None):
        if pk is None:
            return redirect("ad_moderate")

        ad = get_object_or_404(Ad, pk=pk, status=Ad.Status.PENDING)
        action = request.POST.get("action")

        if action == "approve":
            ad.status = Ad.Status.APPROVED
            ad.moderation_comment = ""
            ad.save(update_fields=["status", "moderation_comment", "updated_at"])
            messages.success(
                request, f"Объявление «{ad.title}» одобрено и опубликовано."
            )
        elif action == "reject":
            comment = request.POST.get("comment", "").strip()
            if not comment:
                messages.warning(
                    request, "Необходимо указать причину отказа при отклонении."
                )
                return redirect("ad_moderate")

            ad.status = Ad.Status.REJECTED
            ad.moderation_comment = comment
            ad.save(update_fields=["status", "moderation_comment", "updated_at"])
            messages.warning(request, f"Объявление «{ad.title}» отклонено.")

        return redirect("ad_moderate")


class RentalRequestView(LoginRequiredMixin, View):
    def get(self, request: HttpRequest, pk: int):
        ad = get_object_or_404(Ad, pk=pk, status=Ad.Status.APPROVED, is_active=True)
        if ad.author == request.user:
            messages.warning(request, "Вы не можете забронировать своё объявление")
            return redirect(ad)

        initial_data = {
            "renter_phone": request.user.phone_number,
            "delivery_address": request.user.get_full_address(),
        }

        form = RentalRequestForm(initial=initial_data, ad=ad)

        context = {"form": form, "ad": ad}
        return render(request, "rentals/request.html", context)

    def post(self, request: HttpRequest, pk: int):
        ad = get_object_or_404(Ad, pk=pk, status=Ad.Status.APPROVED, is_active=True)
        if ad.author == request.user:
            messages.warning(request, "Вы не можете забронировать своё объявление")
            return redirect(ad)

        form = RentalRequestForm(request.POST, ad=ad)

        if not form.is_valid():
            messages.error(
                request, "Пожалуйста, исправьте ошибки в форме и повторите попытку"
            )
            context = {"form": form, "ad": ad}
            return render(request, "rentals/request.html", context)

        rental_request: RentalRequest = form.save(commit=False)
        rental_request.ad = ad
        rental_request.renter = request.user
        rental_request.status = RentalRequest.Status.PENDING

        rental_request.save()
        messages.success(
            request, f'Заявка о бронировании "{ad.title}" успешно отправлена'
        )

        return redirect("home")


class RentalRequestListView(LoginRequiredMixin, View):
    def get(self, request: HttpRequest, pk: int | None = None):
        if pk is not None:
            return redirect("ad_incoming_requests")

        incoming_requests = RentalRequest.objects.filter(
            ad__author=request.user, status=RentalRequest.Status.PENDING
        ).select_related("ad", "renter")

        return render(
            request, "rentals/request_list.html", {"requests": incoming_requests}
        )

    def post(self, request: HttpRequest, pk: int | None = None):
        if pk is None:
            return redirect("ad_incoming_requests")

        request.POST.get("decision")

        return redirect("ad_incoming_requests")
