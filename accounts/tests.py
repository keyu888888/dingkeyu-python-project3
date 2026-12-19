from secrets import token_urlsafe
from uuid import uuid4

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse


class AccountFlowTests(TestCase):
    def test_register_logout_and_login_return_to_new_post(self):
        username = uuid4().hex
        password = token_urlsafe(24)
        new_post = reverse('blogs:new_post')
        login = reverse('accounts:login')
        response = self.client.post(reverse('accounts:register'), {
            'username': username,
            'password1': password,
            'password2': password,
        })
        self.assertRedirects(response, reverse('blogs:index'))
        user = get_user_model().objects.get(username=username)
        self.assertEqual(self.client.get(new_post).wsgi_request.user, user)

        self.assertRedirects(self.client.post(reverse('accounts:logout')), reverse('blogs:index'))
        self.assertRedirects(self.client.get(new_post), f'{login}?next={new_post}')

        # 登录失败不能恢复写入权限，成功后应回到最初请求的新建页。
        data = {'username': username, 'password': password + 'x', 'next': new_post}
        failed = self.client.post(login, data)
        self.assertTrue(failed.context['form'].non_field_errors())
        self.assertRedirects(self.client.get(new_post), f'{login}?next={new_post}')
        data['password'] = password
        response = self.client.post(login, data, follow=True)
        self.assertRedirects(response, new_post)
        self.assertEqual(response.wsgi_request.user, user)
