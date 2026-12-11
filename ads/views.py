from django.shortcuts import render
from django.views import View

from ads.models import Ad


class AdListView(View):
    def get(self, request):
        ads = Ad.objects.filter(
            status=Ad.Status.APPROVED,
            is_active=True,
        ).select_related("author", "category")
        return render(request, "home.html", {"ads": ads})
