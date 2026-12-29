from django import forms
from django.utils import timezone

from ads.models import Ad
from core.mixins import BootstrapFormMixin

from .models import RentalRequest, Review


class RentalRequestForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = RentalRequest
        fields = (
            "start_date",
            "end_date",
            "quantity",
            "delivery_type",
            "delivery_address",
            "renter_phone",
            "comment",
        )
        widgets = {
            "start_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "end_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "comment": forms.Textarea(attrs={"rows": 4}),
        }

    def __init__(self, *args, ad: Ad | None = None, **kwargs):
        self.ad = ad
        super().__init__(*args, **kwargs)

        today = timezone.localdate()
        if self.ad:
            min_date = (
                max(today, self.ad.available_from) if self.ad.available_from else today
            )
            self.fields["start_date"].widget.attrs["min"] = min_date.isoformat()
            self.fields["end_date"].widget.attrs["min"] = min_date.isoformat()

            if self.ad.available_to and min_date <= self.ad.available_to:
                max_str = self.ad.available_to.isoformat()
                self.fields["start_date"].widget.attrs["max"] = max_str
                self.fields["end_date"].widget.attrs["max"] = max_str

    def clean(self):
        cleaned_data = super().clean()
        start_date = cleaned_data.get("start_date")
        end_date = cleaned_data.get("end_date")

        if start_date and start_date < timezone.localdate():
            self.add_error("start_date", "Нельзя выбрать дату в прошлом.")

        if self.ad and start_date and end_date:
            if self.ad.available_from and start_date < self.ad.available_from:
                self.add_error(
                    "start_date",
                    f"Вещь доступна только с {self.ad.available_from:%d.%m.%Y}.",
                )
            if self.ad.available_to and end_date > self.ad.available_to:
                self.add_error(
                    "end_date",
                    f"Вещь доступна только по {self.ad.available_to:%d.%m.%Y}.",
                )
        return cleaned_data


class ReviewForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Review
        fields = ("review_title", "review_text", "rating")
        widgets = {"review_text": forms.Textarea(attrs={"rows": 4})}
