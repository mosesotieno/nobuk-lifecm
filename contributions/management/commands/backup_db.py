import datetime
from pathlib import Path

from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.conf import settings


class Command(BaseCommand):
    help = "Back up contributions + auth.User to a timestamped JSON file in backups/."

    def add_arguments(self, parser):
        parser.add_argument(
            '--apps',
            nargs='+',
            default=['contributions', 'auth.User'],
            help="Apps/models to dump (default: contributions auth.User)",
        )

    def handle(self, *args, **options):
        backup_dir = Path(settings.BASE_DIR) 
        outfile = backup_dir / f'db_data.json'

        call_command(
            'dumpdata',
            *options['apps'],
            indent=2,
            output=str(outfile),
        )
        self.stdout.write(self.style.SUCCESS(f'Backup written: {outfile}'))