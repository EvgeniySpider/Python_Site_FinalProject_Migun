from django.urls import path

from .views import ModerationView

urlpatterns = [
    path("moderate/", ModerationView.as_view(), name="ad_moderate"),
    path("moderation/<int:pk>/", ModerationView.as_view(), name="ad_moderate_action"),
]
