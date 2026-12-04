# contributions/services/member_reports.py

from pathlib import Path

from django.conf import settings

from contributions.models import (
    Member,
)

from contributions.reports.report_generator import (
    build_member_report,
)


def generate_member_report(
    member,
    output_dir=None,
):
    """
    Generate a contribution statement PDF
    for a single member.

    Returns:
        Path | None
    """

    contributions = (
        member.contributions
        .select_related("event")
        .order_by(
            "date_collected",
            "created_at",
        )
    )

    if not contributions.exists():
        return None

    if output_dir is None:
        output_dir = (
            Path(settings.MEDIA_ROOT)
            / "reports"
            / "individuals"
        )

    output_dir = Path(output_dir)

    output_dir.mkdir(
        parents=True,
        exist_ok=True,
    )

    filename = f"{member.full_name}.pdf"

    output_file = (
        output_dir / filename
    )

    build_member_report(
        member=member,
        contributions=contributions,
        output_file=str(output_file),
    )

    return output_file


def generate_all_member_reports(
    output_dir=None,
):
    """
    Generate reports for all members.

    Returns:
        list[Path]
    """

    if output_dir is None:
        output_dir = (
            Path(settings.MEDIA_ROOT)
            / "reports"
            / "individuals"
        )

    reports = []

    members = (
        Member.objects
        .order_by("full_name")
    )

    for member in members:

        report = generate_member_report(
            member=member,
            output_dir=output_dir,
        )

        if report:
            reports.append(report)

    return reports


def generate_selected_member_reports(
    member_ids,
    output_dir=None,
):
    """
    Generate reports for selected members.

    Args:
        member_ids: iterable of Member IDs

    Returns:
        list[Path]
    """

    if output_dir is None:
        output_dir = (
            Path(settings.MEDIA_ROOT)
            / "reports"
            / "individuals"
        )

    reports = []

    members = (
        Member.objects
        .filter(
            id__in=member_ids
        )
        .order_by("full_name")
    )

    for member in members:

        report = generate_member_report(
            member=member,
            output_dir=output_dir,
        )

        if report:
            reports.append(report)

    return reports