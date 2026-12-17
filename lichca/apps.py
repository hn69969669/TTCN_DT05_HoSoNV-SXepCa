from django.apps import AppConfig


class LichcaConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'lichca'

    def ready(self):
        from django.db.backends.signals import connection_created
        from .demo_safety import reject_marked_demo

        connection_created.connect(reject_marked_demo, dispatch_uid="lichca.reject_marked_demo")
