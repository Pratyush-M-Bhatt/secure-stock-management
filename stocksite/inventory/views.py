
from datetime import timedelta
from django.core.exceptions import PermissionDenied
from django.contrib.auth.decorators import login_required, permission_required
from django.db import transaction
from django.db.models import Case, Count, Exists, F, OuterRef, Q, Sum, Value, When
from django.db.models.deletion import ProtectedError
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_http_methods

from .forms import (
    PurchaseOrderDraftForm,
    StockItemEditForm,
    StockItemForm,
    StockMovementForm,
)
from .models import PurchaseOrder, PurchaseOrderLine, StockItem, StockMovement


def can_view_movement_history(user):
    return (
        user.groups.filter(name="Inventory Admin").exists()
        and user.has_perm("inventory.view_stockmovement")
    )


@login_required
@permission_required("inventory.view_stockitem", raise_exception=True)
def stock_list(request):
    all_items = StockItem.objects.all()
    items = all_items

    search = request.GET.get("q", "").strip()
    status = request.GET.get("status", "all")

    if status not in {"all", "low", "out"}:
        status = "all"

    if search:
        items = items.filter(
            Q(name__icontains=search) | Q(sku__icontains=search)
        )

    if status == "low":
        items = items.filter(quantity__lte=F("reorder_level"))
    elif status == "out":
        items = items.filter(quantity=0)

    context = {
        "can_view_movement_history": can_view_movement_history(request.user),
        "items": items.order_by("name", "pk"),
        "search": search,
        "status": status,
        "stock_item_count": all_items.count(),
        "total_units": all_items.aggregate(total=Sum("quantity", default=0))["total"],
        "low_stock_count": all_items.filter(quantity__lte=F("reorder_level")).count(),
    }
    return render(request, "inventory/stock_list.html", context)


@login_required
@permission_required("inventory.add_stockitem", raise_exception=True)
def stock_add(request):
    if request.method == "POST":
        form = StockItemForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect("stock_list")
    else:
        form = StockItemForm()

    return render(request, "inventory/stock_add.html", {"form": form})


@login_required
@permission_required("inventory.change_stockitem", raise_exception=True)
def stock_edit(request, pk):
    item = get_object_or_404(StockItem, pk=pk)

    if request.method == "POST":
        form = StockItemEditForm(request.POST, instance=item)
        if form.is_valid():
            edited_item = form.save(commit=False)
            edited_item.save(
                update_fields=["name", "sku", "reorder_level", "supplier"]
            )
            return redirect("stock_list")
    else:
        form = StockItemEditForm(instance=item)

    return render(request, "inventory/stock_edit.html", {"form": form, "item": item})


@login_required
@permission_required("inventory.delete_stockitem", raise_exception=True)
@require_http_methods(["GET", "POST"])
def stock_delete(request, pk):
    item = get_object_or_404(StockItem, pk=pk)

    if request.method == "POST":
        try:
            item.delete()
        except ProtectedError:
            return render(
                request,
                "inventory/stock_confirm_delete.html",
                {"item": item, "deletion_blocked": True},
                status=409,
            )
        return redirect("stock_list")

    return render(
        request,
        "inventory/stock_confirm_delete.html",
        {"item": item, "deletion_blocked": item.purchase_order_lines.exists()},
    )


@login_required
@permission_required("inventory.add_stockmovement", raise_exception=True)
@require_http_methods(["GET", "POST"])
def stock_move(request, pk):
    item = get_object_or_404(StockItem, pk=pk)
    form = StockMovementForm(request.POST if request.method == "POST" else None)

    if request.method == "POST" and form.is_valid():
        direction = form.cleaned_data["direction"]
        quantity = form.cleaned_data["quantity"]
        before = item.quantity

        if direction == StockMovement.Direction.IN:
            after = before + quantity
        else:
            after = before - quantity

        if after < 0:
            form.add_error("quantity", "There isn't enough stock for this withdrawal.")
        elif after > 2_147_483_647:
            form.add_error("quantity", "The resulting stock quantity is too large.")
        else:
            with transaction.atomic():
                updated = StockItem.objects.filter(
                    pk=item.pk,
                    quantity=before,
                    sku=item.sku,
                ).update(quantity=after)

                if updated:
                    StockMovement.objects.create(
                        item=item,
                        item_sku=item.sku,
                        direction=direction,
                        quantity=quantity,
                        quantity_before=before,
                        quantity_after=after,
                        reason=form.cleaned_data["reason"],
                        recorded_by=request.user,
                    )

            if updated:
                return redirect("stock_list")

            form.add_error(
                None,
                "The item changed. Review the current quantity and try again.",
            )
            item = get_object_or_404(StockItem, pk=pk)

    return render(request, "inventory/stock_move.html", {"form": form, "item": item})


@login_required
def stock_history(request):
    if not can_view_movement_history(request.user):
        raise PermissionDenied

    sku = request.GET.get("sku", "").strip()
    direction = request.GET.get("direction", "")

    movements = StockMovement.objects.select_related("recorded_by")

    if sku:
        movements = movements.filter(item_sku__icontains=sku)

    if direction in StockMovement.Direction.values:
        movements = movements.filter(direction=direction)
    else:
        direction = ""

    return render(
        request,
        "inventory/stock_history.html",
        {
            "movements": movements.order_by("-created_at", "-pk"),
            "sku": sku,
            "direction": direction,
            "direction_choices": StockMovement.Direction.choices,
        },
    )


