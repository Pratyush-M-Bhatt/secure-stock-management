from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.db import connection
from django.test import Client, TestCase
from django.urls import reverse

from .models import StockItem, StockMovement


class StockDeleteCsrfTests(TestCase):
    def test_delete_without_csrf_token_is_rejected(self):
        manager = get_user_model().objects.create_user(username="csrf_test_manager")
        manager.user_permissions.add(
            Permission.objects.get(
                content_type__app_label="inventory",
                codename="delete_stockitem",
            )
        )
        item = StockItem.objects.create(
            name="CSRF test item",
            sku="CSRF-TEST-001",
            quantity=1,
            reorder_level=0,
        )

        client = Client(enforce_csrf_checks=True)
        client.force_login(manager)
        url = reverse("stock_delete", kwargs={"pk": item.pk})

        self.assertEqual(client.get(url).status_code, 200)
        self.assertEqual(client.post(url, data={}).status_code, 403)
        self.assertTrue(StockItem.objects.filter(pk=item.pk).exists())


class StockAccessAndValidationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        permissions = Permission.objects.filter(
            content_type__app_label="inventory",
            content_type__model="stockitem",
        )
        view_permission = permissions.get(codename="view_stockitem")
        add_permission = permissions.get(codename="add_stockitem")

        staff_group = Group.objects.create(name="Stock Staff")
        staff_group.permissions.add(view_permission)
        managers_group = Group.objects.create(name="Stock Managers")
        managers_group.permissions.add(view_permission, add_permission)

        user_model = get_user_model()
        cls.staff_user = user_model.objects.create_user(username="inventory_staff")
        cls.staff_user.groups.add(staff_group)
        cls.manager_user = user_model.objects.create_user(username="inventory_manager")
        cls.manager_user.groups.add(managers_group)
        cls.item_data = {
            "name": "Validation test item",
            "sku": "VALIDATION-001",
            "quantity": 10,
            "reorder_level": 3,
        }

    def test_signed_out_users_are_redirected_to_login(self):
        for route_name in ("stock_list", "stock_add"):
            with self.subTest(route=route_name):
                url = reverse(route_name)
                login_url = reverse(settings.LOGIN_URL)
                self.assertRedirects(
                    self.client.get(url),
                    f"{login_url}?next={url}",
                )

        response = self.client.post(reverse("stock_add"), self.item_data)
        self.assertRedirects(
            response, f"{login_url}?next={reverse('stock_add')}"
        )
        self.assertFalse(StockItem.objects.exists())

    def test_stock_staff_can_view_but_cannot_add_stock(self):
        self.client.force_login(self.staff_user)
        add_url = reverse("stock_add")

        self.assertEqual(self.client.get(reverse("stock_list")).status_code, 200)
        self.assertEqual(self.client.get(add_url).status_code, 403)
        self.assertEqual(self.client.post(add_url, self.item_data).status_code, 403)
        self.assertFalse(StockItem.objects.exists())

    def test_stock_manager_can_add_valid_stock(self):
        self.client.force_login(self.manager_user)
        add_url = reverse("stock_add")

        self.assertEqual(self.client.get(add_url).status_code, 200)
        response = self.client.post(
            add_url, {**self.item_data, "quantity": 0, "reorder_level": 0}
        )

        self.assertRedirects(response, reverse("stock_list"))
        self.assertEqual(StockItem.objects.count(), 1)
        item = StockItem.objects.get(sku=self.item_data["sku"])
        self.assertEqual(item.quantity, 0)
        self.assertEqual(item.reorder_level, 0)

    def test_stock_manager_cannot_save_negative_values(self):
        self.client.force_login(self.manager_user)
        add_url = reverse("stock_add")

        for field in ("quantity", "reorder_level"):
            with self.subTest(field=field):
                response = self.client.post(
                    add_url, {**self.item_data, field: -5}
                )

                self.assertEqual(response.status_code, 200)
                error = response.context["form"].errors.as_data()[field][0]
                self.assertEqual(error.code, "min_value")
                self.assertFalse(StockItem.objects.exists())

    def test_inventory_search_treats_punctuation_as_literal_text(self):
        item = StockItem.objects.create(name="O'Brien 100%_cotton", sku="COT-001")
        StockItem.objects.create(name="OBrien 100X-cotton", sku="COT-002")
        self.client.force_login(self.staff_user)

        for search in ("O'Brien", "%_cotton"):
            with self.subTest(search=search):
                response = self.client.get(reverse("stock_list"), {"q": search})

                self.assertEqual(response.status_code, 200)
                self.assertEqual(list(response.context["items"]), [item])
        self.assertEqual(StockItem.objects.count(), 2)

    def test_inventory_search_binds_user_input_as_a_sql_parameter(self):
        self.client.force_login(self.staff_user)
        search = "O'Brien"
        search_queries = []

        def capture_search(execute, sql, params, many, context):
            if params and f"%{search}%" in params:
                search_queries.append(sql)
            return execute(sql, params, many, context)

        with connection.execute_wrapper(capture_search):
            response = self.client.get(reverse("stock_list"), {"q": search})

        self.assertEqual(response.status_code, 200)
        self.assertTrue(search_queries, "Expected a query with a bound search parameter")
        for sql in search_queries:
            self.assertNotIn(search, sql)

    def test_stock_manager_cannot_save_malformed_stock_item(self):
        self.client.force_login(self.manager_user)
        add_url = reverse("stock_add")
        invalid_inputs = (
            ("name", "", "required"),
            ("sku", "X" * 31, "max_length"),
            ("quantity", "ten", "invalid"),
            ("quantity", "1.5", "invalid"),
        )

        for field, value, error_code in invalid_inputs:
            with self.subTest(field=field, value=value):
                response = self.client.post(add_url, {**self.item_data, field: value})

                self.assertEqual(response.status_code, 200)
                error = response.context["form"].errors.as_data()[field][0]
                self.assertEqual(error.code, error_code)
                self.assertFalse(StockItem.objects.exists())

    def test_stock_manager_cannot_save_duplicate_sku(self):
        existing_item = StockItem.objects.create(**self.item_data)
        self.client.force_login(self.manager_user)

        response = self.client.post(
            reverse("stock_add"), {**self.item_data, "name": "Duplicate SKU"}
        )

        self.assertEqual(response.status_code, 200)
        error = response.context["form"].errors.as_data()["sku"][0]
        self.assertEqual(error.code, "unique")
        self.assertEqual(StockItem.objects.count(), 1)
        existing_item.refresh_from_db()
        self.assertEqual(existing_item.name, self.item_data["name"])


