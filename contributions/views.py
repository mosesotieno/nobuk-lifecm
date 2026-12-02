from django.shortcuts import render, redirect, get_object_or_404
from django.db.models import Sum, Count, Q
from django.http import HttpResponse, Http404
from django.views.generic import ListView, CreateView, UpdateView, DeleteView, DetailView
from django.contrib import messages
from django.urls import reverse_lazy
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.forms import PasswordChangeForm
from django.core.exceptions import PermissionDenied

from .models import Member, Event, Contribution, UserProfile
from .forms import (
     UserProfileForm, MemberForm, CustomUserCreationForm,
    EventForm, ContributionForm, UserForm, MemberUpdateForm
)
from .mixins import LeaderRequiredMixin, MemberRequiredMixin, OwnContributionsOnlyMixin

import pandas as pd
from io import BytesIO
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter, A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import inch
import datetime
import re

def is_leader(user):
    """Check if user is a leader"""
    return user.is_authenticated and (
        user.is_staff or 
        hasattr(user, 'userprofile') and 
        user.userprofile.is_leader
    )


def index(request):
    """Homepage view with statistics"""
    total_members = Member.objects.count()
    #reg_members = Member.objects.filter(amount__gt=0).count()
    total_events = Event.objects.count()
    total_contributions = Contribution.objects.count()
    total_amount = Contribution.objects.aggregate(total=Sum('amount'))['total'] or 0
    
    event_totals = Event.objects.annotate(total_amount=Sum('contributions__amount'),
                                          contribution_count=Count('contributions')).values('name', 'total_amount', 'contribution_count')
    
    if request.user.is_authenticated:
        recent_contributions = Contribution.objects.select_related('member', 'event').order_by('-created_at', '-id')[:3]
    else:
        recent_contributions = Contribution.objects.filter(
            member=getattr(request.user, 'member_profile', None)
        ).select_related('member', 'event').order_by('-created_at', '-id')[:3]
    
    context = {
        'total_members': total_members,
        #'reg_members': reg_members,
        'total_events': total_events,
        'total_contributions': total_contributions,
        'total_amount': total_amount,
        'event_totals': event_totals,
        'recent_contributions': recent_contributions,
        'is_leader': is_leader(request.user),
    }
    return render(request, 'contributions/index.html', context)


def register(request):
    """User registration view"""
    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            messages.success(request, 'Account created successfully!')
            return redirect('index')
    else:
        form = CustomUserCreationForm()
    
    return render(request, 'registration/register.html', {'form': form})


# List Views
class MemberListView(ListView):
    model = Member

    template_name = 'contributions/member_list.html'
    context_object_name = 'members'
    ordering = ['full_name']


class EventListView(ListView):
    model = Event
    template_name = 'contributions/event_list.html'
    context_object_name = 'events' 
    ordering = ['date']

    def get_queryset(self):
        # Annotate each event with its total contributions amount
        return Event.objects.annotate(
            total_amount=Sum('contributions__amount')
        ).order_by('date')


# Detail Views
class ContributionDetailView(OwnContributionsOnlyMixin, DetailView):
    model = Contribution
    template_name = 'contributions/contribution_detail.html'
    context_object_name = 'contribution'


# Create Views
class MemberCreateView(LeaderRequiredMixin, CreateView):
    model = Member
    form_class = MemberForm
    template_name = 'contributions/member_form.html'
    success_url = reverse_lazy('contributions:member-list')
    
    def form_valid(self, form):
        messages.success(self.request, 'Member added successfully!')
        return super().form_valid(form)


class EventCreateView(LeaderRequiredMixin, CreateView):
    model = Event
    form_class = EventForm
    template_name = 'contributions/event_form.html'
    success_url = reverse_lazy('contributions:event-list')
    
    def form_valid(self, form):
        messages.success(self.request, 'Event added successfully!')
        return super().form_valid(form)


