from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_http_methods, require_POST

from accounts.decorators import admin_or_superuser_required
from products.forms import ProductCommentForm, ProductForm
from products.models import Product


@require_http_methods(["GET"])
def get_products(request):
    category = request.GET.get("category", "")
    page_num = request.GET.get("page", "")

    products = Product.objects.order_by("title","pk")
    categories = (
        Product.objects.order_by("category")
        .values_list("category", flat=True)
        .distinct()
    )
    if category:
        products = products.filter(category=category)

    paginator = Paginator(products, 20)
    current_products = paginator.get_page(page_num)

    return render(request, 'products/product_list.html', {'products':current_products, 'categories':categories, 'category':category})

@require_http_methods(["GET"])
def product_details(request, product_id):
    try:
        product = Product.objects.get(pk=product_id)
    except Product.DoesNotExist:
        messages.error(request, "Product not found or already deleted.")
        return redirect("products:product_list")
    return _render_product_details(request, product)


def _render_product_details(request, product, comment_form=None):
    if comment_form is None and request.user.is_authenticated:
        comment_form = ProductCommentForm(user=request.user, product=product)
    return render(
        request,
        "products/product_details.html",
        {"product": product, "comment_form": comment_form},
    )


@require_POST
@login_required
def create_comment(request, product_id):
    product = get_object_or_404(Product, pk=product_id)
    form = ProductCommentForm(request.POST, user=request.user, product=product)
    if form.is_valid():
        try:
            with transaction.atomic():
                form.save()
        except IntegrityError:
            # The target may have been deleted after validation.
            form.add_error(None, "Could not post. Refresh the discussion and try again.")
        else:
            messages.success(request, "Comment posted.")
            return redirect(reverse("products:product_details", args=[product.pk]) + "#comments")

    return _render_product_details(request, product, form)


@require_http_methods(["GET", "POST"])
@admin_or_superuser_required
def update_product_details(request, product_id):
    try:
        product = Product.objects.get(pk=product_id)
        if request.method == "POST":
            form = ProductForm(request.POST,instance=product)
            if form.is_valid():
                form.save()
                title = form.cleaned_data['title']
                messages.success(request, f"{title} updated successfully")
                return redirect("products:product_list")
        elif request.method == "GET":
            form = ProductForm(instance=product)
    except Product.DoesNotExist:
        messages.error(request, "Product not found or already deleted.")
        return redirect("products:product_list")
    
    return render(request, "products/product_form.html",{"form": form})

@require_http_methods(["POST"])
@admin_or_superuser_required
def delete_product(request, product_id):
    try:
        product = Product.objects.get(pk=product_id)
        title = product.title
        product.delete()
        messages.success(request, f"{title} deleted successfully")
    except Product.DoesNotExist:
        messages.error(request, "Product not found or already deleted.")

    return redirect("products:product_list")
