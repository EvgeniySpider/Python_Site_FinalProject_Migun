from django.urls import path

from .views import AdDetailView, CreateAdView, DeleteAdView, EditAdView, MyAdsView

urlpatterns = [
    path("edit/<int:pk>/", EditAdView.as_view(), name="ad_edit"),
    path("my/", MyAdsView.as_view(), name="my_ads"),
    path("delete/<int:pk>/", DeleteAdView.as_view(), name="ad_delete"),
    path("<slug:category_slug>/<int:pk>/", AdDetailView.as_view(), name="ad_detail"),
    path("<int:pk>/", AdDetailView.as_view(), name="ad_detail_short"),
    path("create_rental/", CreateAdView.as_view(), name="ad_create"),
]
