from django.db import models
from django.db.models import UniqueConstraint
from django.forms import ModelForm


class Product(models.Model):
    title = models.CharField(max_length=255, blank=False)
    price = models.CharField(max_length=50)
    availability = models.CharField(max_length=255)
    product_url = models.URLField(max_length=500)
    image_url = models.URLField(max_length=500)
    category = models.CharField(max_length=100)
    rating = models.CharField(max_length=10, blank=True)
    description = models.TextField(blank=True)
    upc = models.CharField(max_length=32, blank=True)
    product_type = models.CharField(max_length=50, blank=True)
    price_excl_tax = models.CharField(max_length=50, blank=True)
    price_incl_tax = models.CharField(max_length=50, blank=True)
    tax = models.CharField(max_length=50, blank=True)
    number_of_reviews = models.CharField(max_length=20, blank=True)

    class Meta:
        constraints = [
            UniqueConstraint(fields=['product_url'], name="unique_product_url"),
        ]

    def __str__(self):
        return self.title


class ProductForm(ModelForm):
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