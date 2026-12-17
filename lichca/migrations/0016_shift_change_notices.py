import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("lichca", "0013_employee_positions_availability_notifications")]

    operations = [
        migrations.AddField(
            model_name="employeenotification",
            name="shift_event",
            field=models.ForeignKey(
                blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, to="lichca.shiftevent",
            ),
        ),
        migrations.AddField(
            model_name="employeenotification",
            name="read_at",
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddConstraint(
            model_name="employeenotification",
            constraint=models.UniqueConstraint(
                fields=("employee", "shift_event"),
                condition=models.Q(shift_event__isnull=False),
                name="uq_notice_emp_shift_event",
            ),
        ),
    ]
