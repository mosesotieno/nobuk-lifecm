from pathlib import Path

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Back up contributions and auth.User to JSON."

    def add_arguments(self, parser):
        parser.add_argument(
            "--apps",
            nargs="+",
            default=["contributions", "auth.User"],
            help="Apps/models to dump (default: contributions auth.User)",
        )

    def handle(self, *args, **options):
        outfile = Path(settings.BASE_DIR) / "db_data.json"

        # Force UTF-8 regardless of Windows code page
        with open(outfile, "w", encoding="utf-8") as fh:
            call_command(
                "dumpdata",
                *options["apps"],
                indent=2,
                stdout=fh,
                use_natural_foreign_keys=True,
                use_natural_primary_keys=True,
            )

        self.stdout.write(
            self.style.SUCCESS(f"Backup written: {outfile}")
        )