from django.apps import AppConfig


class NewportalConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'NewPortal'

    def ready(self):
        import NewPortal.signals