from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db import DatabaseError, IntegrityError, transaction
from django.db.models import Count
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_http_methods, require_POST

from accounts.decorators import admin_or_superuser_required, is_admin_or_superuser
from products.forms import ProductCommentForm, ProductForm
from products.models import Product, ProductComment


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


def _can_delete_comment(user, comment):
    return is_admin_or_superuser(user) or (
        user.is_authenticated and user.pk == comment.user_id
    )


def _render_product_details(request, product, comment_form=None):
    if comment_form is None and request.user.is_authenticated:
        comment_form = ProductCommentForm(user=request.user, product=product)
    discussions = (
        product.comments.filter(parent__isnull=True)
        .select_related("user")
        .annotate(reply_count=Count("thread_replies"))
        .order_by("-created_at", "-pk")
    )
    page = Paginator(discussions, 20).get_page(request.GET.get("page"))
    for comment in page:
        comment.can_delete = _can_delete_comment(request.user, comment)
    return render(
        request,
        "products/product_details.html",
        {
            "product": product,
            "comment_form": comment_form,
            "discussions": page,
            "comment_page": page.number,
        },
    )


@require_http_methods(["GET"])
def comment_replies(request, product_id, root_id):
    root = get_object_or_404(
        ProductComment, pk=root_id, product_id=product_id, parent__isnull=True
    )
    replies = (
        root.thread_replies.filter(product_id=product_id)
        .select_related("user", "parent__user")
        .order_by("created_at", "pk")
    )
    for reply in replies:
        reply.can_delete = _can_delete_comment(request.user, reply)
    return render(
        request,
        "products/_comment_replies.html",
        {"replies": replies, "comment_page": _comment_page(request)},
    )


def _comment_page(request):
    page = request.GET.get("page", "1")
    return page if page.isdecimal() else "1"


def _discussion_redirect(request, product_id, root_id=None):
    url = reverse("products:product_details", args=[product_id])
    anchor = f"thread-{root_id}" if root_id else "comments"
    return redirect(f"{url}?page={_comment_page(request)}#{anchor}")


@require_POST
@login_required
def create_comment(request, product_id):
    product = get_object_or_404(Product, pk=product_id)
    form = ProductCommentForm(request.POST, user=request.user, product=product)
    if form.is_valid():
        try:
            with transaction.atomic():
                comment = form.save()
        except IntegrityError:
            # The target may have been deleted after validation.
            form.add_error(None, "Could not post. Refresh the discussion and try again.")
        else:
            messages.success(request, "Comment posted.")
            if comment.root_id:
                return _discussion_redirect(request, product.pk, comment.root_id)
            return redirect(reverse("products:product_details", args=[product.pk]) + "#comments")

    return _render_product_details(request, product, form)


@require_POST
@login_required
def delete_comment(request, product_id, comment_id):
    try:
        with transaction.atomic():
            comment = get_object_or_404(
                ProductComment, pk=comment_id, product_id=product_id
            )
            if not _can_delete_comment(request.user, comment):
                raise PermissionDenied
            root_id = comment.root_id
            # Delete this branch only. Sibling replies share the same root.
            comment.delete()
    except DatabaseError:
        messages.error(request, "Could not delete the comment. Please try again.")
        return _discussion_redirect(request, product_id)

    messages.success(request, "Comment and its replies deleted.")
    return _discussion_redirect(request, product_id, root_id)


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
