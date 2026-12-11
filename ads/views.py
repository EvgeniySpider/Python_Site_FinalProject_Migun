from django.db.models import Q
from django.shortcuts import render
from django.views import View
from django.views.generic import DetailView

from ads.models import Ad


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
