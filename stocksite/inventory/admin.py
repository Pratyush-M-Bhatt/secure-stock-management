from django.contrib import admin

from .models import (
    PurchaseOrder,
    PurchaseOrderLine,
    SignInNotification,
    StockItem,
    StockMovement,
    Supplier,
)


@admin.register(Supplier)
class SupplierAdmin(admin.ModelAdmin):
    list_display = ("name", "email", "phone")
    search_fields = ("name", "email")


@admin.register(StockItem)
class StockItemAdmin(admin.ModelAdmin):
    list_display = ("name", "sku", "quantity", "reorder_level", "supplier")
    list_filter = ("supplier",)
    search_fields = ("name", "sku")
    list_select_related = ("supplier",)
    readonly_fields = ("quantity",)


class PurchaseOrderLineInline(admin.TabularInline):
    model = PurchaseOrderLine
    fields = ("item", "quantity")
    extra = 0
    can_delete = False

    def get_readonly_fields(self, request, obj=None):
        if self.has_change_permission(request, obj):
            return ("item",)
        return self.fields

    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return (
            obj is not None
            and obj.status == PurchaseOrder.Status.DRAFT
            and request.user.has_perm("inventory.change_purchaseorder")
            and super().has_change_permission(request, obj)
        )

    def has_view_permission(self, request, obj=None):
        return super().has_view_permission(request, obj) or (
            request.user.has_perm("inventory.view_purchaseorder")
        )


@admin.register(PurchaseOrder)
class PurchaseOrderAdmin(admin.ModelAdmin):
    list_display = ("id", "supplier", "status", "created_by", "created_at")
    list_filter = ("status", "supplier")
    search_fields = ("supplier__name", "lines__item__name", "lines__item__sku")
    list_select_related = ("supplier", "created_by")
    ordering = ("-created_at", "-pk")
    readonly_fields = (
        "supplier",
        "status",
        "created_by",
        "created_at",
        "ordered_at",
        "received_at",
    )
    inlines = (PurchaseOrderLineInline,)
    actions = None

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return (
            super().has_change_permission(request, obj)
            and (obj is None or obj.status == PurchaseOrder.Status.DRAFT)
        )

    def has_delete_permission(self, request, obj=None):
        return (
            super().has_delete_permission(request, obj)
            and obj is not None
            and obj.status == PurchaseOrder.Status.DRAFT
        )


@admin.register(StockMovement)
class StockMovementAdmin(admin.ModelAdmin):
    list_display = (
        "item_sku",
        "direction",
        "quantity",
        "quantity_before",
        "quantity_after",
        "recorded_by",
        "created_at",
    )
    list_filter = ("direction", "created_at")
    search_fields = ("item_sku", "reason")
    list_select_related = ("recorded_by",)
    ordering = ("-created_at", "-pk")
    readonly_fields = (
        "item",
        "item_sku",
        "direction",
        "quantity",
        "quantity_before",
        "quantity_after",
        "reason",
        "recorded_by",
        "created_at",
    )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(SignInNotification)
class SignInNotificationAdmin(admin.ModelAdmin):
    list_display = ("user", "created_at", "is_read")
    list_filter = ("is_read",)
    list_select_related = ("user",)
    readonly_fields = ("user", "created_at")
    actions = ("mark_as_read",)

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    @admin.action(
        description="Mark selected notifications as read",
        permissions=["change"],
    )
    def mark_as_read(self, request, queryset):
        queryset.update(is_read=True)