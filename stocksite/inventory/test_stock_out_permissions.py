from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.test import TestCase
from django.urls import reverse

from .models import StockItem, StockMovement


class StockOutPermissionTests(TestCase):
    def test_stock_staff_cannot_withdraw_stock(self):
        staff_user = get_user_model().objects.create_user(username="movement_staff")
        staff_user.user_permissions.add(
            Permission.objects.get(
                content_type__app_label="inventory",
                codename="view_stockitem",
            )
        )
        self.client.force_login(staff_user)
        self.item = StockItem.objects.create(
            name="Stock Out permission test",
            sku="OUT-PERM-001",
            quantity=10,
            reorder_level=2,
        )
        self.url = reverse("stock_move", kwargs={"pk": self.item.pk})

        response = self.client.post(
            self.url,
            {
                "direction": StockMovement.Direction.OUT,
                "quantity": 1,
                "reason": "Permission test",
            },
        )

        self.assertEqual(response.status_code, 403)
        self.item.refresh_from_db()
        self.assertEqual(self.item.quantity, 10)
        self.assertFalse(StockMovement.objects.filter(item=self.item).exists())
