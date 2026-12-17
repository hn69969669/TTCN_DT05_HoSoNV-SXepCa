from django.db import migrations, models


def consolidate_branch_roles(apps, schema_editor):
    grants = apps.get_model("lichca", "ManagerBranch").objects.using(schema_editor.connection.alias)
    # Runtime already granted the same branch scope to all three old codes.
    grants.filter(role__in=("HR", "OPERATIONS")).update(role="MANAGER")


class Migration(migrations.Migration):
    dependencies = [("lichca", "0017_merge_production_gates")]
    operations = [
        # Reverting the schema cannot reconstruct the two original labels.
        migrations.RunPython(consolidate_branch_roles, migrations.RunPython.noop),
        migrations.RemoveConstraint(model_name="managerbranch", name="ck_manager_branch_role"),
        migrations.AlterField(
            model_name="managerbranch",
            name="role",
            field=models.CharField(
                choices=[("ADMIN", "Quản trị hệ thống"), ("MANAGER", "Quản lý chi nhánh")],
                default="MANAGER",
                max_length=10,
            ),
        ),
        migrations.AddConstraint(
            model_name="managerbranch",
            constraint=models.CheckConstraint(
                condition=models.Q(role__in=["ADMIN", "MANAGER"]),
                name="ck_manager_branch_role",
            ),
        ),
    ]
