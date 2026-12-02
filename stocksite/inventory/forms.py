from decimal import Decimal

from django import forms

from .models import StockItem, StockMovement, Supplier


class StockItemForm(forms.ModelForm):
    class Meta:
        model = StockItem
        fields = ["name", "sku", "quantity", "reorder_level", "supplier"]


class StockItemEditForm(forms.ModelForm):
    class Meta:
        model = StockItem
        fields = ["name", "sku", "reorder_level", "supplier"]


class StockMovementForm(forms.Form):
    direction = forms.ChoiceField(choices=StockMovement.Direction.choices)
    quantity = forms.IntegerField(min_value=1, max_value=2_147_483_647)
    reason = forms.CharField(max_length=255)


class PurchaseOrderDraftForm(forms.Form):
    supplier = forms.ModelChoiceField(
        label="Supplier company",
        queryset=Supplier.objects.order_by("name"),
        empty_label="Select a supplier",
    )
    quantity = forms.IntegerField(
        label="Quantity to order",
        min_value=1,
        max_value=2_147_483_647,
    )

    unit_purchase_cost = forms.DecimalField(
        label="Unit purchase cost (EUR)",
        required=True,
        error_messages={"required": "Enter the unit purchase cost before recording the order."},
        min_value=Decimal("0.00"),
        max_digits=12,
        decimal_places=2,
    )
