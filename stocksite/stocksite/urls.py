from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import include, path
from two_factor.urls import urlpatterns as tf_urls

from inventory.views import (
    purchase_order_create,
    purchase_order_list,
    purchase_order_mark_ordered,
    purchase_order_receive,
    stock_add,
    stock_delete,
    stock_edit,
    stock_history,
    stock_list,
    stock_move,
)

urlpatterns = [
    path("", include(tf_urls)),
    path("admin/", admin.site.urls),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("stock/", stock_list, name="stock_list"),
    path("stock/add/", stock_add, name="stock_add"),
    path("stock/history/", stock_history, name="stock_history"),
    path("stock/orders/", purchase_order_list, name="purchase_order_list"),
    path(
        "stock/orders/<int:pk>/mark-ordered/",
        purchase_order_mark_ordered,
        name="purchase_order_mark_ordered",
    ),
    path(
        "stock/orders/<int:pk>/receive/",
        purchase_order_receive,
        name="purchase_order_receive",
    ),
    path("stock/<int:pk>/edit/", stock_edit, name="stock_edit"),
    path("stock/<int:pk>/delete/", stock_delete, name="stock_delete"),
    path("stock/<int:pk>/move/", stock_move, name="stock_move"),
    path(
        "stock/<int:pk>/order/",
        purchase_order_create,
        name="purchase_order_create",
    ),
]