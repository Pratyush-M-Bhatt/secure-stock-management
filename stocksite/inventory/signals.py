from django.contrib.auth.signals import user_logged_in
from django.db.models import Q
from django.dispatch import receiver

from .models import SignInNotification


@receiver(user_logged_in, dispatch_uid="inventory.record_web_sign_in")
def record_web_sign_in(sender, request, user, **kwargs):
    match = getattr(request, "resolver_match", None)
    if match is None or match.view_name != "two_factor:login":
        return

    stock_roles = (
        Q(name__iexact="Stock Staff")
        | Q(name__iexact="Stock Manager")
        | Q(name__iexact="Stock Managers")
    )

    if user.groups.filter(stock_roles).exists():
        SignInNotification.objects.create(user=user)