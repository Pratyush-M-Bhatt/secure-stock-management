from datetime import timedelta

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.contrib.sessions.models import Session
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone


class SessionManagementTests(TestCase):
    def test_expired_session_requires_login_for_inventory(self):
        user = get_user_model().objects.create_user(username="session_test_staff")
        user.user_permissions.add(
            Permission.objects.get(
                content_type__app_label="inventory",
                codename="view_stockitem",
            )
        )
        self.client.force_login(user)

        stock_url = reverse("stock_list")
        self.assertEqual(self.client.get(stock_url).status_code, 200)

        session_key = self.client.cookies[settings.SESSION_COOKIE_NAME].value
        session = Session.objects.get(session_key=session_key)
        session.expire_date = timezone.now() - timedelta(seconds=1)
        session.save(update_fields=["expire_date"])

        login_url = reverse(settings.LOGIN_URL)
        self.assertRedirects(
            self.client.get(stock_url),
            f"{login_url}?next={stock_url}",
            fetch_redirect_response=False,
        )

    def test_login_response_cookie_flags(self):
        response = self.client.get(reverse(settings.LOGIN_URL), secure=True)

        self.assertEqual(response.status_code, 200)
        session_cookie = response.cookies[settings.SESSION_COOKIE_NAME]
        csrf_cookie = response.cookies[settings.CSRF_COOKIE_NAME]

        self.assertTrue(session_cookie["httponly"])
        self.assertEqual(session_cookie["samesite"], "Lax")
        self.assertEqual(bool(session_cookie["secure"]), settings.SESSION_COOKIE_SECURE)
        self.assertEqual(bool(csrf_cookie["secure"]), settings.SESSION_COOKIE_SECURE)
