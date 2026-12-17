"""Demo-only authentication. Never add this digest to PASSWORD_HASHERS.

Ordinary Django profiles cannot verify this digest, even on a copied DB. Using
Model.check_password for it would also risk silently converting it on login.
"""
from hashlib import sha256

from asgiref.sync import sync_to_async
from django.contrib.auth import get_user_model
from django.contrib.auth.backends import ModelBackend
from django.contrib.auth.hashers import PBKDF2PasswordHasher
from django.db.models import Q

from .demo_safety import require_demo_database
from .models import ManagerBranch


class DemoHasher(PBKDF2PasswordHasher):
    algorithm = "dt05_demo_pbkdf2_sha256"


def business_users():
    return get_user_model().objects.filter(
        Q(employee_profiles__active=True) | Q(managerbranch__role__in=ManagerBranch.Role.values),
        is_active=True, is_superuser=False, is_staff=False,
        groups__isnull=True, user_permissions__isnull=True,
    )


def has_demo_digest(user):
    return user.password.startswith(DemoHasher.algorithm + "$")


def _binding(user):
    # Invalidate existing sessions after a rename, without repeating PBKDF2 on every GET.
    return sha256(f"{user.pk}:{user.username}".encode()).hexdigest()[:20]


def encode_demo(user):
    hasher = DemoHasher()
    return hasher.encode(user.username, _binding(user) + hasher.salt())


def _bound_to_account(user):
    fields = user.password.split("$", 3)
    return len(fields) == 4 and fields[2].startswith(_binding(user))


def matches_demo(user, password):
    if password != user.username or not has_demo_digest(user) or not _bound_to_account(user):
        return False
    try:
        return DemoHasher().verify(password, user.password)
    except (ValueError, TypeError, OverflowError):
        return False


class DemoBackend(ModelBackend):
    def user_can_authenticate(self, user):
        # Re-evaluate also on every session lookup after an account edit.
        return super().user_can_authenticate(user) and (
            not has_demo_digest(user)
            or (_bound_to_account(user) and business_users().filter(pk=user.pk).exists())
        )

    def authenticate(self, request, username=None, password=None, **kwargs):
        if username is None or password is None:
            return None
        require_demo_database()
        User = get_user_model()
        try:
            user = User.objects.get_by_natural_key(username)
        except User.DoesNotExist:
            User().set_password(password)
            return None
        if has_demo_digest(user):
            matches = matches_demo(user, password)
        else:
            # Strong technical credentials keep Django's normal verifier.
            matches = password != user.username and user.check_password(password)
        if matches and self.user_can_authenticate(user):
            return user
        return None

    async def aauthenticate(self, request, **credentials):
        return await sync_to_async(self.authenticate)(request, **credentials)

    async def aget_user(self, user_id):
        return await sync_to_async(self.get_user)(user_id)
