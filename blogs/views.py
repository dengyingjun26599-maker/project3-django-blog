from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods, require_safe

from .forms import BlogPostForm
from .models import BlogPost


@require_safe
def home(request):
    posts = BlogPost.objects.select_related("owner")
    q = request.GET.get("q", "").strip()
    if q:
        posts = posts.filter(Q(title__icontains=q) | Q(text__icontains=q))
    return render(request, "blogs/home.html", {"posts": posts, "q": q})


@require_safe
def detail(request, pk):
    post = get_object_or_404(BlogPost.objects.select_related("owner"), pk=pk)
    return render(request, "blogs/detail.html", {"post": post})


@login_required
@require_safe
def mine(request):
    posts = request.user.blog_posts.select_related("owner")
    return render(request, "blogs/mine.html", {"posts": posts})


@login_required
@require_http_methods(["GET", "POST"])
def create(request):
    form = BlogPostForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        post = form.save(commit=False)
        post.owner = request.user
        post.save()
        messages.success(request, "文章已发布。")
        return redirect(post)
    return render(request, "blogs/form.html", {"form": form, "post": None})


@login_required
@require_http_methods(["GET", "POST"])
def edit(request, pk):
    post = get_object_or_404(BlogPost.objects.select_related("owner"), pk=pk)
    # GET 展示表单和 POST 保存修改前均检查作者，避免直接访问编辑地址绕过限制。
    if post.owner_id != request.user.pk:
        return render(request, "403.html", {"post": post}, status=403)

    # instance 绑定原记录，表单保存时更新该行，发布日期和作者均保持不变。
    data = request.POST if request.method == "POST" else None
    form = BlogPostForm(data, instance=post)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "修改已保存。")
        return redirect(post)
    return render(request, "blogs/form.html", {"form": form, "post": post})
