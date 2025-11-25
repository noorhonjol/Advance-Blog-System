import datetime
import math
from django.db.models import F
from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from django.utils.text import slugify


class PublishedPostManager(models.Manager):
    def get_queryset(self):
        return super().get_queryset().filter(status=Post.Status.PUBLISHED)


class RecentlyPublishedPostManager(models.Manager):
    def get_queryset(self):
        return super().get_queryset().filter(
            status=Post.Status.PUBLISHED,
            publish_date__lte=timezone.now(),
            publish_date__gte=timezone.now().date()
        )


class Post(models.Model):

    def save(self, *args, **kwargs):
        self.slug = slugify(self.title)
        super(Post, self).save(*args, **kwargs)

    class Status(models.TextChoices):
        PUBLISHED = 'P', 'Published'
        DRAFT = 'D', 'Draft'

    title = models.CharField(max_length=251)
    slug = models.SlugField(max_length=255, default="", null=False, unique=True)
    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name='posts')
    body = models.TextField()
    status = models.CharField(max_length=1, choices=Status.choices, default=Status.DRAFT)
    created_date = models.DateTimeField(auto_now_add=True)
    publish_date = models.DateTimeField(null=True, blank=True)
    updated_date = models.DateTimeField(auto_now=True, null=True, blank=True)

    published_posts = PublishedPostManager()
    recent_published_posts = RecentlyPublishedPostManager()
    objects = models.Manager()


class Comment(models.Model):
    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name='comments')
    content = models.TextField()
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name='comments')
    created_date = models.DateTimeField(auto_now_add=True)
    updated_date = models.DateTimeField(null=True, blank=True)


class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    warning_count = models.IntegerField(default=0)
    block_until = models.DateTimeField(null=True, blank=True)

    like_earns = models.IntegerField(default=0)
    like_puts = models.IntegerField(default=0)
    posts_count = models.IntegerField(default=0)
    last_active = models.DateTimeField(null=True, blank=True)
    current_streak = models.IntegerField(default=0)
    longest_streak = models.IntegerField(default=0)

    def is_blocked(self):
        """ Check if the user is currently blocked. """
        if self.block_until and self.block_until > timezone.now():
            return True
        return False

    def add_warning_count(self):
        UserProfile.objects.filter(id=self.id).update(warning_count=F('warning_count') + 1)
        self.refresh_from_db()

        if self.warning_count == 3:
            self.warning_count = 0
            self.block_until = timezone.now() + datetime.timedelta(days=3)
            self.save()

    def add_new_like_for_likes_earn(self):
        UserProfile.objects.filter(id=self.id).update(like_earns=F('like_earns') + 1)
        self.refresh_from_db()

        is_power_of_10 = math.log10(self.like_earns).is_integer()
        if self.like_earns > 1 and is_power_of_10:
            like_puts_type = ProfileBadge.BadgeType.LikesGivenBadge
            ProfileBadge.objects.create(profile_id=self.id, badge_value=self.like_puts, Badge_type=like_puts_type)

    def add_new_like_for_likes_puts(self):
        UserProfile.objects.filter(id=self.id).update(like_puts=F('like_puts') + 1)
        self.refresh_from_db()

        if self.like_puts % 500 == 0:
            like_puts_type = ProfileBadge.BadgeType.LikesGivenBadge
            ProfileBadge.objects.create(profile_id=self.id, badge_value=self.like_puts, Badge_type=like_puts_type)

    def add_posts_count(self):
        UserProfile.objects.filter(id=self.id).update(posts_count=F('posts_count') + 1)
        self.refresh_from_db()

    def decrease_like_earns(self):
        UserProfile.objects.filter(id=self.id).update(like_earns=F('like_earns') - 1)
        self.refresh_from_db()

    def decrease_like_puts(self):
        UserProfile.objects.filter(id=self.id).update(like_puts=F('like_puts') - 1)
        self.refresh_from_db()


class ProfileBadge(models.Model):
    class BadgeType(models.TextChoices):
        PostBadge = 'Post Badge', 'Post Badge'
        LikesGivenBadge = 'Likes Given Badge', 'Likes Given Badge'
        LikesTakenBadge = 'Likes Taken Badge', 'Likes Taken Badge'

    profile = models.ForeignKey(UserProfile, on_delete=models.CASCADE, related_name='badges')
    Badge_type = models.CharField(max_length=20, choices=BadgeType.choices, default=BadgeType.PostBadge)
    badge_value = models.BigIntegerField(default=0)
    awarded_on = models.DateTimeField(auto_now_add=True)


class RecentlyUserPostActivity(models.Manager):
    def get_queryset(self):
        return super().get_queryset().filter(
            done_at__lte=timezone.now(),
            done_at__gte=timezone.now().date()
        )


class UserPostsActivity(models.Model):
    class ActivityType(models.TextChoices):
        Like = 'Like', 'Like'
        Dislike = 'Dislike', 'Dislike'
        View = 'View', 'View'

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='user_activity')
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name='post_activity')

    done_at = models.DateTimeField(auto_now_add=True)
    activity_type = models.CharField(max_length=7, choices=ActivityType.choices)

    recently_viewed = RecentlyUserPostActivity()
    objects = models.Manager()


class UserFollow(models.Model):
    followee = models.ForeignKey(User, on_delete=models.CASCADE, related_name='followers')
    follower = models.ForeignKey(User, on_delete=models.CASCADE, related_name='following')
    followed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = (('follower', 'followee'),)


class UserNotification(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    read = models.BooleanField(default=False)


class UserMapping(models.Model):
    internal_user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='mappings')
    external_user = models.BigIntegerField(unique=True)


class LeaderBoard(models.Model):
    class MetricsType(models.TextChoices):
        PublishedPost = 'Published Post', 'Published Post'
        LikeReceived = 'Like Received', 'Like Received'
        Comment = 'Comment', 'Comment'

    class Meta:
        unique_together = ('user', 'metrics')

    user = models.ForeignKey(User, on_delete=models.CASCADE)
    metrics = models.CharField(choices=MetricsType.choices)
    metrics_value = models.BigIntegerField(default=0)
