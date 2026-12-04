from django.core.validators import MinValueValidator
from decimal import Decimal
from django.db import models
from django.forms import ModelForm
from django.db.models import CheckConstraint, Q, UniqueConstraint
# Create your models here.

class Product(models.Model):
    title = models.CharField(max_length=255, blank=False)
    price = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(Decimal("0.01"))])
    availability = models.BooleanField(default=False)
    product_url = models.URLField(max_length=500)
    image_url = models.URLField(max_length=500)
    category = models.CharField(max_length=50)

    class Meta:
        constraints = [
            CheckConstraint(condition=Q(price__gt=0), name='price_positive'),
            UniqueConstraint(fields=['product_url'], name="unique_product_url"),
        ]

    def __str__(self):
        return self.title


class ProductForm(ModelForm):
    class Meta:
        model = Product
        fields = "__all__"