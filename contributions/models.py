from django.db import models
from django.core.validators import MinValueValidator
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver


class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="userprofile")
    is_leader = models.BooleanField(default=False)
    phone_number = models.CharField(max_length=15, blank=True)

    def __str__(self):
        return f"{self.user.username} - {'Leader' if self.is_leader else 'Member'}"


class Member(models.Model):
    #profile = models.OneToOneField(UserProfile, on_delete=models.CASCADE, related_name="member")
    #user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="member_profile")

    full_name = models.CharField(max_length=100)
    contact = models.CharField(max_length=20, blank=True, null=True)
    email = models.EmailField(blank=True, null=True)
    #amount = models.DecimalField(max_digits=10, decimal_places=2, default=0, validators=[MinValueValidator(0)])

    class Meta:
        verbose_name_plural = "members"

    def __str__(self):
        return self.full_name


class Event(models.Model):
    name = models.CharField(max_length=100)
    date = models.DateField(blank=True, null=True)


    def __str__(self):
        return self.name


class Contribution(models.Model):
    member = models.ForeignKey(Member, on_delete=models.CASCADE, related_name="contributions")
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name="contributions")
    amount = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    group = models.CharField(max_length=200, blank=True)
    datetime_collected = models.DateTimeField(blank=True, null=True)
    date_collected = models.DateField(blank=True, null=True)
    payment_code = models.CharField(max_length=100, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    notes = models.TextField(blank=True)

    class Meta:
        unique_together = ["member", "payment_code"]

    def __str__(self):
        return f"{self.member} - {self.event}: Ksh {self.amount}"
