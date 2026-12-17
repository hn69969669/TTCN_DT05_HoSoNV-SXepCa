import django.db.models.deletion
from django.core.validators import MinValueValidator
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("lichca", "0013_employee_positions_availability_notifications")]
    operations = [
        migrations.CreateModel(
            name="StaffingFloor",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("minimum_on_duty", models.PositiveSmallIntegerField(validators=[MinValueValidator(1)])),
                ("branch", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to="lichca.branch")),
                ("position", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to="lichca.position")),
            ],
            options={"constraints": [
                models.UniqueConstraint(fields=("branch", "position"), name="uq_staffing_floor_branch_position"),
                models.CheckConstraint(condition=models.Q(minimum_on_duty__gt=0), name="ck_staffing_floor_positive"),
            ]},
        ),
    ]
