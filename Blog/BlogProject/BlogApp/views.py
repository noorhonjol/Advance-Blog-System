from enum import Enum
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib.auth.models import User
from django.shortcuts import render, redirect
from django.urls import reverse, reverse_lazy
from django.views.decorators.http import require_http_methods
from django.views.generic import ListView, UpdateView, CreateView
from CoreApp.Services.post_service import PostService
from CoreApp.Services.text_processing_service import CommandToModel, TextProcessingService
from CoreApp.Services.users_service import UserService
from .forms import CommentForm, UserRegisterForm, PostForm
from CoreApp.models import Post, UserFollow, LeaderBoard
from django_ratelimit.decorators import ratelimit


class PostAction(Enum):
    PUBLISH = 'publish'
    SAVE_DRAFT = 'save-draft'


@require_http_methods(["GET", "POST"])
def index(request):
    if request.method == 'GET':
        return handle_get_request(request)
    elif request.method == 'POST':
        return handle_post_request(request)


def handle_get_request(request):
    DEFAULT_POSTS_PAGE = 1
    metric_type = LeaderBoard.MetricsType
    users_most_likes = UserService.get_top_users_by_metric(metric_type.LikeReceived,5)
    users_most_comments = UserService.get_top_users_by_metric(metric_type.Comment,5)
    users_most_post = UserService.get_top_users_by_metric(metric_type.PublishedPost,5)
    page = request.GET.get('page', DEFAULT_POSTS_PAGE)
    page_posts = PostService.get_posts_from_page(page)

    if not page_posts.success:
        messages.error(request, 'something went wrong try again')
        return redirect(reverse('index'))

    context = {
        'posts': page_posts.data,
        'form': PostForm(),
        'users_most_likes': users_most_likes.data,
        'users_most_comments': users_most_comments.data,
        'users_most_post': users_most_post.data,
    }
    return render(request, 'BlogApp/posts.html', context)


def handle_post_request(request):
    action = request.POST['action']

    if action in PostAction:
        form = PostForm(request.POST)
        return handle_post_creation(request, form, action)
    elif action in CommandToModel:
        return handle_post_actions(request, action)


def handle_post_actions(request, action):
    form = PostForm()
    processing_service = TextProcessingService()
    title = request.POST['title']
    if action == CommandToModel.GENERATE.value:
        if not title:
            messages.error(request, 'Title is required.')
            return redirect('BlogApp:index')
        content = processing_service.process_post_content(action=action, post_content=title)

    else:
        post_content = request.POST['content']
        if not post_content:
            messages.error(request, 'Body is required.')
            return redirect('BlogApp:index')
        content = processing_service.process_post_content(action=action, post_content=post_content)

    form.initial['title'] = title
    form.initial['content'] = content.data

    return render(request, 'BlogApp/posts.html', {'form': form})


def handle_post_creation(request, form, action):
    if form.is_valid():
        user = request.user
        post_status = Post.Status.PUBLISHED if action == PostAction.PUBLISH.value else Post.Status.DRAFT
        service_response = PostService.add_new_post(author_id=user.id, status=post_status, post_data=form.cleaned_data)
        if not service_response.success:
            messages.warning(request, service_response.message.value)
    else:
        messages.error(request, form.errors)

    return redirect('BlogApp:index')


@require_http_methods(["GET", "POST"])
@login_required()
@ratelimit(key='post:user_email', rate='1/30s', method='POST')
def post_detail(request, slug):
    user = request.user
    comment_form = CommentForm()
    post = PostService.get_post_detail(user_id=user.id, slug=slug)

    if not post.success:
        messages.warning(request, post.message.value)
        return redirect('BlogApp:index')
    post = post.data

    if request.method == 'POST':

        comment_form = CommentForm(request.POST)

        if comment_form.is_valid():
            comment_cleaned_data = comment_form.cleaned_data
            comment = PostService.comment_on_post(user_id=user.id, post_id=post.id, comment_data=comment_cleaned_data)

            if not comment.success:
                messages.warning(request, comment.message.value)

        return redirect('BlogApp:post_detail', slug=slug)
    else:
        is_following = user.following.filter(followee=post.author).exists()
        post_like_dislike_activity = PostService.get_like_dislike_activities(post)

        context_data = {
            'post': post,
            'comment_form': comment_form,
            'is_following': is_following,
            'post_activity': post_like_dislike_activity.data
        }

        return render(request, 'BlogApp/post_detail.html', context_data)


class Register(CreateView):
    model = User
    form_class = UserRegisterForm
    success_url = reverse_lazy('login')


class UserProfilePostsView(LoginRequiredMixin, ListView):
    model = Post
    template_name = 'BlogApp/posts.html'
    context_object_name = 'posts'

    def get_queryset(self):
        return self.request.user.posts.all()


class EditPostView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    template_name = 'BlogApp/edit_post.html'
    model = Post
    form_class = PostForm
    success_url = reverse_lazy('BlogApp:index')

    # override the test_func in UserPassesTestMixin to ensure if user is authorized to edit post
    def test_func(self):
        post = self.get_object()
        user = self.request.user
        return post.author == user and not user.profile.is_blocked()


@require_http_methods(["POST"])
@login_required()
def follow_view(request):
    if request.method == 'POST':

        followee = request.POST['followee']
        action = request.POST['action']
        if action == 'follow':
            UserFollow(followee_id=followee, follower=request.user).save()
        else:
            UserFollow.objects.get(followee_id=followee, follower=request.user).delete()

        return redirect(reverse('BlogApp:index'))


@require_http_methods(["POST"])
@login_required()
def interaction_post_view(request, slug):
    if request.method == 'POST':

        user = request.user
        action = request.POST.get('action')
        post_interaction = PostService.post_interaction(action, user, slug)

        if post_interaction.success:
            messages.success(request, post_interaction.message.value)
            return redirect(reverse('BlogApp:post_detail', args=[slug]))

        messages.warning(request, post_interaction.message.value)
        return redirect(reverse('BlogApp:post_detail', args=[slug]))
