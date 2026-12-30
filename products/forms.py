from django import forms

from .models import Product


class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = [
            "title",
            "price",
            "availability",
            "product_url",
            "image_url",
            "category",
        ]
