from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.http import HttpRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.views import View

from ads.models import Ad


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