class ContributionCreateView(LeaderRequiredMixin, CreateView):
    model = Contribution
    form_class = ContributionForm
    template_name = 'contributions/contribution_form.html'
    success_url = reverse_lazy('contribution-list')
    
    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        # Get member_id from URL parameter
        member_id = self.request.GET.get('member')
        if member_id:
            try:
                member = Member.objects.get(id=member_id)
                kwargs['member'] = member
            except Member.DoesNotExist:
                pass
        return kwargs
    
    def get_initial(self):
        initial = super().get_initial()
        member_id = self.request.GET.get('member')
        if member_id:
            try:
                member = Member.objects.get(id=member_id)
                initial['member'] = member.id
            except Member.DoesNotExist:
                pass
        return initial
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        member_id = self.request.GET.get('member')
        if member_id:
            try:
                context['selected_member'] = Member.objects.get(id=member_id)
            except Member.DoesNotExist:
                pass
        return context
    
    def form_valid(self, form):
        # Ensure member is set if coming from parameter
        member_id = self.request.GET.get('member')
        if member_id and not form.instance.member_id:
            try:
                form.instance.member = Member.objects.get(id=member_id)
            except Member.DoesNotExist:
                pass
        messages.success(self.request, 'Contribution added successfully!')
        return super().form_valid(form)
    
# Update Views
class ContributionUpdateView(LeaderRequiredMixin, UpdateView):
    model = Contribution
    form_class = ContributionForm
    template_name = 'contributions/contribution_form.html'
    success_url = reverse_lazy('contribution-list')
    
    def form_valid(self, form):
        messages.success(self.request, 'Contribution updated successfully!')
        return super().form_valid(form)

class ContributionListView(OwnContributionsOnlyMixin, ListView):
    model = Contribution
    template_name = 'contributions/contribution_list.html'
    context_object_name = 'contributions'
    ordering = ['-created_at']
    
    def get_queryset(self):
        queryset = super().get_queryset()
        
        # Filter by member if parameter is provided
        member_id = self.request.GET.get('member')
        if member_id:
            queryset = queryset.filter(member_id=member_id)
        
        # If user is not a leader, only show their own contributions
        if not is_leader(self.request.user):
            if hasattr(self.request.user, 'member_profile'):
                queryset = queryset.filter(member=self.request.user.member_profile)
            else:
                queryset = queryset.none()
        
        return queryset
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['is_leader'] = is_leader(self.request.user)
        context['all_events'] = Event.objects.order_by('name')
        context['total_contributions'] = self.object_list.count() 
        
        # Calculate total amount
        context['total_amount'] = self.object_list.aggregate(
            total=Sum('amount')
        )['total'] or 0
        
        # Calculate unique members count
        context['unique_members'] = self.object_list.values('member').distinct().count()
    
        # Get the member object if filtered
        member_id = self.request.GET.get('member')
        if member_id:
            try:
                context['filtered_member'] = Member.objects.get(id=member_id)
            except Member.DoesNotExist:
                pass
        # Get the event object if filtered
        event_id = self.request.GET.get('event')
        if event_id:
            try:
                context['filtered_event'] = Event.objects.get(id=event_id)
            except Event.DoesNotExist:
                pass
        return context

# Delete Views
class ContributionDeleteView(LeaderRequiredMixin, DeleteView):
    model = Contribution
    template_name = 'contributions/contribution_confirm_delete.html'
    success_url = reverse_lazy('contribution-list')
    
    def delete(self, request, *args, **kwargs):
        messages.success(self.request, 'Contribution deleted successfully!')
        return super().delete(request, *args, **kwargs)


@login_required
def profile(request):
    """View user profile"""
    user_profile = getattr(request.user, 'userprofile', None)
    member_profile = getattr(request.user, 'member_profile', None)
    
    # Calculate user contributions
    total_amount = 0
    contribution_count = 0
    recent_contributions = []
    
    if hasattr(request.user, 'member_profile') and request.user.member_profile:
        total_amount = Contribution.objects.filter(
            member=request.user.member_profile
        ).aggregate(total=Sum('amount'))['total'] or 0
        
        contribution_count = Contribution.objects.filter(
            member=request.user.member_profile
        ).count()
        
        recent_contributions = Contribution.objects.filter(
            member=request.user.member_profile
        ).select_related('event').order_by('-created_at')[:5]
    
    return render(request, 'registration/profile.html', {
        'user_profile': user_profile,
        'member_profile': member_profile,
        'total_amount': total_amount,
        'contribution_count': contribution_count,
        'recent_contributions': recent_contributions
    })


