from django.urls import path

from .views import ModerationView, RentalRequestView

urlpatterns = [
    path("moderate/", ModerationView.as_view(), name="ad_moderate"),
    path("moderation/<int:pk>/", ModerationView.as_view(), name="ad_moderate_action"),
    path("request/<int:pk>", RentalRequestView.as_view(), name="ad_request"),
]
