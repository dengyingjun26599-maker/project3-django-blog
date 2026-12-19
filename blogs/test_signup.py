"""普通作者在前台自助注册，保留原有的文章权限边界。"""
import secrets

from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse

from .models import BlogPost


User = get_user_model()


class SignupTests(TestCase):
    def setUp(self):
        self.url = reverse("signup")
        password = secrets.token_urlsafe()
        self.data = {"username": "新作者", "password1": password, "password2": password}

    def test_guest_sees_form_but_post_requires_csrf(self):
        response = self.client.get(self.url)
        self.assertTemplateUsed(response, "registration/signup.html")
        self.assertEqual(list(response.context["form"].fields), list(self.data))
        response = Client(enforce_csrf_checks=True).post(self.url, self.data)
        self.assertEqual(response.status_code, 403)
        self.assertFalse(User.objects.exists())

    def test_new_author_can_write_and_edit_own_posts_only(self):
        response = self.client.post(self.url, {
            **self.data, "is_staff": "1", "is_superuser": "1",
        }, follow=True)
        self.assertRedirects(response, reverse("blogs:mine"))
        self.assertContains(response, "注册成功，现在可以写文章了。")
        author = User.objects.get(username=self.data["username"])
        self.assertFalse(author.is_staff or author.is_superuser)
        self.assertTrue(author.check_password(self.data["password1"]))
        self.assertEqual(response.wsgi_request.user, author)
        values = {"title": "初稿", "text": "正文"}
        self.client.post(reverse("blogs:create"), values)
        post = BlogPost.objects.get(owner=author)
        update = {**values, "title": "定稿"}
        self.client.post(reverse("blogs:edit", args=[post.pk]), update)
        post.refresh_from_db()
        self.assertEqual(post.title, "定稿")
        other = BlogPost.objects.create(owner=User.objects.create_user("lin"), **values)
        response = self.client.post(reverse("blogs:edit", args=[other.pk]), update)
        self.assertEqual(response.status_code, 403)
        other.refresh_from_db()
        self.assertEqual(other.title, "初稿")

    def test_reject_reserved_duplicate_or_invalid_names(self):
        User.objects.create_user("Reader")
        for name in ("Reader", "reader", "AdMin", "邓俊杰", " ", " lin", "小 林", "a" * 31):
            with self.subTest(name=name):
                response = self.client.post(self.url, {**self.data, "username": name})
                self.assertIn("username", response.context["form"].errors)
        self.assertEqual(User.objects.count(), 1)

    def test_reject_mismatched_and_weak_passwords(self):
        for first, second in [("a", "b"), ("short", "short"), ("123456789", "123456789")]:
            with self.subTest(first=first):
                response = self.client.post(self.url, {
                    **self.data, "password1": first, "password2": second,
                })
                self.assertIn("password2", response.context["form"].errors)
        self.assertFalse(User.objects.exists())

    def test_signed_in_author_cannot_replace_session_with_signup(self):
        author = User.objects.create_user("lin")
        self.client.force_login(author)
        for response in (self.client.get(self.url), self.client.post(self.url, self.data)):
            self.assertRedirects(response, reverse("blogs:mine"))
        self.assertEqual(User.objects.count(), 1)
