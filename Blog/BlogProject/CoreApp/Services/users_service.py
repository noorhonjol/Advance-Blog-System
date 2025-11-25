from CoreApp.Services.services_utility import ServiceResponse, ResponseMessage, handle_service_errors, get_or_set_cache
from CoreApp.models import UserProfile, LeaderBoard
from django.core.cache import cache


class UserService:
    @staticmethod
    @handle_service_errors
    def get_top_users_by_metric(metric, top_n):
        def fetch_leaderboard():
            return LeaderBoard.objects.filter(metrics=metric).order_by('metrics_value')[:top_n]

        day_in_seconds = 60 * 60 * 24
        users = get_or_set_cache(metric, fetch_leaderboard, day_in_seconds)
        return ServiceResponse(success=True, data=users, message=ResponseMessage.Successful)