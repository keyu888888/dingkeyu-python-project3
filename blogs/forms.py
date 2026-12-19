from django import forms

from .models import BlogPost


class BlogPostForm(forms.ModelForm):
    class Meta:
        model = BlogPost
        # 作者由视图指定，发布时间由模型记录。
        fields = ('title', 'text')
        widgets = {'text': forms.Textarea(attrs={'rows': 9})}
