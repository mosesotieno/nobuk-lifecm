# contributions/reports/report_generator.py

from datetime import datetime
from decimal import Decimal
import io

from django.db.models import Count, Sum

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import (
    getSampleStyleSheet,
    ParagraphStyle,
)
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    PageBreak,
)

try:
    from matplotlib.figure import Figure
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    import matplotlib.dates as mdates

    HAS_MPL = True
except ImportError:
    HAS_MPL = False


def format_money(value):
    value = value or Decimal("0")
    return f"{float(value):,.2f}"


def build_member_report(
    member,
    contributions,
    output_file,
):

    doc = SimpleDocTemplate(
        output_file,
        pagesize=A4,
        leftMargin=0.5 * inch,
        rightMargin=0.5 * inch,
        topMargin=0.5 * inch,
        bottomMargin=0.5 * inch,
    )

    styles = getSampleStyleSheet()
    elements = []

    # --------------------------------------------------
    # TITLE
    # --------------------------------------------------

    title_style = ParagraphStyle(
        "Title",
        parent=styles["Heading1"],
        alignment=1,
        fontSize=18,
        textColor=colors.HexColor("#1a472a"),
    )

    subtitle_style = ParagraphStyle(
        "Subtitle",
        parent=styles["Heading2"],
        alignment=1,
        fontSize=13,
        textColor=colors.grey,
    )

    elements.append(
        Paragraph(
            "LifeCM Building Initiative",
            title_style,
        )
    )

    elements.append(
        Paragraph(
            f"Contribution Statement for {member.full_name}",
            subtitle_style,
        )
    )

    elements.append(Spacer(1, 12))

    # --------------------------------------------------
    # TOTALS
    # --------------------------------------------------

    totals = contributions.aggregate(
        total_amount=Sum("amount"),
        contribution_count=Count("id"),
    )

    member_total = totals["total_amount"] or Decimal("0")
    member_count = totals["contribution_count"] or 0

    # --------------------------------------------------
    # THANK YOU
    # --------------------------------------------------

    thank_you_style = ParagraphStyle(
        "ThankYou",
        parent=styles["Normal"],
        leading=18,
        fontSize=11,
    )

    message = f"""
    Dear <b>{member.full_name}</b>,<br/><br/>

    Thank you for your generous support of the
    LifeCM Building Initiative.

    Our records indicate that you have contributed
    a cumulative amount of
    <b>Ksh {format_money(member_total)}</b>
    across
    <b>{member_count}</b>
    contribution(s).

    Your faithfulness and sacrifice continue to
    make this vision possible.

    <br/><br/>

    With heartfelt appreciation,<br/>
    <b>LifeCM Development Committee</b>
    """

    letter_box = Table(
        [[Paragraph(message, thank_you_style)]],
        colWidths=[7 * inch]
    )

    letter_box.setStyle(
        TableStyle([
            (
                'BACKGROUND',
                (0, 0),
                (-1, -1),
                colors.HexColor('#faf7ee')
            ),
            (
                'BOX',
                (0, 0),
                (-1, -1),
                1.5,
                colors.HexColor('#d4af37')
            ),
            ('LEFTPADDING', (0,0), (-1,-1), 15),
            ('RIGHTPADDING', (0,0), (-1,-1), 15),
            ('TOPPADDING', (0,0), (-1,-1), 15),
            ('BOTTOMPADDING', (0,0), (-1,-1), 15),
        ])
    )

    elements.append(letter_box)
    elements.append(Spacer(1, 15))

    elements.append(
        Paragraph(
            f"Generated on {datetime.now():%d %B %Y %H:%M}",
            styles["Normal"],
        )
    )

    elements.append(Spacer(1, 20))

    # --------------------------------------------------
    # EVENT SUMMARY
    # --------------------------------------------------

    summary = (
        contributions
        .values(
            "event__name",
            "event__date",
        )
        .annotate(
            contribution_count=Count("id"),
            total_amount=Sum("amount"),
        )
        .order_by(
            "event__date",
            "event__name",
        )
    )

    summary_data = [[
        "Event",
        "Date",
        "Contributions",
        "Amount (Ksh)"
    ]]

    for row in summary:

        summary_data.append([
            row["event__name"],
            (
                row["event__date"].strftime("%d-%b-%Y")
                if row["event__date"] else ""
            ),
            str(row["contribution_count"]),
            format_money(row["total_amount"]),
        ])

    summary_data.append([
        "GRAND TOTAL",
        "",
        str(member_count),
        format_money(member_total),
    ])

    summary_table = Table(
        summary_data,
        colWidths=[
            3.0 * inch,
            1.2 * inch,
            1.0 * inch,
            1.5 * inch,
        ]
    )

    summary_table.setStyle(
        TableStyle([
            ('BACKGROUND',(0,0),(-1,0),
             colors.HexColor('#1a472a')),
            ('TEXTCOLOR',(0,0),(-1,0),
             colors.white),
            ('FONTNAME',(0,0),(-1,0),
             'Helvetica-Bold'),
            ('GRID',(0,0),(-1,-1),
             0.5,
             colors.black),
            ('BACKGROUND',(0,-1),(-1,-1),
             colors.HexColor('#d4af37')),
            ('FONTNAME',(0,-1),(-1,-1),
             'Helvetica-Bold'),
            ('ALIGN',(3,1),(3,-1),
             'RIGHT'),
        ])
    )

    elements.append(
        Paragraph(
            "Event Summary",
            styles["Heading2"]
        )
    )

    elements.append(summary_table)

    # --------------------------------------------------
    # TIMELINE CHART
    # --------------------------------------------------

    if HAS_MPL:

        timeline = list(
            contributions
            .exclude(date_collected=None)
            .order_by("date_collected")
        )

        if len(timeline) > 1:

            fig = Figure(figsize=(7, 3))
            ax = fig.add_subplot(111)

            dates = []
            totals = []

            running = 0

            for c in timeline:
                running += float(c.amount)

                dates.append(c.date_collected)
                totals.append(running)

            ax.plot(
                dates,
                totals,
                color="#1a472a",
                linewidth=2
            )

            ax.set_title(
                "Contribution Timeline"
            )

            ax.xaxis.set_major_formatter(
                mdates.DateFormatter("%b-%Y")
            )

            ax.grid(True)

            buffer = io.BytesIO()

            FigureCanvasAgg(fig).print_png(buffer)

            from reportlab.platypus import Image

            buffer.seek(0)

            elements.append(Spacer(1, 20))
            elements.append(
                Image(
                    buffer,
                    width=6.5 * inch,
                    height=3 * inch,
                )
            )

    elements.append(PageBreak())

    # --------------------------------------------------
    # DETAILS
    # --------------------------------------------------

    detail_data = [[
        "Date",
        "Event",
        "Amount",
        "Group",
        "Code",
    ]]

    for item in contributions.order_by(
        "date_collected",
        "created_at"
    ):

        detail_data.append([
            (
                item.date_collected.strftime("%d-%b-%Y")
                if item.date_collected else ""
            ),
            item.event.name,
            format_money(item.amount),
            item.group,
            item.payment_code,
        ])

    details_table = Table(
        detail_data,
        colWidths=[
            1.1 * inch,
            2.5 * inch,
            1.0 * inch,
            1.4 * inch,
            1.5 * inch,
        ]
    )

    details_table.setStyle(
        TableStyle([
            ('BACKGROUND',(0,0),(-1,0),
             colors.HexColor('#1a472a')),
            ('TEXTCOLOR',(0,0),(-1,0),
             colors.white),
            ('FONTNAME',(0,0),(-1,0),
             'Helvetica-Bold'),
            ('GRID',(0,0),(-1,-1),
             0.5,
             colors.grey),
            ('ROWBACKGROUNDS',
             (0,1),
             (-1,-1),
             [
                 colors.white,
                 colors.HexColor("#f5f5f5")
             ]),
            ('ALIGN',
             (2,1),
             (2,-1),
             'RIGHT')
        ])
    )

    elements.append(
        Paragraph(
            "Detailed Contribution History",
            styles["Heading2"]
        )
    )

    elements.append(Spacer(1, 10))
    elements.append(details_table)

    doc.build(elements)# contributions/reports/report_generator.py

