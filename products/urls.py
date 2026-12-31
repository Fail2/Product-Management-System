from django.urls import path
from products import views


app_name = "products"
urlpatterns=[
    path("", views.get_products, name="product_list"),
    path("<int:product_id>/details/", views.product_details, name="product_details"),
    path("<int:product_id>/comments/", views.create_comment, name="comment_create"),
    path(
        "<int:product_id>/comments/<int:root_id>/replies/",
        views.comment_replies,
        name="comment_replies",
    ),
    path(
        "<int:product_id>/comments/<int:comment_id>/delete/",
        views.delete_comment,
        name="comment_delete",
    ),
    path("<int:product_id>/update/", views.update_product_details, name="product_update"),
    path("<int:product_id>/delete/", views.delete_product, name="product_delete"),
]
