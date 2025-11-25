from django.core.cache import cache
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.text import slugify
from .services_utility import ServiceResponse, ResponseMessage, handle_service_errors, get_or_set_cache
from CoreApp.models import Post, UserPostsActivity, Comment, UserProfile
from CoreApp.utils import sanitize_text


class PostService:
    MAX_NUMBER_OF_ALLOWED_POSTS_PER_DAY = 100
    MAX_NUMBER_OF_ALLOWED_POSTS_TO_SEEN = 100
    MAX_BAD_WORDS_ALLOWED = 3
    MAX_POSTS_IN_PAGE = 3
    # 60 sec * 5 min
    POSTS_CACHE_TTL = 60 * 5

    @classmethod
    @handle_service_errors
    def user_reach_max_posts(cls, user):
        count_recent_user_post = Post.recent_published_posts.filter(author=user, status=Post.Status.PUBLISHED).count()
        return count_recent_user_post == cls.MAX_NUMBER_OF_ALLOWED_POSTS_PER_DAY

    @classmethod
    @handle_service_errors
    def user_reach_max_posts_to_view(cls, user):

        view_activity_type = UserPostsActivity.ActivityType.View
        user_view_count = UserPostsActivity.recently_viewed.filter(user=user, activity_type=view_activity_type).count()
        return user_view_count == cls.MAX_NUMBER_OF_ALLOWED_POSTS_TO_SEEN

    @staticmethod
    def get_ordered_published_posts():

        published_posts = Post.published_posts.order_by('-publish_date')

        return ServiceResponse(True, ResponseMessage.GetSuccessfully, published_posts)

    @classmethod
    def get_post_detail(cls, slug, user_id):

        user_view_count = UserPostsActivity.recently_viewed.filter(user_id=user_id).count()
        if user_view_count >= cls.MAX_NUMBER_OF_ALLOWED_POSTS_TO_SEEN:
            return ServiceResponse(False, ResponseMessage.ReachPostViewLimit.value)

        details_cache_key = f'post_detail_{slug}'

        def fetch_post_detail():
            return get_object_or_404(Post, slug=slug)

        post = get_or_set_cache(details_cache_key, fetch_post_detail, 200)

        if post.author.id != user_id:
            UserPostsActivity(user_id=user_id, post=post, activity_type=UserPostsActivity.ActivityType.View).save()

        return ServiceResponse(success=True, message=ResponseMessage.GetSuccessfully, data=post)

    @classmethod
    @handle_service_errors
    def add_new_post(cls, author_id, status, post_data):

        profile = UserProfile.objects.get(user_id=author_id)

        if profile.is_blocked():
            return ServiceResponse(success=False, message=ResponseMessage.BlockedUser)

        if cls.user_reach_max_posts(user=author_id):
            return ServiceResponse(success=False, message=ResponseMessage.ReachPostLimit)

        sanitized_post, bad_words_count = sanitize_text(post_data['content'])

        if bad_words_count >= cls.MAX_BAD_WORDS_ALLOWED:
            profile.add_warning_count()

        new_post = (Post(author_id=author_id, title=post_data['title'],
                         body=sanitized_post, status=status,
                         slug=slugify(f"{post_data['title']}-{author_id}")))

        if status == Post.Status.PUBLISHED:
            new_post.publish_date = timezone.now()

        new_post.save()

        # increase the count of posts that user posts
        profile.add_posts_count()

        return ServiceResponse(success=True, data=new_post, message=ResponseMessage.CreatedSuccessfully)

    @classmethod
    @handle_service_errors
    def comment_on_post(cls, user_id, post_id, comment_data):

        profile = UserProfile.objects.get(user_id=user_id)

        if profile.is_blocked():
            return ServiceResponse(success=False, message=ResponseMessage.BlockedUser)

        comment_content = comment_data['content']

        sanitized_comment, bad_words_count = sanitize_text(comment_content)

        if bad_words_count >= cls.MAX_BAD_WORDS_ALLOWED:
            UserProfile.objects.get(user_id=user_id).add_warning_count()

        sanitized_comment, bad_words_count = sanitize_text(comment_content)
        new_comment = Comment.objects.create(content=sanitized_comment, author_id=user_id, post_id=post_id)

        return ServiceResponse(success=True, data=new_comment, message=ResponseMessage.CreatedSuccessfully)

    @classmethod
    @handle_service_errors
    def post_interaction(cls, action, user, post_slug):
        valid_actions = {'like', 'dislike', 'unlike', 'undislike'}

        if action not in valid_actions:
            return ServiceResponse(success=False, message=ResponseMessage.BadRequest)

        activity_mapping = {
            'like': UserPostsActivity.ActivityType.Like,
            'dislike': UserPostsActivity.ActivityType.Dislike,
            'unlike': UserPostsActivity.ActivityType.Like,
            'undislike': UserPostsActivity.ActivityType.Dislike
        }

        post = get_object_or_404(Post.published_posts, slug=post_slug)

        post_activity = user.user_activity.filter(post=post).exclude(activity_type=UserPostsActivity.ActivityType.View)

        activity_mapped = activity_mapping.get(action, None)

        if not post_activity.exists():
            new_post_activity = cls.handle_activity_creation(activity_mapped, user, post.author, post)
            return ServiceResponse(success=True, data=new_post_activity, message=ResponseMessage.CreatedSuccessfully)

        post_activity = post_activity.first()

        cls.handle_activity_delete(post_activity, user, post.author)

        if post_activity.activity_type != activity_mapped:
            cls.handle_activity_creation(activity_mapped, user, post.author, post)

        return ServiceResponse(success=True, message=ResponseMessage.Successful)

    @staticmethod
    def handle_activity_creation(action, user, author, post):
        if action == UserPostsActivity.ActivityType.Like:
            user.profile.add_new_like_for_likes_puts()
            author.profile.add_new_like_for_likes_earn()
        new_post_activity = UserPostsActivity.objects.create(user=user, post=post, activity_type=action)

        return new_post_activity

    @staticmethod
    def handle_activity_delete(activity, user, author):
        activity.delete()
        if activity.activity_type == UserPostsActivity.ActivityType.Like:
            user.profile.decrease_like_puts()
            author.profile.decrease_like_earns()

    @staticmethod
    def get_like_dislike_activities(post):
        like_activity = UserPostsActivity.ActivityType.Like
        dislike_activity = UserPostsActivity.ActivityType.Dislike
        post_like_dislike_activity = post.post_activity.filter(activity_type__in=[like_activity, dislike_activity])
        first_post_like_dislike = post_like_dislike_activity.first()
        return ServiceResponse(success=True, data=first_post_like_dislike, message=ResponseMessage.Successful)

    @classmethod
    @handle_service_errors
    def get_posts_from_page(cls, page):
        def fetch_posts():
            posts = Post.published_posts.all()
            paginator = Paginator(posts, cls.MAX_POSTS_IN_PAGE)
            return paginator.get_page(page)

        cache_key = f'posts_{page}'
        page_posts = get_or_set_cache(cache_key, fetch_posts, cls.POSTS_CACHE_TTL)
        return ServiceResponse(success=True, data=page_posts, message=ResponseMessage.Successful)