from datetime import datetime
from decimal import Decimal
import io

from django.db.models import Count, Sum

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import (
    getSampleStyleSheet,
    ParagraphStyle,
)
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    PageBreak,
)

try:
    from matplotlib.figure import Figure
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    import matplotlib.dates as mdates

    HAS_MPL = True
except ImportError:
    HAS_MPL = False


def format_money(value):
    value = value or Decimal("0")
    return f"{float(value):,.2f}"


def build_member_report(
    member,
    contributions,
    output_file,
):

    doc = SimpleDocTemplate(
        output_file,
        pagesize=A4,
        leftMargin=0.5 * inch,
        rightMargin=0.5 * inch,
        topMargin=0.5 * inch,
        bottomMargin=0.5 * inch,
    )

    styles = getSampleStyleSheet()
    elements = []

    # --------------------------------------------------
    # TITLE
    # --------------------------------------------------

    title_style = ParagraphStyle(
        "Title",
        parent=styles["Heading1"],
        alignment=1,
        fontSize=18,
        textColor=colors.HexColor("#1a472a"),
    )

    subtitle_style = ParagraphStyle(
        "Subtitle",
        parent=styles["Heading2"],
        alignment=1,
        fontSize=13,
        textColor=colors.grey,
    )

    elements.append(
        Paragraph(
            "LifeCM Building Initiative",
            title_style,
        )
    )

    elements.append(
        Paragraph(
            f"Contribution Statement for {member.full_name}",
            subtitle_style,
        )
    )

    elements.append(Spacer(1, 12))

    # --------------------------------------------------
    # TOTALS
    # --------------------------------------------------

    totals = contributions.aggregate(
        total_amount=Sum("amount"),
        contribution_count=Count("id"),
    )

    member_total = totals["total_amount"] or Decimal("0")
    member_count = totals["contribution_count"] or 0

    # --------------------------------------------------
    # THANK YOU
    # --------------------------------------------------

    thank_you_style = ParagraphStyle(
        "ThankYou",
        parent=styles["Normal"],
        leading=18,
        fontSize=11,
    )

    message = f"""
    Dear <b>{member.full_name}</b>,<br/><br/>

    Thank you for your generous support of the
    LifeCM Building Initiative.

    Our records indicate that you have contributed
    a cumulative amount of
    <b>Ksh {format_money(member_total)}</b>
    across
    <b>{member_count}</b>
    contribution(s).

    Your faithfulness and sacrifice continue to
    make this vision possible.

    <br/><br/>

    With heartfelt appreciation,<br/>
    <b>LifeCM Development Committee</b>
    """

    letter_box = Table(
        [[Paragraph(message, thank_you_style)]],
        colWidths=[7 * inch]
    )

    letter_box.setStyle(
        TableStyle([
            (
                'BACKGROUND',
                (0, 0),
                (-1, -1),
                colors.HexColor('#faf7ee')
            ),
            (
                'BOX',
                (0, 0),
                (-1, -1),
                1.5,
                colors.HexColor('#d4af37')
            ),
            ('LEFTPADDING', (0,0), (-1,-1), 15),
            ('RIGHTPADDING', (0,0), (-1,-1), 15),
            ('TOPPADDING', (0,0), (-1,-1), 15),
            ('BOTTOMPADDING', (0,0), (-1,-1), 15),
        ])
    )

    elements.append(letter_box)
    elements.append(Spacer(1, 15))

    elements.append(
        Paragraph(
            f"Generated on {datetime.now():%d %B %Y %H:%M}",
            styles["Normal"],
        )
    )

    elements.append(Spacer(1, 20))

    # --------------------------------------------------
    # EVENT SUMMARY
    # --------------------------------------------------

    summary = (
        contributions
        .values(
            "event__name",
            "event__date",
        )
        .annotate(
            contribution_count=Count("id"),
            total_amount=Sum("amount"),
        )
        .order_by(
            "event__date",
            "event__name",
        )
    )

    summary_data = [[
        "Event",
        "Date",
        "Contributions",
        "Amount (Ksh)"
    ]]

    for row in summary:

        summary_data.append([
            row["event__name"],
            (
                row["event__date"].strftime("%d-%b-%Y")
                if row["event__date"] else ""
            ),
            str(row["contribution_count"]),
            format_money(row["total_amount"]),
        ])

    summary_data.append([
        "GRAND TOTAL",
        "",
        str(member_count),
        format_money(member_total),
    ])

    summary_table = Table(
        summary_data,
        colWidths=[
            3.0 * inch,
            1.2 * inch,
            1.0 * inch,
            1.5 * inch,
        ]
    )

    summary_table.setStyle(
        TableStyle([
            ('BACKGROUND',(0,0),(-1,0),
             colors.HexColor('#1a472a')),
            ('TEXTCOLOR',(0,0),(-1,0),
             colors.white),
            ('FONTNAME',(0,0),(-1,0),
             'Helvetica-Bold'),
            ('GRID',(0,0),(-1,-1),
             0.5,
             colors.black),
            ('BACKGROUND',(0,-1),(-1,-1),
             colors.HexColor('#d4af37')),
            ('FONTNAME',(0,-1),(-1,-1),
             'Helvetica-Bold'),
            ('ALIGN',(3,1),(3,-1),
             'RIGHT'),
        ])
    )

    elements.append(
        Paragraph(
            "Event Summary",
            styles["Heading2"]
        )
    )

    elements.append(summary_table)

    # --------------------------------------------------
    # TIMELINE CHART
    # --------------------------------------------------

    if HAS_MPL:

        timeline = list(
            contributions
            .exclude(date_collected=None)
            .order_by("date_collected")
        )

        if len(timeline) > 1:

            fig = Figure(figsize=(7, 3))
            ax = fig.add_subplot(111)

            dates = []
            totals = []

            running = 0

            for c in timeline:
                running += float(c.amount)

                dates.append(c.date_collected)
                totals.append(running)

            ax.plot(
                dates,
                totals,
                color="#1a472a",
                linewidth=2
            )

            ax.set_title(
                "Contribution Timeline"
            )

            ax.xaxis.set_major_formatter(
                mdates.DateFormatter("%b-%Y")
            )

            ax.grid(True)

            buffer = io.BytesIO()

            FigureCanvasAgg(fig).print_png(buffer)

            from reportlab.platypus import Image

            buffer.seek(0)

            elements.append(Spacer(1, 20))
            elements.append(
                Image(
                    buffer,
                    width=6.5 * inch,
                    height=3 * inch,
                )
            )

    elements.append(PageBreak())

    # --------------------------------------------------
    # DETAILS
    # --------------------------------------------------

    detail_data = [[
        "Date",
        "Event",
        "Amount",
        "Group",
        "Code",
    ]]

    for item in contributions.order_by(
        "date_collected",
        "created_at"
    ):

        detail_data.append([
            (
                item.date_collected.strftime("%d-%b-%Y")
                if item.date_collected else ""
            ),
            item.event.name,
            format_money(item.amount),
            item.group,
            item.payment_code,
        ])

    details_table = Table(
        detail_data,
        colWidths=[
            1.1 * inch,
            2.5 * inch,
            1.0 * inch,
            1.4 * inch,
            1.5 * inch,
        ]
    )

    details_table.setStyle(
        TableStyle([
            ('BACKGROUND',(0,0),(-1,0),
             colors.HexColor('#1a472a')),
            ('TEXTCOLOR',(0,0),(-1,0),
             colors.white),
            ('FONTNAME',(0,0),(-1,0),
             'Helvetica-Bold'),
            ('GRID',(0,0),(-1,-1),
             0.5,
             colors.grey),
            ('ROWBACKGROUNDS',
             (0,1),
             (-1,-1),
             [
                 colors.white,
                 colors.HexColor("#f5f5f5")
             ]),
            ('ALIGN',
             (2,1),
             (2,-1),
             'RIGHT')
        ])
    )

    elements.append(
        Paragraph(
            "Detailed Contribution History",
            styles["Heading2"]
        )
    )

    elements.append(Spacer(1, 10))
    elements.append(details_table)

    doc.build(elements)