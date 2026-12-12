from django.conf import settings
from django.db import models


class BlogPost(models.Model):
    title = models.CharField('标题', max_length=200)
    text = models.TextField('正文')
    date_added = models.DateTimeField('发布时间', auto_now_add=True)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        verbose_name='作者',
    )

    class Meta:
        verbose_name = '文章'
        verbose_name_plural = '文章'

    def __str__(self):
        return self.title
