from celery import shared_task
from celery.utils.log import get_task_logger
from django.contrib.auth.models import User
from django.core.cache import cache
from django.db.models import Count
from django.urls import reverse
import httpx
from BlogProject.celery import app
from CoreApp.Services.post_service import PostService
from CoreApp.models import Post, UserNotification, UserMapping, UserProfile, Comment, LeaderBoard

logger = get_task_logger(__name__)


@shared_task()
def get_leader_board():

    post_counts = UserProfile.objects.values('user_id', 'posts_count').order_by('-posts_count')[:5]
    likes_received_counts = UserProfile.objects.values('user_id', 'like_earns').order_by('-like_earns')[:5]
    comment_counts = Comment.objects.values('author').annotate(metrics_value=Count('id')).order_by('-metrics_value')[:5]

    metric_type = LeaderBoard.MetricsType
    metrics = {
        metric_type.PublishedPost: post_counts,
        metric_type.LikeReceived: likes_received_counts,
        metric_type.Comment: comment_counts
    }

    leaderboard_entries = []

    for metric_name, metric_data in metrics.items():
        for data in metric_data:
            user_id = data['user_id'] if 'user_id' in data else data['author']
            metrics_value = data.get('posts_count', data.get('like_earns', data.get('metrics_value')))
            leaderboard_entries.append(
                LeaderBoard(user_id=user_id, metrics=metric_name, metrics_value=metrics_value)
            )

    LeaderBoard.objects.bulk_create(
        leaderboard_entries,
        update_conflicts=True,
        unique_fields=['user', 'metrics'],
        update_fields=['metrics_value']
    )


@shared_task()
def send_notifications_for_users(post_id):
    post = Post.objects.get(pk=post_id)
    post_author = post.author
    author_followers = post.author.followers.all()
    notifications = []

    for follower in author_followers:
        message_to_notify = f'{post_author.username} is post new post {reverse('BlogApp:post_detail', kwargs={'slug': post.slug})}'
        notifications.append(UserNotification(user=follower.follower, message=message_to_notify))

    UserNotification.objects.bulk_create(notifications)


@shared_task()
def add_post_task(post_data, user_id, status, headers):
    post_data = {
        'ID': post_data['ID'],
        'content': post_data['body'],
        'slug': post_data['slug'],
        'title': post_data['title'],
    }
    post_status = Post.Status.PUBLISHED if status == 'Published' else Post.Status.DRAFT
    try:
        user_mapping = UserMapping.objects.get(external_user=user_id)

    except UserMapping.DoesNotExist:
        user_from_api = httpx.get(f'https://gohper-blog-api.onrender.com/api/blog/authors/{user_id}',
                                  headers=headers)
        user_from_json = user_from_api.json()

        user_data = user_from_json['Author']

        new_user = User.objects.create_user(
            username=user_data['username'],
            password=user_data['password'],
            email=user_data['email'],
        )
        user_mapping = UserMapping.objects.create(external_user=user_data['ID'], internal_user=new_user)

    user_id_map = user_mapping.internal_user.id
    new_post = PostService.add_new_post(user_id_map, post_status, post_data)
    new_post_data = new_post.data

    add_comments_on_post_task.delay(new_post_data.id, post_data['ID'], user_id_map, headers)


@shared_task()
def add_comments_on_post_task(new_post_id, old_post_id, user_id, headers):
    comments_response = httpx.get(
        f'https://gohper-blog-api.onrender.com/api/blog/comments/post/{old_post_id}',
        headers=headers
    )
    comments_json = comments_response.json()
    comments_data = comments_json['Comments']

    for comment in comments_data:
        comment_service_data = {
            'content': comment['body'],
        }
        PostService.comment_on_post(
            user_id=user_id,
            post_id=new_post_id,
            comment_data=comment_service_data,
        )


@app.task(name='fetch_posts')
def get_posts_from_api(end_point):
    login_response = httpx.post("https://gohper-blog-api.onrender.com/api/login", json={
        'username': 'noor',
        'password': '12345'
    })
    json_response = login_response.json()
    token = json_response['token']
    headers = {'Authorization': f'Token {token}'}
    last_page_fetched = cache.get(f"{end_point}_last_page") or 0
    last_page_fetched = int(last_page_fetched)
    fetch_page.delay(end_point, int(last_page_fetched) + 1, headers)

    return "Completed fetching all pages"


@shared_task()
def fetch_page(end_point, page, headers):
    response = httpx.get(f"https://gohper-blog-api.onrender.com/api/blog/{end_point}?limit=200&page={page}",
                         headers=headers)
    data = response.json()
    posts = data.get('Posts')

    if posts:
        for post in posts:
            add_post_task.delay(post, post['author_id'], post['status'], headers)

        cache.set(f"{end_point}_last_page", page + 1, timeout=None)
        fetch_page.delay(end_point, page + 1, headers)
