# member/signals.py
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth.models import User
from .models import UserProfile, Member


@receiver(post_save, sender=User)
def create_user_profile_and_member(sender, instance, created, **kwargs):
    if created:
        profile = UserProfile.objects.create(user=instance)
        Member.objects.create(
            profile=profile,
            full_name=f"{instance.first_name} {instance.last_name}".strip() or instance.username,
            email=instance.email
        )
