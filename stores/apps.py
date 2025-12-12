from django.apps import AppConfig


class StoresConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'stores'
    
    def ready(self):
        """Import signals when the app is ready"""
        import stores.signals
