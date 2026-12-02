from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm
from .models import UserProfile, Member, Event, Contribution
from django.contrib.auth.models import User
from .models import UserProfile, Member

class CustomUserCreationForm(UserCreationForm):
    email = forms.EmailField(required=True)
    
    class Meta:
        model = User
        fields = ['username', 'email', 'password1', 'password2']

# class UserProfileForm(forms.ModelForm):
#     class Meta:
#         model = UserProfile
#         fields = ['phone_number']
#         widgets = {
#             'phone_number': forms.TextInput(attrs={'class': 'form-control'}),
#         }

class MemberForm(forms.ModelForm):
    # username = forms.CharField(max_length=150, required=True, widget=forms.TextInput(attrs={'class': 'form-control'}))
    # password = forms.CharField(widget=forms.PasswordInput(attrs={'class': 'form-control'}), required=True)
    #phone_number = forms.CharField(max_length=15, required=False, widget=forms.TextInput(attrs={'class': 'form-control'}))
    is_leader = forms.BooleanField(required=False)

    class Meta:
        model = Member
        fields = ['full_name', 'is_leader']
        widgets = {
            'full_name': forms.TextInput(attrs={'class': 'form-control'}),
            #'contact': forms.TextInput(attrs={'class': 'form-control'}),
            #'email': forms.EmailInput(attrs={'class': 'form-control'}),
        }

    def save(self, commit=True):
        # username = self.cleaned_data['username']
        # password = self.cleaned_data['password']
        email = self.cleaned_data['email']

        # Step 1: Create User
        #user = User.objects.create_user(username=username, password=password, email=email)

        # Step 2: Create UserProfile
        # UserProfile.objects.create(
        #     user=user,
        #     phone_number=self.cleaned_data.get('phone_number', ''),
        #     is_leader=self.cleaned_data.get('is_leader', False)
        # )

        # Step 3: Create Member
        member = super().save(commit=False)
        #member.user = user
        if commit:
            member.save()

        return member
    
    
class EventForm(forms.ModelForm):
    class Meta:
        model = Event
        fields = ['name', 'date']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
        }

class ContributionForm(forms.ModelForm):
    class Meta:
        model = Contribution
        fields = ['member', 'event', 'amount', 'group', 'date_collected']
        widgets = {
            'member': forms.Select(attrs={'class': 'form-control'}),
            'event': forms.Select(attrs={'class': 'form-control'}),
            'amount': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0'}),
            'group': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'date_collected': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
        }
    
    def __init__(self, *args, **kwargs):
        # Get the member instance if passed
        member = kwargs.pop('member', None)
        super().__init__(*args, **kwargs)
        
        # If member is provided, filter events they haven't contributed to
        if member:
            # Get IDs of events this member has already contributed to
            contributed_event_ids = Contribution.objects.filter(
                member=member
            ).values_list('event_id', flat=True)
            
            # Filter to only show events not yet contributed to
            self.fields['event'].queryset = Event.objects.exclude(
                id__in=contributed_event_ids
            )
            
            # Add a help text
            self.fields['event'].help_text = "Showing only events not yet contributed to"
            
            # If no events available, show message
            if self.fields['event'].queryset.count() == 0:
                self.fields['event'].empty_label = "No available events - Alumni has contributed to all events"
                self.fields['event'].widget.attrs['disabled'] = True
                
class UserForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email']
        widgets = {
            'first_name': forms.TextInput(attrs={'class': 'form-control'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
        }

class UserProfileForm(forms.ModelForm):
    class Meta:
        model = UserProfile
        fields = ['phone_number']
        widgets = {
            'phone_number': forms.TextInput(attrs={'class': 'form-control'}),
        }

class MemberUpdateForm(forms.ModelForm):
    class Meta:
        model = Member
        fields = ['full_name']
        widgets = {
            'full_name': forms.TextInput(attrs={'class': 'form-control'}),
            
        }