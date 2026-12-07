from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.test import TestCase
from django.urls import reverse

from .models import StockItem


class XSSProtectionTests(TestCase):
    def test_stock_name_with_html_is_escaped(self):
        user = get_user_model().objects.create_user("xss_tester", password="Test-pass-123")
        user.user_permissions.add(Permission.objects.get(codename="view_stockitem"))
        StockItem.objects.create(name="<script>alert(1)</script>", sku="XSS-TEST-001",
                                 quantity=1, reorder_level=0)
        self.client.force_login(user)

        response = self.client.get(reverse("stock_list"))

        self.assertContains(response, "&lt;script&gt;alert(1)&lt;/script&gt;")
        self.assertNotContains(response, "<script>alert(1)</script>")
