
from django.contrib import admin
from .models import UserProfile, Contribution

@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "is_leader", "phone_number")
    list_filter = ("is_leader",)

@admin.register(Contribution)
class ContributionAdmin(admin.ModelAdmin):
    list_display = ("member", "event", "amount", "created_at")
    list_filter = ("event", "created_at")