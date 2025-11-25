from rest_framework.throttling import UserRateThrottle


class CommentThrottle(UserRateThrottle):

    def parse_rate(self, rate):
        return (1, 30)