class StockOutValidationTests(TestCase):
    def setUp(self):
        manager = get_user_model().objects.create_user(username="movement_manager")
        manager.user_permissions.add(
            Permission.objects.get(
                content_type__app_label="inventory",
                content_type__model="stockmovement",
                codename="add_stockmovement",
            )
        )
        self.client.force_login(manager)
        self.item = StockItem.objects.create(
            name="Stock Out test item",
            sku="OUT-001",
            quantity=10,
            reorder_level=2,
        )
        self.url = reverse("stock_move", kwargs={"pk": self.item.pk})

    def test_can_withdraw_all_available_stock(self):
        response = self.client.post(
            self.url,
            {
                "direction": StockMovement.Direction.OUT,
                "quantity": 10,
                "reason": "Boundary test",
            },
        )

        self.assertRedirects(response, reverse("stock_list"), fetch_redirect_response=False)
        self.item.refresh_from_db()
        self.assertEqual(self.item.quantity, 0)
        self.assertEqual(StockMovement.objects.filter(item=self.item).count(), 1)

    def test_cannot_withdraw_more_than_available_stock(self):
        response = self.client.post(
            self.url,
            {
                "direction": StockMovement.Direction.OUT,
                "quantity": 11,
                "reason": "Boundary test",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("quantity", response.context["form"].errors)
        self.item.refresh_from_db()
        self.assertEqual(self.item.quantity, 10)
        self.assertFalse(StockMovement.objects.filter(item=self.item).exists())


class MovementHistoryAccessTests(TestCase):
    def test_only_administrators_can_open_movement_history(self):
        users = get_user_model().objects
        admin = users.create_superuser(username="inventory_admin", password=None)
        manager = users.create_user(username="history_manager", is_staff=True)
        staff = users.create_user(username="history_staff")
        manager_group = Group.objects.create(name="Stock Managers")
        manager_group.permissions.add(
            Permission.objects.get(
                content_type__app_label="inventory", codename="view_stockmovement"
            )
        )
        manager.groups.add(manager_group)
        view_stock = Permission.objects.get(
            content_type__app_label="inventory", codename="view_stockitem"
        )
        manager.user_permissions.add(view_stock)
        staff.user_permissions.add(view_stock)
        StockItem.objects.create(
            name="History test item", sku="HISTORY-001", quantity=5, reorder_level=1
        )
        history_url = reverse("stock_history")
        stock_url = reverse("stock_list")

        self.assertRedirects(
            self.client.get(history_url),
            f"{reverse(settings.LOGIN_URL)}?next={history_url}",
        )
        for user in (manager, staff):
            with self.subTest(user=user.username):
                self.client.force_login(user)
                self.assertEqual(self.client.get(history_url).status_code, 403)
                self.assertNotContains(self.client.get(stock_url), history_url)

        self.client.force_login(admin)
        self.assertEqual(self.client.get(history_url).status_code, 200)
        stock_page = self.client.get(stock_url)
        self.assertContains(stock_page, f'href="{history_url}"')
        self.assertContains(stock_page, f'href="{history_url}?sku=HISTORY-001"')