@login_required
def profile_update(request):
    """Update user profile"""
    user = request.user
    user_profile = getattr(user, 'userprofile', None)
    member_profile = getattr(user, 'member_profile', None)
    
    if request.method == 'POST':
        user_form = UserForm(request.POST, instance=user)
        profile_form = UserProfileForm(request.POST, instance=user_profile)
        member_form = MemberUpdateForm(request.POST, instance=member_profile)
        
        if user_form.is_valid() and profile_form.is_valid() and member_form.is_valid():
            user_form.save()
            profile_form.save()
            member_form.save()
            messages.success(request, 'Profile updated successfully!')
            return redirect('profile')
    else:
        user_form = UserForm(instance=user)
        profile_form = UserProfileForm(instance=user_profile)
        member_form = MemberUpdateForm(instance=member_profile)
    
    return render(request, 'registration/profile_update.html', {
        'user_form': user_form,
        'profile_form': profile_form,
        'member_form': member_form
    })


@login_required
def change_password(request):
    """Change user password"""
    if request.method == 'POST':
        form = PasswordChangeForm(request.user, request.POST)
        if form.is_valid():
            user = form.save()
            update_session_auth_hash(request, user)
            messages.success(request, 'Your password was successfully updated!')
            return redirect('profile')
        else:
            messages.error(request, 'Please correct the error below.')
    else:
        form = PasswordChangeForm(request.user)
    
    return render(request, 'registration/change_password.html', {'form': form})

# ---------- Export helpers ----------

def _safe_slug(s, maxlen=40):
    """Filename-safe slug: lowercase alnum + underscore, trimmed."""
    s = re.sub(r'[^a-zA-Z0-9_-]+', '_', s.lower()).strip('_')
    return (s or 'export')[:maxlen]


def _safe_sheet_name(name, maxlen=30):
    """Excel sheet names forbid []:*?/\\ and max out at 31 chars."""
    cleaned = re.sub(r'[\[\]:*?/\\]', '', name or '')
    return (cleaned or 'Sheet')[:maxlen]

# Export Functions
# ---------- Exports ----------

def export_contributions_excel(request):
    """
    Export contributions to Excel.

    Query params:
        ?event=<id>   -> export only that event
        (no param)    -> export all events
    """
    if not is_leader(request.user):
        raise PermissionDenied

    event_id = request.GET.get('event') or None
    event = None

    contributions_qs = Contribution.objects.select_related('member', 'event')
    events_qs = Event.objects.annotate(
        total_amount=Sum('contributions__amount')
    ).order_by('date')

    if event_id:
        event = get_object_or_404(Event, id=event_id)
        contributions_qs = contributions_qs.filter(event=event)
        events_qs = events_qs.filter(id=event_id)

    contributions = contributions_qs

    member_id = request.GET.get('member') or None
    member_obj = None
    if member_id:
        member_obj = get_object_or_404(Member, id=member_id)
        contributions_qs = contributions_qs.filter(member=member_obj)
        events_qs = events_qs.filter(contributions__member=member_obj).distinct()

    # --- Detailed rows ---
    detail_columns = [
        'Member Name', 'Contact', 'Email', 'Event', 'Event Date',
        'Amount (Ksh)', 'Group', 'Entry Date',
    ]
    detail_rows = [
        {
            'Member Name': c.member.full_name,
            'Contact': c.member.contact or '',
            'Email': c.member.email or '',
            'Event': c.event.name,
            'Event Date': c.event.date.strftime('%Y-%m-%d') if c.event.date else '',
            'Amount (Ksh)': float(c.amount),
            'Group': c.group or '',
            'Entry Date': c.created_at.strftime('%Y-%m-%d %H:%M'),
        }
        for c in contributions
    ]
    detail_df = pd.DataFrame(detail_rows, columns=detail_columns)

    # --- Summary rows ---
    summary_columns = ['Event', 'Date', 'Total Contributions', 'Total Amount (Ksh)']
    summary_rows = [
        {
            'Event': ev.name,
            'Date': ev.date.strftime('%Y-%m-%d') if ev.date else '',
            'Total Contributions': ev.contributions.count(),
            'Total Amount (Ksh)': float(ev.total_amount or 0),
        }
        for ev in events_qs
    ]

    overall_total = contributions.aggregate(total=Sum('amount'))['total'] or 0
    summary_rows.append({
        'Event': 'GRAND TOTAL',
        'Date': '',
        'Total Contributions': contributions.count(),
        'Total Amount (Ksh)': float(overall_total),
    })
    summary_df = pd.DataFrame(summary_rows, columns=summary_columns)

    # --- Response ---
    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    stamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
    if event:
        filename = f"lifecmnobuk_event_{_safe_slug(event.name)}_{stamp}.xlsx"
    else:
        filename = f"lifecmnobuk_contributions_{stamp}.xlsx"
    response['Content-Disposition'] = f'attachment; filename="{filename}"'

    detail_sheet_name = _safe_sheet_name(event.name if event else 'Contributions')

    with pd.ExcelWriter(response, engine='openpyxl') as writer:
        detail_df.to_excel(writer, sheet_name=detail_sheet_name, index=False)
        summary_df.to_excel(writer, sheet_name='Summary', index=False)

    return response


