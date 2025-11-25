from django.shortcuts import redirect


class RedirectAuthenticatedMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        auth_paths = ['/login/', '/register/', '/password_reset/']
        if request.user.is_authenticated and request.path in auth_paths:
            return redirect('BlogApp:index')

        response = self.get_response(request)

        return response
