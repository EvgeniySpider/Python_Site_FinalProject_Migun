from django.http import HttpRequest

from ads.models import Ad

from .models import RentalRequest, Review


def notifications_counts(request: HttpRequest):
    if not request.user.is_authenticated:
        return {}

    pending_requests_count = RentalRequest.objects.filter(
        ad__author=request.user,
        status=RentalRequest.Status.PENDING,
    ).count()

    pending_moderation_count = 0
    if request.user.is_moderator:
        pending_moderation_count = Ad.objects.filter(
            status=Ad.Status.PENDING,
            is_active=True,
        ).count()
        pending_moderation_count += Review.objects.filter(
            status=Review.Status.PENDING
        ).count()

    return {
        "pending_requests_count": pending_requests_count,
        "pending_moderation_count": pending_moderation_count,
    }
