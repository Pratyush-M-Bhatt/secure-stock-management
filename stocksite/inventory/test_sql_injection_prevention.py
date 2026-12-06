from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.db import connection
from django.test import TestCase
from django.urls import reverse

from .models import StockItem


class SqlInjectionPreventionTests(TestCase):
    def test_inventory_search_uses_a_bound_parameter(self):
        user = get_user_model().objects.create_user(username="search_test_user")
        user.user_permissions.add(
            Permission.objects.get(
                content_type__app_label="inventory",
                content_type__model="stockitem",
                codename="view_stockitem",
            )
        )
        self.client.force_login(user)

        expected_item = StockItem.objects.create(
            name="O'Brien Cotton", sku="COT-001"
        )
        StockItem.objects.create(name="Plain Cotton", sku="COT-002")

        search = "O'Brien"
        matching_queries = []

        def capture_query(execute, sql, params, many, context):
            if params and f"%{search}%" in params:
                matching_queries.append(sql)
            return execute(sql, params, many, context)

        with connection.execute_wrapper(capture_query):
            response = self.client.get(reverse("stock_list"), {"q": search})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(list(response.context["items"]), [expected_item])
        self.assertTrue(matching_queries, "Expected a bound search parameter")
        for sql in matching_queries:
            self.assertNotIn(search, sql)