@login_required
@permission_required("inventory.add_purchaseorder", raise_exception=True)
@require_http_methods(["GET", "POST"])
def purchase_order_create(request, pk):
    item = get_object_or_404(StockItem.objects.select_related("supplier"), pk=pk)
    form = PurchaseOrderDraftForm(
        request.POST if request.method == "POST" else None,
        initial={"supplier": item.supplier_id},
    )

    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            order = PurchaseOrder.objects.create(
                supplier=form.cleaned_data["supplier"],
                created_by=request.user,
                status=PurchaseOrder.Status.ORDERED,
                ordered_at=timezone.now(),
            )
            PurchaseOrderLine.objects.create(
                order=order,
                item=item,
                quantity=form.cleaned_data["quantity"],
                unit_purchase_cost=form.cleaned_data["unit_purchase_cost"],
            )
        return redirect("stock_list")

    return render(
        request,
        "inventory/purchase_order_create.html",
        {"item": item, "form": form},
    )


@login_required
@permission_required("inventory.view_purchaseorder", raise_exception=True)
@require_http_methods(["GET"])
def purchase_order_list(request):
    search = request.GET.get("q", "").strip()
    status = request.GET.get("status", "")

    if status not in PurchaseOrder.Status.values:
        status = ""

    all_orders = PurchaseOrder.objects.all()
    orders = all_orders

    if search:
        criteria = (
            Q(supplier__name__icontains=search)
            | Q(lines__item__name__icontains=search)
            | Q(lines__item__sku__icontains=search)
        )

        order_number = search.removeprefix("#")
        if (
            order_number.isascii()
            and order_number.isdecimal()
            and len(order_number) <= 18
        ):
            criteria |= Q(pk=int(order_number))

        orders = orders.filter(criteria).distinct()

    if status:
        orders = orders.filter(status=status)

    counts = {
        row["status"]: row["total"]
        for row in all_orders.values("status").annotate(total=Count("pk"))
    }
    status_cards = [
        {"value": value, "label": label, "count": counts.get(value, 0)}
        for value, label in PurchaseOrder.Status.choices
    ]

    follow_up_cutoff = timezone.now() - timedelta(days=7)
    orders = (
        orders.annotate(
            follow_up_due=Case(
                When(
                    status=PurchaseOrder.Status.ORDERED,
                    ordered_at__lte=follow_up_cutoff,
                    then=Value(True),
                ),
                default=Value(False),
            )
        )
        .select_related("supplier")
        .prefetch_related("lines__item")
        .order_by("-created_at", "-pk")
    )

    return render(
        request,
        "inventory/purchase_order_list.html",
        {
            "orders": orders,
            "search": search,
            "status": status,
            "status_cards": status_cards,
        },
    )


@login_required
@permission_required("inventory.change_purchaseorder", raise_exception=True)
@require_http_methods(["POST"])
def purchase_order_mark_ordered(request, pk):
    drafts = PurchaseOrder.objects.filter(
        pk=pk,
        status=PurchaseOrder.Status.DRAFT,
    )
    lines = PurchaseOrderLine.objects.filter(order_id=OuterRef("pk"))

    updated = drafts.filter(
        Exists(lines),
        ~Exists(lines.filter(unit_purchase_cost__isnull=True)),
    ).update(
        status=PurchaseOrder.Status.ORDERED,
        ordered_at=timezone.now(),
    )

    if not updated and drafts.exists():
        return HttpResponse(
            "Add at least one item and enter the unit cost for every item before ordering.",
            status=409,
        )

    return redirect("purchase_order_list")


@login_required
@permission_required("inventory.change_purchaseorder", raise_exception=True)
@require_http_methods(["POST"])
def purchase_order_receive(request, pk):
    with transaction.atomic():
        updated = PurchaseOrder.objects.filter(
            pk=pk,
            status=PurchaseOrder.Status.ORDERED,
        ).update(
            status=PurchaseOrder.Status.RECEIVED,
            received_at=timezone.now(),
        )

        if not updated:
            return redirect("purchase_order_list")

        lines = list(
            PurchaseOrderLine.objects.filter(order_id=pk).order_by("item_id")
        )

        if not lines:
            transaction.set_rollback(True)
            return HttpResponse("This purchase order has no items.", status=409)

        for line in lines:
            item = StockItem.objects.select_for_update().get(pk=line.item_id)
            before = item.quantity
            after = before + line.quantity

            if after > 2_147_483_647:
                transaction.set_rollback(True)
                return HttpResponse(
                    "Receiving this order would exceed the stock quantity limit.",
                    status=409,
                )

            item.quantity = after
            item.save(update_fields=["quantity"])

            StockMovement.objects.create(
                item=item,
                item_sku=item.sku,
                direction=StockMovement.Direction.IN,
                quantity=line.quantity,
                quantity_before=before,
                quantity_after=after,
                reason=f"Received purchase order #{pk}",
                recorded_by=request.user,
            )

    return redirect("purchase_order_list")