from django import forms

from core.mixins import BootstrapFormMixin

from .models import Ad


class CreateRentalModelForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        widgets = {
            "available_from": forms.DateInput(
                attrs={"type": "date"}, format="%Y-%m-%d"
            ),
            "available_to": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "description": forms.Textarea(attrs={"rows": 4}),
        }
        model = Ad
        fields = (
            "category",
            "title",
            "description",
            "size",
            "price",
            "city",
            "district_or_street",
            "phone",
            "email",
            "image",
            "available_from",
            "available_to",
        )


class EditAdForm(CreateRentalModelForm):
    class Meta(CreateRentalModelForm.Meta):
        fields = CreateRentalModelForm.Meta.fields + ("is_active",)
