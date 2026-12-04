from django.db import migrations


def retire_fictional_defaults(apps, schema_editor):
    EvidenceType = apps.get_model("lichca", "EvidenceType")
    PositionRequirement = apps.get_model("lichca", "PositionRequirement")
    # Preserve certificates/requests/history. Only remove the fictional default rule.
    codes = ["GIAY_BEP", "DAO_TAO_PCCC"]
    retired = EvidenceType.objects.using(schema_editor.connection.alias).filter(code__in=codes)
    PositionRequirement.objects.using(schema_editor.connection.alias).filter(evidence_type__in=retired).delete()
    retired.update(is_custom=True, active=False)


class Migration(migrations.Migration):
    dependencies = [("lichca", "0008_expanded_labor_compliance")]
    operations = [migrations.RunPython(retire_fictional_defaults, migrations.RunPython.noop)]
