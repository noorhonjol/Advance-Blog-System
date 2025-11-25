from django.contrib.auth.models import User
from django.core.cache import cache
from django.dispatch import receiver
from django.db.models.signals import post_save
from django.utils import timezone
from CoreApp.tasks import send_notifications_for_users
from CoreApp.models import Post, UserProfile


@receiver(post_save, sender=Post)
def notify_followers(sender, instance, **kwargs):
    send_notifications_for_users.delay(instance.id)


@receiver(post_save, sender=Post)
def invalidate_cache(sender, instance, **kwargs):
    cache.clear()


@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    if created:
        UserProfile.objects.create(user=instance)
