"""Explicitly enable predictable local logins for reviewed synthetic accounts."""
from base64 import b64decode
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json

from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import PBKDF2PasswordHasher, identify_hasher
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from lichca.demo_auth import business_users, encode_demo, has_demo_digest, matches_demo
from lichca.demo_safety import DEMO_UNSET_PASSWORD, EXISTING_DEMO, require_demo_database
from lichca.models import Employee, ManagerBranch
from lichca.schedule_lock import lock_schedule


def _fingerprint(users):
    # The operator confirms the precise eligible account set, names, old credential
    # state and grants. No individual username, hash or technical credential is output.
    scope = {
        "database": EXISTING_DEMO,
        "accounts": [(u.pk, u.username, u.password) for u in users],
        "employees": list(Employee.objects.order_by("pk").values_list(
            "pk", "user_id", "active", "home_branch_id",
        )),
        "grants": list(ManagerBranch.objects.order_by("pk").values_list("user_id", "branch_id", "role")),
    }
    return sha256(json.dumps(scope).encode()).hexdigest()


def _validate_previous_digest(encoded):
    try:
        hasher = identify_hasher(encoded)
        if not isinstance(hasher, PBKDF2PasswordHasher):
            raise ValueError
        parts = hasher.decode(encoded)
        if (not parts["salt"] or parts["iterations"] <= 0
                or len(b64decode(parts["hash"], validate=True)) != hasher.digest().digest_size):
            raise ValueError
    except (ValueError, TypeError, AssertionError):
        raise CommandError("Unsupported or malformed business credential. Nothing was reset.") from None


def _matches(user):
    return matches_demo(user, user.username)


class Command(BaseCommand):
    help = "Kích hoạt tài khoản nghiệp vụ mẫu trên SQL cục bộ. Mặc định không thay mật khẩu đã đổi."

    def add_arguments(self, parser):
        parser.add_argument("--apply", action="store_true", help="Ghi các mã băm sau khi kiểm tra.")
        parser.add_argument("--replace-existing", action="store_true",
                            help="Chỉ cho lần chuyển DT05_Demo đã sao lưu, rà soát và đánh dấu.")
        parser.add_argument("--confirm", help="Mã xác nhận của lần xem trước --replace-existing.")

    def handle(self, *, apply, replace_existing, confirm, **options):
        database = require_demo_database()
        if replace_existing and database != EXISTING_DEMO:
            raise CommandError("Credential replacement requires the explicitly marked DT05_Demo database.")
        if confirm and not (apply and replace_existing):
            raise CommandError("--confirm requires --replace-existing --apply.")
        User = get_user_model()
        with transaction.atomic():
            if apply:
                lock_schedule()
                if require_demo_database() != database:
                    raise CommandError("Demo database changed.")
            accounts = User.objects.filter(is_active=True, is_staff=False, is_superuser=False).only(
                "id", "username", "password"
            ).order_by("pk")
            if apply:
                accounts = accounts.select_for_update()
            accounts = list(accounts)
            eligible = set(business_users().values_list("pk", flat=True))
            users = [user for user in accounts if user.pk in eligible]
            all_names = list(User.objects.values_list("username", flat=True))
            names = {User.normalize_username(name).strip().casefold() for name in all_names}
            if len(names) != len(all_names) or any(
                not u.username or u.username != User.normalize_username(u.username).strip() for u in users
            ):
                raise CommandError("Ambiguous username in the demo. No account names were modified.")
            pending, matching, replaced = [], [], 0
            for user in users:
                if user.password == DEMO_UNSET_PASSWORD:
                    pending.append(user)
                elif has_demo_digest(user):
                    matching.append(user)
                elif replace_existing:
                    if not user.has_usable_password():
                        continue  # another unusable marker: never silently reactivate it
                    _validate_previous_digest(user.password)
                    pending.append(user)
                    replaced += 1
                else:
                    raise CommandError("Changed business credential. Nothing was reset.")
            receipt = _fingerprint(users) if replace_existing else None
            if replace_existing and apply and (not confirm or confirm != receipt):
                raise CommandError("Missing or stale confirmation. Preview --replace-existing again.")
            # Threads perform CPU work only. The controlling transaction owns all SQL.
            with ThreadPoolExecutor(max_workers=4) as workers:
                if not all(workers.map(_matches, matching)):
                    raise CommandError("Unexpected or renamed demo account. Nothing was reset.")
                digests = list(workers.map(encode_demo, pending)) if apply else []
            if apply and pending:
                if (require_demo_database() != database
                        or eligible != set(business_users().values_list("pk", flat=True))
                        or (replace_existing and _fingerprint(users) != receipt)):
                    raise CommandError("Business scope changed. Nothing was reset.")
                for user, digest in zip(pending, digests, strict=True):
                    user.password = digest
                User.objects.bulk_update(pending, ["password"], batch_size=100)
        self.stdout.write(
            f"{'APPLIED' if apply else 'PREVIEW'}: new={len(pending) - replaced}, "
            f"unchanged={len(matching)}, excluded={len(all_names) - len(matching) - len(pending)}, "
            f"replaced={replaced}"
        )
        if replace_existing and not apply:
            self.stdout.write(f"confirm={receipt}")
