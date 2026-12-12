from datetime import timedelta
from unittest.mock import patch
from urllib.parse import urlencode
from uuid import uuid4

from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone

from .models import BlogPost


class BlogPermissionsTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        users = get_user_model().objects
        cls.author = users.create_user(username=f'author-{uuid4().hex}')
        cls.reader = users.create_user(username=f'reader-{uuid4().hex}')

        author_client = Client()
        author_client.force_login(cls.author)
        author_client.post(reverse('blogs:new_post'), {
            'title': '作者 A 的原文',
            'text': '公开给所有访客的正文。',
        })
        cls.post = BlogPost.objects.get(owner=cls.author, title='作者 A 的原文')

    def setUp(self):
        self.home_url = reverse('blogs:index')
        self.new_url = reverse('blogs:new_post')
        self.edit_url = reverse('blogs:edit_post', kwargs={'post_id': self.post.pk})

    def test_guest_can_read_posts_from_multiple_authors(self):
        other_post = BlogPost.objects.create(
            owner=self.reader, title='作者 B 的文章', text='第二位作者的正文。',
        )

        response = self.client.get(self.home_url)

        self.assertContains(response, self.post.title, status_code=200)
        self.assertContains(response, self.post.text)
        self.assertContains(response, self.author.get_username())
        self.assertContains(response, other_post.title)
        self.assertContains(response, other_post.text)
        self.assertContains(response, self.reader.get_username())

    def test_guest_is_redirected_from_new_and_edit(self):
        login_url = reverse('accounts:login')
        for url in (self.new_url, self.edit_url):
            destination = f'{login_url}?{urlencode({"next": url}, safe="/")}'
            with self.subTest(path=url, method='GET'):
                self.assertRedirects(self.client.get(url), destination)
            with self.subTest(path=url, method='POST'):
                response = self.client.post(url, {'title': '访客提交', 'text': '不应保存'})
                self.assertRedirects(response, destination)

        self.assertEqual(BlogPost.objects.count(), 1)
        self.assertEqual(BlogPost.objects.get(pk=self.post.pk).title, self.post.title)

    def test_author_creates_post_with_current_user_as_owner(self):
        self.client.force_login(self.author)
        form_page = self.client.get(self.new_url)
        self.assertEqual(tuple(form_page.context['form'].fields), ('title', 'text'))
        count_before = BlogPost.objects.count()

        response = self.client.post(self.new_url, {
            'title': '从新建表单发布',
            'text': '新建表单的正文',
            'owner': self.reader.pk,
        })

        self.assertRedirects(response, self.home_url)
        created = BlogPost.objects.get(title='从新建表单发布')
        self.assertEqual(created.owner, self.author)
        self.assertEqual(created.text, '新建表单的正文')
        self.assertEqual(BlogPost.objects.count(), count_before + 1)

    def test_author_edit_updates_same_post(self):
        self.client.force_login(self.author)
        self.assertContains(self.client.get(self.home_url), f'href="{self.edit_url}"')
        form_page = self.client.get(self.edit_url)
        self.assertEqual(form_page.status_code, 200)
        form = form_page.context['form']
        self.assertEqual(tuple(form.fields), ('title', 'text'))
        self.assertEqual(form.initial['title'], self.post.title)
        self.assertEqual(form.initial['text'], self.post.text)
        count_before = BlogPost.objects.count()

        response = self.client.post(self.edit_url, {
            'title': '修改后的标题',
            'text': '修改后的正文',
            'owner': self.reader.pk,
        })

        self.assertRedirects(response, self.home_url)
        updated = BlogPost.objects.get(pk=self.post.pk)
        self.assertEqual(updated.title, '修改后的标题')
        self.assertEqual(updated.text, '修改后的正文')
        self.assertEqual(updated.owner_id, self.post.owner_id)
        self.assertEqual(updated.date_added, self.post.date_added)
        self.assertEqual(BlogPost.objects.count(), count_before)
        home = self.client.get(self.home_url)
        self.assertContains(home, updated.text)
        self.assertNotContains(home, self.post.text)

    def test_other_user_sees_post_without_its_edit_link(self):
        self.client.force_login(self.reader)

        response = self.client.get(self.home_url)

        self.assertContains(response, self.post.title)
        self.assertContains(response, self.post.text)
        self.assertNotContains(response, f'href="{self.edit_url}"')

    def test_other_user_cannot_open_edit_form(self):
        self.client.force_login(self.reader)

        with patch('blogs.views.BlogPostForm') as form:
            response = self.client.get(self.edit_url)

        self.assertEqual(response.status_code, 404)
        form.assert_not_called()

    def test_other_user_cannot_submit_edit(self):
        self.client.force_login(self.reader)
        count_before = BlogPost.objects.count()

        with patch('blogs.views.BlogPostForm') as form:
            response = self.client.post(self.edit_url, {
                'title': 'B 尝试修改标题',
                'text': 'B 尝试修改正文',
            })

        self.assertEqual(response.status_code, 404)
        form.assert_not_called()
        saved = BlogPost.objects.get(pk=self.post.pk)
        self.assertEqual(saved.title, self.post.title)
        self.assertEqual(saved.text, self.post.text)
        self.assertEqual(saved.owner_id, self.post.owner_id)
        self.assertEqual(saved.date_added, self.post.date_added)
        self.assertEqual(BlogPost.objects.count(), count_before)

    def test_missing_post_returns_404(self):
        missing = BlogPost.objects.create(owner=self.author, title='临时文章', text='随后删除')
        url = reverse('blogs:edit_post', kwargs={'post_id': missing.pk})
        missing.delete()
        self.client.force_login(self.author)

        self.assertEqual(self.client.get(url).status_code, 404)
        response = self.client.post(url, {'title': '不存在的文章', 'text': '不应保存'})
        self.assertEqual(response.status_code, 404)
        self.assertEqual(BlogPost.objects.count(), 1)

    def test_blank_title_on_create_is_rejected(self):
        self.client.force_login(self.author)
        count_before = BlogPost.objects.count()

        response = self.client.post(self.new_url, {'title': '', 'text': '标题为空时不应保存'})

        form = response.context['form']
        self.assertEqual(form.errors.as_data()['title'][0].code, 'required')
        self.assertContains(response, form.errors['title'][0], status_code=200)
        self.assertEqual(BlogPost.objects.count(), count_before)

    def test_blank_title_on_edit_is_rejected(self):
        self.client.force_login(self.author)
        count_before = BlogPost.objects.count()

        response = self.client.post(self.edit_url, {'title': '', 'text': '无效修改'})

        form = response.context['form']
        self.assertEqual(form.errors.as_data()['title'][0].code, 'required')
        self.assertContains(response, form.errors['title'][0], status_code=200)
        saved = BlogPost.objects.get(pk=self.post.pk)
        self.assertEqual(saved.title, self.post.title)
        self.assertEqual(saved.text, self.post.text)
        self.assertEqual(BlogPost.objects.count(), count_before)

    def test_home_orders_by_time_then_primary_key(self):
        tied = BlogPost.objects.create(owner=self.reader, title='同时发布', text='第二条记录')
        earliest = BlogPost.objects.create(owner=self.reader, title='时间最早', text='第三条记录')
        common_time = timezone.now()
        BlogPost.objects.filter(pk__in=[self.post.pk, tied.pk]).update(date_added=common_time)
        BlogPost.objects.filter(pk=earliest.pk).update(date_added=common_time - timedelta(days=1))

        response = self.client.get(self.home_url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(list(response.context['posts']), [earliest, self.post, tied])
        page = response.content.decode()
        positions = [page.index(post.title) for post in (earliest, self.post, tied)]
        self.assertEqual(positions, sorted(positions))

    def test_empty_blog_has_empty_state(self):
        BlogPost.objects.all().delete()

        self.assertContains(self.client.get(self.home_url), '还没有文章。', status_code=200)


class AdminPublicationTests(TestCase):
    def test_admin_publishes_two_posts_through_add_form(self):
        administrator = get_user_model().objects.create_superuser(
            username=f'admin-{uuid4().hex}',
        )
        self.client.force_login(administrator)
        add_url = reverse('admin:blogs_blogpost_add')
        list_url = reverse('admin:blogs_blogpost_changelist')
        self.assertEqual(self.client.get(add_url).status_code, 200)

        for title in ('后台短文一', '后台短文二'):
            with self.subTest(title=title):
                response = self.client.post(add_url, {
                    'title': title,
                    'text': '通过 Django 后台新增文章。',
                    'owner': administrator.pk,
                    '_save': '1',
                })
                self.assertRedirects(response, list_url)
                self.assertContains(self.client.get(list_url), title)

        self.assertEqual(BlogPost.objects.filter(owner=administrator).count(), 2)
