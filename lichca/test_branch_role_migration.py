from datetime import date

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, connection, transaction
from django.db.migrations.executor import MigrationExecutor
from django.test import TransactionTestCase

from .access import is_admin, managed_branches, managed_profiles
from .models import Employee, EmployeeBranch, ManagerBranch


class BranchRoleMigrationTests(TransactionTestCase):
    OLD = ("lichca", "0017_merge_production_gates")
    NEW = ("lichca", "0018_consolidate_branch_management_roles")

    def migrate(self, target):
        executor = MigrationExecutor(connection)
        executor.migrate([target])
        return executor.loader.project_state([target]).apps

    def test_upgrading_legacy_roles_preserves_scope_and_is_safe_to_reverse(self):
        # Run only against Django's test database. Always leave its schema at the
        # current leaf so the rest of the suite can use the current models.
        try:
            old_apps = self.migrate(self.OLD)
            User = old_apps.get_model("auth", "User")
            Branch = old_apps.get_model("lichca", "Branch")
            Grant = old_apps.get_model("lichca", "ManagerBranch")
            Staff = old_apps.get_model("lichca", "Employee")
            Workplace = old_apps.get_model("lichca", "EmployeeBranch")
            branches = [
                Branch.objects.create(code=f"ROLE-{i}", name=f"Chi nhánh thử {i}")
                for i in range(3)
            ]
            former_hr, former_ops, current_manager, current_admin = [
                User.objects.create(username=f"role-migration-{suffix}")
                for suffix in ("hr", "ops", "manager", "admin")
            ]
            grants = [
                Grant.objects.create(user=former_hr, branch=branches[0], role="HR"),
                Grant.objects.create(user=former_ops, branch=branches[1], role="OPERATIONS"),
                Grant.objects.create(user=current_manager, branch=branches[0], role="MANAGER"),
                Grant.objects.create(user=current_admin, branch=branches[0], role="ADMIN"),
            ]
            # A representative historical linked account must not be stripped or
            # silently promoted just because its branch role is normalized.
            employee = Staff.objects.create(
                user=former_hr, home_branch=branches[0], code="ROLE-EMP", display_name="Nhân viên thử",
                started_on=date(2026, 1, 1), date_of_birth=date(1990, 1, 1),
            )
            workplace = Workplace.objects.create(employee=employee, branch=branches[1])
            expected = {
                grant.pk: (grant.user_id, grant.branch_id, role)
                for grant, role in zip(grants, ("MANAGER", "MANAGER", "MANAGER", "ADMIN"))
            }

            def snapshot(model):
                return {
                    pk: (user_id, branch_id, role)
                    for pk, user_id, branch_id, role in model.objects.values_list("pk", "user_id", "branch_id", "role")
                }

            self.migrate(self.NEW)
            self.assertEqual(snapshot(ManagerBranch), expected)
            self.assertSetEqual(set(ManagerBranch.Role.values), {"MANAGER", "ADMIN"})
            User = get_user_model()
            for actor_id, branch in ((former_hr.pk, branches[0]), (former_ops.pk, branches[1])):
                with self.subTest(actor=actor_id):
                    actor = User.objects.get(pk=actor_id)
                    self.assertTrue(actor.is_active)
                    self.assertFalse(actor.is_staff or actor.is_superuser or is_admin(actor))
                    self.assertEqual(list(managed_branches(actor).values_list("pk", flat=True)), [branch.pk])
            self.assertTrue(is_admin(User.objects.get(pk=current_admin.pk)))
            self.assertEqual(
                managed_profiles(User.objects.get(pk=former_hr.pk)).get().pk, employee.pk,
            )
            self.assertFalse(
                managed_profiles(User.objects.get(pk=former_ops.pk)).filter(pk=employee.pk).exists(),
            )
            self.assertEqual(
                (Employee.objects.get(pk=employee.pk).user_id, Employee.objects.get(pk=employee.pk).home_branch_id),
                (former_hr.pk, branches[0].pk),
            )
            self.assertTrue(
                EmployeeBranch.objects.filter(pk=workplace.pk, employee_id=employee.pk, branch_id=branches[1].pk).exists(),
            )

            for invalid_role in ("HR", "OPERATIONS"):
                with self.subTest(role=invalid_role):
                    grant = ManagerBranch.objects.get(pk=grants[0].pk)
                    grant.role = invalid_role
                    with self.assertRaises(ValidationError):
                        grant.full_clean()
                    # Direct persistence without model validation must still fail.
                    with self.assertRaises(IntegrityError), transaction.atomic():
                        ManagerBranch.objects.filter(pk=grant.pk).update(role=invalid_role)
            self.assertEqual(snapshot(ManagerBranch), expected)

            rolled_back = self.migrate(self.OLD)
            OldGrant = rolled_back.get_model("lichca", "ManagerBranch")
            # Schema rollback is supported, but a normalized role is never
            # guessed back into one of the two obsolete business labels.
            self.assertEqual(snapshot(OldGrant), expected)
            self.assertEqual(OldGrant.objects.filter(pk=grants[0].pk).update(role="HR"), 1)
            self.migrate(self.NEW)
            self.assertEqual(snapshot(ManagerBranch), expected)
        finally:
            executor = MigrationExecutor(connection)
            executor.migrate(executor.loader.graph.leaf_nodes())
