from django.apps import AppConfig


class ContributionsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'contributions'


# class MembersConfig(AppConfig):
#     default_auto_field = 'django.db.models.BigAutoField'
#     name = 'chianda_system'

#     def ready(self):
#         import contributions.signals  # 👈 ensures signals are registered