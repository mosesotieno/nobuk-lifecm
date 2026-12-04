from pathlib import Path

from django.core.management.base import BaseCommand

from contributions.models import Member
from contributions.reports.report_generator import (
    build_member_report
)


class Command(BaseCommand):

    help = "Generate member contribution statements"

    def handle(self, *args, **kwargs):

        output_dir = Path("reports/individuals")
        output_dir.mkdir(
            parents=True,
            exist_ok=True,
        )

        for member in Member.objects.order_by(
            "full_name"
        ):

            contributions = (
                member.contributions
                .select_related(
                    "event"
                )
            )

            if not contributions.exists():
                continue

            filename = (
                output_dir /
                f"{member.full_name}.pdf"
            )

            self.stdout.write(
                f"Generating {filename.name}"
            )

            build_member_report(
                member=member,
                contributions=contributions,
                output_file=str(filename),
            )

        self.stdout.write(
            self.style.SUCCESS(
                "Report generation complete."
            )
        )