from django import forms
from django.core.exceptions import ValidationError

from core.mixins import BootstrapFormMixin

from .models import Ad, Category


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


class AdSearchForm(BootstrapFormMixin, forms.Form):
    q = forms.CharField(
        required=False,
        label="Ключевые слова",
        widget=forms.TextInput(
            attrs={"placeholder": "Поиск по названию или описанию..."}
        ),
    )
    category = forms.ModelChoiceField(
        queryset=Category.objects.all(),
        required=False,
        empty_label="Все категории",
        label="Категория",
    )
    city = forms.CharField(
        required=False,
        label="Город",
        widget=forms.TextInput(
            attrs={"placeholder": "Например: Калининград", "list": "cities-list"}
        ),
    )
    district = forms.CharField(
        required=False,
        label="Район / улица",
        widget=forms.TextInput(attrs={"placeholder": "Район или улица"}),
    )
    min_price = forms.DecimalField(
        required=False,
        min_value=0,
        label="Цена от (₽)",
        widget=forms.NumberInput(attrs={"placeholder": "От"}),
    )
    max_price = forms.DecimalField(
        required=False,
        min_value=0,
        label="Цена до (₽)",
        widget=forms.NumberInput(attrs={"placeholder": "До"}),
    )

    def clean(self):
        cleaned_data = super().clean()
        min_price = cleaned_data.get("min_price")
        max_price = cleaned_data.get("max_price")
        if min_price is not None and max_price is not None and min_price > max_price:
            raise ValidationError("Цена «от» не может быть больше цены «до».")
        return cleaned_data
