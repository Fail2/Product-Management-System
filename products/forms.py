from django import forms
from django.core.exceptions import PermissionDenied

from .models import Product, ProductComment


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


class ProductCommentForm(forms.ModelForm):
    class Meta:
        model = ProductComment
        fields = ["content"]
        widgets = {
            "content": forms.Textarea(attrs={
                "rows": 3,
                "class": "w-full rounded-lg border border-slate-300 p-3 focus:ring-2 focus:ring-indigo-500",
            }),
        }

    def __init__(self, *args, user, product, **kwargs):
        super().__init__(*args, **kwargs)
        if not user.is_authenticated:
            raise PermissionDenied

        if self.instance.pk is None:
            self.instance.user = user
            self.instance.product = product
            self.fields["parent_id"] = forms.IntegerField(
                required=False, min_value=1, max_value=2**63 - 1,
                widget=forms.HiddenInput,
            )
        elif (
            self.instance.user_id != user.pk
            or self.instance.product_id != product.pk
        ):
            raise PermissionDenied

    def clean_parent_id(self):
        parent_id = self.cleaned_data["parent_id"]
        if parent_id is None:
            self.instance.parent = None
            self.instance.root = None
            return None

        try:
            parent = self.instance.product.comments.only("id", "root_id").get(
                pk=parent_id
            )
        except ProductComment.DoesNotExist as error:
            raise forms.ValidationError("The selected comment is unavailable.") from error

        self.instance.parent = parent
        self.instance.root_id = parent.root_id or parent.pk
        return parent_id

    def save(self, commit=True):
        comment = super().save(commit=False)
        if commit:
            if comment.pk is None:
                comment.save()
            else:
                comment.save(update_fields=["content", "updated_at"])
        return comment
