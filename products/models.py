from django.conf import settings
from django.core.validators import MaxLengthValidator
from django.db import models
from django.db.models import UniqueConstraint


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


class ProductComment(models.Model):
    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, related_name="comments"
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="product_comments",
    )
    content = models.TextField(max_length=2000, validators=[MaxLengthValidator(2000)])
    parent = models.ForeignKey(
        "self", on_delete=models.CASCADE, related_name="replies", null=True, blank=True
    )
    root = models.ForeignKey(
        "self",
        on_delete=models.CASCADE,
        related_name="thread_replies",
        null=True,
        blank=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=(
                    models.Q(parent__isnull=True, root__isnull=True)
                    | models.Q(parent__isnull=False, root__isnull=False)
                ),
                name="comment_parent_root_pair",
            ),
            models.CheckConstraint(
                condition=(
                    ~models.Q(parent=models.F("id")) & ~models.Q(root=models.F("id"))
                ),
                name="comment_no_self_reference",
            ),
        ]
