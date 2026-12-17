from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("lichca", "0013_employee_positions_availability_notifications"),
    ]

    operations = [
        migrations.CreateModel(
            name="ShiftBatchReceipt",
            fields=[
                ("nonce", models.CharField(max_length=32, primary_key=True, serialize=False)),
                ("request_digest", models.CharField(max_length=64)),
                ("shift_codes", models.TextField()),
            ],
        ),
    ]