def export_contributions_pdf(request):
    """
    Export contributions to PDF.

    Optional filters (combinable):
        ?event=<id>   -> only that event
        ?member=<id>  -> only that member (adds thank-you letter, summary-only)

    Behavior:
        - No filters        -> all contributions, summary + details tables
        - ?event=<id>       -> event's contributions, summary + details tables
        - ?member=<id>      -> member's contributions, thank-you letter + summary only
        - ?member=&event=   -> member's contributions for that event, thank-you + summary only
    """
    if not is_leader(request.user):
        raise PermissionDenied

    event_id = request.GET.get('event') or None
    member_id = request.GET.get('member') or None

    event = None
    member_obj = None

    contributions_qs = Contribution.objects.select_related('member', 'event')
    if event_id:
        event = get_object_or_404(Event, id=event_id)
        contributions_qs = contributions_qs.filter(event=event)
    if member_id:
        member_obj = get_object_or_404(Member, id=member_id)
        contributions_qs = contributions_qs.filter(member=member_obj)

    contributions = contributions_qs.order_by('-event__date', 'member__full_name')

    # Summary queryset — annotations must respect the member filter
    events_qs = Event.objects.all()
    if event:
        events_qs = events_qs.filter(id=event.id)
    if member_obj:
        events_qs = events_qs.filter(contributions__member=member_obj)

    member_filter = Q(contributions__member=member_obj) if member_obj else Q()
    events_qs = events_qs.annotate(
        total_amount=Sum('contributions__amount', filter=member_filter),
        contribution_count=Count('contributions', filter=member_filter),
    ).distinct().order_by('date')

    # ---- Filename ----
    response = HttpResponse(content_type='application/pdf')
    stamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
    parts = ['lifecmnobuk']
    if event:
        parts.append(_safe_slug(event.name))
    if member_obj:
        parts.append(_safe_slug(member_obj.full_name))
    if len(parts) == 1:
        parts.append('contributions_report')
    filename = f"{'_'.join(parts)}_{stamp}.pdf"
    response['Content-Disposition'] = f'attachment; filename="{filename}"'

    # ---- Subtitle reflects filters ----
    if event and member_obj:
        subtitle_text = f"Contributions Report — {member_obj.full_name} / {event.name}"
    elif event:
        subtitle_text = f"Contributions Report — {event.name}"
    elif member_obj:
        subtitle_text = f"Contributions Report — {member_obj.full_name}"
    else:
        subtitle_text = "Contributions Report"

    # ---- ReportLab document ----
    from reportlab.lib.units import inch
    doc = SimpleDocTemplate(
        response, pagesize=A4,
        leftMargin=0.5 * inch, rightMargin=0.5 * inch,
        topMargin=0.5 * inch, bottomMargin=0.5 * inch,
    )
    elements = []
    styles = getSampleStyleSheet()

    # Title
    title_style = ParagraphStyle(
        'CustomTitle', parent=styles['Heading1'],
        fontSize=18, spaceAfter=5, alignment=1,
        textColor=colors.HexColor('#1a472a'),
    )
    elements.append(Paragraph("LifeCM Building Initiative", title_style))

    # Subtitle
    subtitle_style = ParagraphStyle(
        'CustomSubtitle', parent=styles['Heading2'],
        fontSize=14, spaceAfter=20, alignment=0,
        textColor=colors.HexColor('#666666'),
    )
    elements.append(Paragraph(subtitle_text, subtitle_style))

    # --- Personalized thank-you (member exports only) ---
    if member_obj:
        member_total = contributions.aggregate(total=Sum('amount'))['total'] or 0
        member_count = contributions.count()

        thankyou_style = ParagraphStyle(
            'ThankYou',
            parent=styles['Normal'],
            fontSize=11,
            leading=16,
            textColor=colors.HexColor('#1a1a1a'),
            alignment=0,
        )

        if member_count == 0:
            message_html = (
                f"Dear <b>{member_obj.full_name}</b>,<br/><br/>"
                f"Thank you for being a valued member of <b>LifeCM Kin</b>. "
                f"We appreciate your involvement and look forward to your continued support."
                f"<br/><br/>"
                f"With heartfelt appreciation,<br/>"
                f"<b>The LifeCM Building Committee</b>"
            )
        elif event:
            message_html = (
                f"Dear <b>{member_obj.full_name}</b>,<br/><br/>"
                f"Thank you for your generous contributions toward "
                f"<b>{event.name}</b>, totaling "
                f"<b>Ksh {float(member_total):,.2f}</b> across "
                f"<b>{member_count}</b> contribution{'s' if member_count != 1 else ''}. "
                f"Your generous contribution has made us make great strides, and we are "
                f"deeply grateful for your commitment."
                f"<br/><br/>"
                f"With heartfelt appreciation,<br/>"
                f"<b>The LifeCM Development Committee</b>"
            )
        else:
            message_html = (
                f"Dear <b>{member_obj.full_name}</b>,<br/><br/>"
                f"Thank you for your generous contributions to "
                f"<b>Building Initiative</b>, totaling "
                f"<b>Ksh {float(member_total):,.2f}</b> across "
                f"<b>{member_count}</b> contribution{'s' if member_count != 1 else ''}. "
                f"Your ongoing support has been invaluable to the church, and we "
                f"are deeply grateful for your commitment."
                f"<br/><br/>"
                f"With heartfelt appreciation,<br/>"
                f"<b>LifeCM Development Committee</b>"
            )

        thankyou_box = Table(
            [[Paragraph(message_html, thankyou_style)]],
            colWidths=[7.0 * inch],
        )
        thankyou_box.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#faf7ee')),
            ('BOX', (0, 0), (-1, -1), 1.5, colors.HexColor('#d4af37')),
            ('LEFTPADDING', (0, 0), (-1, -1), 18),
            ('RIGHTPADDING', (0, 0), (-1, -1), 18),
            ('TOPPADDING', (0, 0), (-1, -1), 18),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 18),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ]))
        elements.append(thankyou_box)
        elements.append(Spacer(1, 20))

    # Date line
    date_style = ParagraphStyle(
        'DateStyle', parent=styles['Normal'],
        fontSize=9, alignment=0,
        textColor=colors.HexColor('#666666'),
    )
    elements.append(Paragraph(
        f"Generated on: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M')}",
        date_style,
    ))
    elements.append(Spacer(1, 30))

    # Summary table (width aligned with details table: 7.2 in total)
    summary_data = [['Event', 'Date', 'Contributions', 'Total Amount (Ksh)']]
    for ev in events_qs:
        summary_data.append([
            ev.name,
            ev.date.strftime('%Y-%m-%d') if ev.date else 'N/A',
            str(ev.contribution_count),
            '{:,.2f}'.format(float(ev.total_amount or 0)),
        ])

    overall_total = contributions.aggregate(total=Sum('amount'))['total'] or 0
    summary_data.append([
        'GRAND TOTAL', '',
        str(contributions.count()),
        '{:,.2f}'.format(float(overall_total)),
    ])

    summary_table = Table(summary_data, colWidths=[2.8 * inch, 1.2 * inch, 1.2 * inch, 2 * inch])
    summary_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1a472a')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 11),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 10),
        ('TOPPADDING', (0, 0), (-1, 0), 10),
        ('BACKGROUND', (0, -1), (-1, -1), colors.HexColor('#d4af37')),
        ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, -1), (-1, -1), 11),
        ('ALIGN', (0, -1), (-1, -1), 'CENTER'),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.black),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('ALIGN', (3, 1), (3, -2), 'RIGHT'),
        ('ALIGN', (2, 1), (2, -2), 'CENTER'),
        ('ALIGN', (1, 1), (1, -2), 'CENTER'),
        ('ALIGN', (0, 1), (0, -2), 'LEFT'),
        ('LEFTPADDING', (0, 0), (-1, -1), 6),
        ('RIGHTPADDING', (0, 0), (-1, -1), 6),
        ('TOPPADDING', (0, 1), (-1, -2), 6),
        ('BOTTOMPADDING', (0, 1), (-1, -2), 6),
    ]))
    elements.append(summary_table)
    elements.append(Spacer(1, 20))

    # Details table — omitted for member exports (summary only)
    if not member_obj:
        details_title_style = ParagraphStyle(
            'DetailsTitle', parent=styles['Heading2'],
            fontSize=14, spaceAfter=10,
            textColor=colors.HexColor('#1a472a'),
            leftIndent=0, alignment=0,
        )
        elements.append(Paragraph("Detailed Contributions", details_title_style))
        elements.append(Spacer(1, 10))

        details_data = [['Member', 'Event', 'Amount (Ksh)', 'Notes', 'Date']]
        for c in contributions:
            notes = c.notes or ''
            if len(notes) > 40:
                notes = notes[:37] + '...'
            details_data.append([
                c.member.full_name,
                c.event.name,
                '{:,.2f}'.format(float(c.amount)),
                notes,
                c.created_at.strftime('%Y-%m-%d'),
            ])

        details_table = Table(details_data, colWidths=[1.5 * inch, 1.5 * inch, 1.2 * inch, 2 * inch, 1 * inch])
        details_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1a472a')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
            ('TOPPADDING', (0, 0), (-1, 0), 8),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#cccccc')),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('ALIGN', (0, 1), (1, -1), 'LEFT'),
            ('ALIGN', (2, 1), (2, -1), 'RIGHT'),
            ('ALIGN', (3, 1), (3, -1), 'LEFT'),
            ('ALIGN', (4, 1), (4, -1), 'CENTER'),
            ('LEFTPADDING', (0, 0), (-1, -1), 5),
            ('RIGHTPADDING', (0, 0), (-1, -1), 5),
            ('TOPPADDING', (0, 1), (-1, -1), 5),
            ('BOTTOMPADDING', (0, 1), (-1, -1), 5),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f5f5f5')]),
            ('FONTSIZE', (0, 1), (-1, -1), 9),
            ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
        ]))
        elements.append(details_table)
        elements.append(Spacer(1, 20))

    doc.build(elements)
    return response

@login_required
def add_contribution_for_member(request, pk):
    member = get_object_or_404(Member, pk=pk)
    
    if request.method == 'POST':
        form = ContributionForm(request.POST, member=member)
        if form.is_valid():
            contribution = form.save(commit=False)
            contribution.member = member
            contribution.save()
            messages.success(request, f'Contribution of Ksh {contribution.amount} added for {member.full_name}!')
            return redirect('contributions:member-list')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        # Pass member to the form to filter events
        form = ContributionForm(member=member, initial={'member': member.id})
    
    return render(request, 'contributions/contribution_for_member.html', {
        'form': form,
        'selected_member': member
    })