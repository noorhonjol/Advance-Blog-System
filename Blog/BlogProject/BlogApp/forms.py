from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django.forms import ModelForm
from django import forms
from CoreApp.models import Comment, Post


class CommentForm(ModelForm):
    class Meta:
        model = Comment
        fields = ['content', ]


class PostForm(ModelForm):
    title = forms.CharField(widget=forms.TextInput(attrs={
        'placeholder': 'Enter post title',
    }), help_text='Enter a compelling title.')

    content = forms.CharField(widget=forms.Textarea(attrs={
        'placeholder': 'What are your thoughts?',
    }), help_text='Write the content of your post here.')

    class Meta:
        model = Post
        fields = ['title', 'content']


class UserRegisterForm(UserCreationForm):
    email = forms.EmailField(required=True)

    class Meta:
        model = User
        fields = ['username', 'email', 'password1', 'password2']
