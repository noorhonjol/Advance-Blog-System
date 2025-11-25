from django.core.cache import cache
from django.http import HttpResponse
from django.urls import path, include
from BlogApp import views
from BlogApp.views import UserProfilePostsView, EditPostView, follow_view, interaction_post_view


def test(req):
    pp = cache.get('last_page', version=1)
    return HttpResponse(pp)


app_name = 'BlogApp'
urlpatterns = [
    path('', views.index, name='index'),
    path('profile/posts', UserProfilePostsView.as_view(), name='profile-posts'),
    path('posts/<slug:slug>', views.post_detail, name='post_detail'),
    path('posts/<slug:slug>/edit', EditPostView.as_view(), name='edit_post'),
    path('follow', follow_view, name='follow_user'),
    path('posts/<slug:slug>/interact', interaction_post_view, name='interact_post'),
    path('test', test)

]
