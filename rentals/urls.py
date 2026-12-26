from django.urls import path

from .views import (
    ModerationView,
    RentalRequestListView,
    RentalRequestView,
    ReviewView,
    DeleteUpdateReviewView,
)

urlpatterns = [
    path("moderate/", ModerationView.as_view(), name="ad_moderate"),
    path(
        "request_list/",
        RentalRequestListView.as_view(),
        name="ad_incoming_requests",
    ),
    path(
        "request_list/<int:pk>/",
        RentalRequestListView.as_view(),
        name="ad_incoming_request_action",
    ),
    path("moderation/<int:pk>/", ModerationView.as_view(), name="ad_moderate_action"),
    path("request/<int:pk>/", RentalRequestView.as_view(), name="ad_request"),
    path("review/<int:pk>/", ReviewView.as_view(), name="leave_review"),
    path('review_update_or_delete/<int:pk>/', DeleteUpdateReviewView.as_view(), name='review_update_or_delete')
]
