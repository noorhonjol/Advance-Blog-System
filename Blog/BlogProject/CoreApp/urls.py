from django.urls import path, include
from BlogApp.views import Register

urlpatterns = [
    path('blog/', include('BlogApp.urls')),
    path('registration/', Register.as_view(), name='register'),
    path('', include('django.contrib.auth.urls')),
    path('api/v1/', include('BlogApi.urls')),

]
