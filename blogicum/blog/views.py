from django.contrib.auth import get_user_model
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.utils.functional import cached_property
from django.views.generic import (
    CreateView, DeleteView, DetailView, ListView, UpdateView,
)

from .forms import CommentForm, PostForm, ProfileForm
from .models import Category, Comment, Post


class PostListView(ListView):
    template_name = 'blog/index.html'
    paginate_by = 10

    def get_posts(self):
        return Post.objects.published()

    def get_queryset(self):
        return self.get_posts().for_listing()

    def paginate_queryset(self, queryset, page_size):
        paginator = self.get_paginator(queryset, page_size)
        page = paginator.get_page(self.request.GET.get(self.page_kwarg))
        return paginator, page, page.object_list, page.has_other_pages()


class CategoryPostsView(PostListView):
    template_name = 'blog/category.html'

    @cached_property
    def category(self):
        return get_object_or_404(
            Category, slug=self.kwargs['category_slug'], is_published=True,
        )

    def get_posts(self):
        return super().get_posts().filter(category=self.category)

    def get_context_data(self, **kwargs):
        return super().get_context_data(category=self.category, **kwargs)


class ProfileView(PostListView):
    template_name = 'blog/profile.html'

    @cached_property
    def profile(self):
        return get_object_or_404(
            get_user_model(), username=self.kwargs['username'],
        )

    def get_posts(self):
        if self.request.user == self.profile:
            return self.profile.posts.all()
        return self.profile.posts.published()

    def get_context_data(self, **kwargs):
        return super().get_context_data(profile=self.profile, **kwargs)


class ProfileUpdateView(LoginRequiredMixin, UpdateView):
    template_name = 'blog/user.html'
    form_class = ProfileForm

    def get_object(self, queryset=None):
        return self.request.user

    def get_success_url(self):
        return reverse('blog:profile', args=[self.object.username])


def get_visible_post(user, post_id):
    posts = Post.objects.select_related('author', 'category', 'location')
    visible = posts.published()
    if user.is_authenticated:
        visible = visible | posts.filter(author=user)
    return get_object_or_404(visible, pk=post_id)


def post_context(post):
    return {
        'post': post,
        'comments': post.comments.select_related('author'),
    }


class PostDetailView(DetailView):
    template_name = 'blog/detail.html'
    context_object_name = 'post'

    def get_object(self, queryset=None):
        return get_visible_post(self.request.user, self.kwargs['post_id'])

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(post_context(self.object), form=CommentForm())
        return context


class PostCreateView(LoginRequiredMixin, CreateView):
    template_name = 'blog/create.html'
    form_class = PostForm

    def form_valid(self, form):
        form.instance.author = self.request.user
        return super().form_valid(form)

    def get_success_url(self):
        return reverse('blog:profile', args=[self.request.user.username])


class AuthorRequiredMixin:
    def dispatch(self, request, *args, **kwargs):
        if self.target.author_id != request.user.pk:
            return redirect('blog:post_detail', self.kwargs['post_id'])
        return super().dispatch(request, *args, **kwargs)

    @cached_property
    def target(self):
        return super().get_object()

    def get_object(self, queryset=None):
        return self.target


class PostUpdateView(AuthorRequiredMixin, UpdateView):
    model = Post
    pk_url_kwarg = 'post_id'
    template_name = 'blog/create.html'
    form_class = PostForm

    def get_success_url(self):
        return reverse('blog:post_detail', args=[self.object.pk])


class PostDeleteView(LoginRequiredMixin, AuthorRequiredMixin, DeleteView):
    model = Post
    pk_url_kwarg = 'post_id'
    template_name = 'blog/create.html'
    http_method_names = ['get', 'post', 'head', 'options']

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Шаблон подтверждения выводит публикацию из form.instance.
        context['form'].instance = self.object
        return context

    def get_success_url(self):
        return reverse('blog:profile', args=[self.request.user.username])


class CommentCreateView(LoginRequiredMixin, CreateView):
    template_name = 'blog/detail.html'
    form_class = CommentForm
    http_method_names = ['post', 'options']

    @cached_property
    def post_object(self):
        return get_visible_post(self.request.user, self.kwargs['post_id'])

    def form_valid(self, form):
        form.instance.post = self.post_object
        form.instance.author = self.request.user
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(post_context(self.post_object))
        return context

    def get_success_url(self):
        return reverse('blog:post_detail', args=[self.post_object.pk])


class CommentChangeMixin(AuthorRequiredMixin):
    model = Comment
    pk_url_kwarg = 'comment_id'
    template_name = 'blog/comment.html'
    context_object_name = 'comment'

    def get_queryset(self):
        return super().get_queryset().filter(post_id=self.kwargs['post_id'])

    def get_success_url(self):
        return reverse('blog:post_detail', args=[self.kwargs['post_id']])


class CommentUpdateView(LoginRequiredMixin, CommentChangeMixin, UpdateView):
    form_class = CommentForm


class CommentDeleteView(LoginRequiredMixin, CommentChangeMixin, DeleteView):
    http_method_names = ['get', 'post', 'head', 'options']
