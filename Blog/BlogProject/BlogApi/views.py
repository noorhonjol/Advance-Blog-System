from django.shortcuts import get_object_or_404
from rest_framework import viewsets
from rest_framework.authtoken.admin import User
from rest_framework.exceptions import PermissionDenied
from rest_framework.generics import ListAPIView
from rest_framework.permissions import IsAuthenticated, IsAuthenticatedOrReadOnly, IsAdminUser
from BlogApi.paginations import PostListPagination
from BlogApi.permissions import IsAuthorizedOrReadOnly
from BlogApi.serializers import PostSerializer, CommentSerializer, UserSerializer
from CoreApp.Services.post_service import PostService
from CoreApp.Services.services_utility import map_response_to_exception
from CoreApp.models import Post


class UserViewSet(viewsets.ModelViewSet):
    queryset = User.objects.all()
    serializer_class = UserSerializer

    def get_permissions(self):
        if self.action in ['list', 'retrieve']:
            return [IsAdminUser()]

        return super().get_permissions()


class PostViewSet(viewsets.ModelViewSet):
    pagination_class = PostListPagination
    serializer_class = PostSerializer
    permission_classes = [IsAuthenticatedOrReadOnly, IsAuthorizedOrReadOnly]

    def perform_create(self, serializer):
        user = self.request.user
        data = serializer.validated_data
        status = data.get('status', 'draft')
        created_post = PostService.add_new_post(user, data, status)

        if not created_post.success:
            raise map_response_to_exception(created_post.message)

    def get_queryset(self):
        if self.action == 'list':
            posts = PostService.get_ordered_published_posts()
            if not posts.success:
                raise map_response_to_exception(posts.message)

            return posts.data

        return Post.objects.all()

    def get_object(self):

        obj = super().get_object()
        if obj.status == Post.Status.DRAFT and self.request.user != obj.user:
            raise PermissionDenied("You do not have permission to access this post.")

        return obj


class CommentViewSet(viewsets.ModelViewSet):
    serializer_class = CommentSerializer
    permission_classes = [IsAuthenticatedOrReadOnly, IsAuthorizedOrReadOnly]

    def perform_create(self, serializer):
        post_id = self.kwargs.get('post_id')
        post = get_object_or_404(Post, pk=post_id)
        comment_content = serializer.validated_data['comment_body']
        user = self.request.user
        added_comment = PostService.comment_on_post(post_id=post, user_id=user.id, comment_content=comment_content)

        if not added_comment.success:
            raise map_response_to_exception(added_comment.message)

    def get_queryset(self):
        post_id = self.kwargs.get('post_id')
        post = get_object_or_404(Post.published_posts, pk=post_id)
        return post.comments.all()


class UserPostsView(ListAPIView):
    serializer_class = PostSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        return Post.objects.filter(user=user)
