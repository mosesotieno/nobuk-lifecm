from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.core.exceptions import PermissionDenied
from .models import Contribution

class LeaderRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    def test_func(self):
        return self.request.user.is_authenticated and (
            self.request.user.is_staff or 
            hasattr(self.request.user, 'userprofile') and 
            self.request.user.userprofile.is_leader
        )
    
    def handle_no_permission(self):
        if self.request.user.is_authenticated:
            raise PermissionDenied("You don't have permission to perform this action.")
        return super().handle_no_permission()

class MemberRequiredMixin(LoginRequiredMixin):
    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        return super().dispatch(request, *args, **kwargs)

class OwnContributionsOnlyMixin(LoginRequiredMixin):
    def get_queryset(self):
        if hasattr(self.request.user, 'userprofile') and self.request.user.userprofile.is_leader:
            return Contribution.objects.select_related('member', 'event')
        elif hasattr(self.request.user, 'member_profile'):
            return Contribution.objects.filter(member=self.request.user.member_profile).select_related('member', 'event')
        else:
            return Contribution.objects.none()