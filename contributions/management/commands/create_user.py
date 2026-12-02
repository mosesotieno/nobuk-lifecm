from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model


class Command(BaseCommand):
    help = 'Create or update the extra test user'

    def handle(self, *args, **options):
        User = get_user_model()

        user, created = User.objects.get_or_create(username='kahanda_test')
        user.set_password('Kahanda@2026')
        user.email = 'staff@example.com'
        user.save()

        self.stdout.write(f'{"Created" if created else "Updated"} user {user.username}')