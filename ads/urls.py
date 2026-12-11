from django.urls import path

from .views import AdDetailView

urlpatterns = [
    path("<slug:category_slug>/<int:pk>/", AdDetailView.as_view(), name="ad_detail"),
    path("<int:pk>/", AdDetailView.as_view(), name="ad_detail_short"),
]
