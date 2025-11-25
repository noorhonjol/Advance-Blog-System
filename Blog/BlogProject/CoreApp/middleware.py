from django.utils import timezone

from CoreApp.models import UserProfile


class UpdateUserActivityMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        if request.user.is_authenticated:
            self.update_user_streak(request.user)
        return response

    @staticmethod
    def update_user_streak(user):

        today = timezone.now().date()
        profile = UserProfile.objects.get(user=user)

        if profile.last_active:
            last_active = profile.last_active.date()

            if last_active == today - timezone.timedelta(days=1):
                profile.current_streak += 1
            elif last_active < today - timezone.timedelta(days=1):
                profile.current_streak = 1

            profile.last_active = today
            profile.longest_streak = max(profile.longest_streak, profile.current_streak)
            profile.save()
