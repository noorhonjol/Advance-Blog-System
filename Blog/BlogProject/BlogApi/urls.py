from django.urls import path
from rest_framework.authtoken.views import obtain_auth_token
from BlogApi.views import PostViewSet, CommentViewSet, UserPostsView, UserViewSet

urlpatterns = [
    path('login', obtain_auth_token),
    path('posts', PostViewSet.as_view({'get': 'list', 'post': 'create'})),
    path('posts/<int:pk>', PostViewSet.as_view({'get': 'retrieve', 'put': 'update'})),
    path('posts/<int:post_id>/comments', CommentViewSet.as_view({'get': 'list', 'post': 'create'})),
    path('posts/<int:post_id>/comments/<int:pk>', CommentViewSet.as_view({'get': 'retrieve', 'put': 'update'})),
    path('profile/posts', UserPostsView.as_view()),
    path('register', UserViewSet.as_view({'post': 'create'})),
    path('users', UserViewSet.as_view({'get': 'list'})),
    path('users/<int:pk>', UserViewSet.as_view({'get': 'retrieve'})),

]
