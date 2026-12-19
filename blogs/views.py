from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from .forms import BlogPostForm
from .models import BlogPost


def index(request):
    # 所有作者的文章都公开。发布时间相同时按主键保持顺序稳定。
    posts = BlogPost.objects.select_related('owner').order_by('date_added', 'pk')
    return render(request, 'blogs/index.html', {'posts': posts})


@login_required
def new_post(request):
    if request.method == 'POST':
        form = BlogPostForm(request.POST)
        if form.is_valid():
            # 先补上当前登录用户，再将完整文章写入数据库。
            post = form.save(commit=False)
            post.owner = request.user
            post.save()
            return redirect('blogs:index')
    else:
        form = BlogPostForm()

    return render(request, 'blogs/new_post.html', {'form': form})


@login_required
def edit_post(request, post_id):
    # 预填和提交表单都先检查归属，避免直接访问地址绕过页面限制。
    post = get_object_or_404(BlogPost, pk=post_id, owner=request.user)

    if request.method == 'POST':
        # 绑定已经核对过作者的记录，保存时更新原文章。
        form = BlogPostForm(request.POST, instance=post)
        if form.is_valid():
            form.save()
            return redirect('blogs:index')
    else:
        form = BlogPostForm(instance=post)

    return render(request, 'blogs/edit_post.html', {'form': form, 'post': post})
