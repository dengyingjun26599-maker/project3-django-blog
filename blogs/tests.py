"""用独立测试库验证公开阅读、身份、写入结果和逐篇权限。"""
import secrets
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse

from .models import BlogPost


class BlogTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.password = secrets.token_urlsafe()
        cls.lin = User.objects.create_user("lin", password=cls.password)
        cls.kai = User.objects.create_user("kai")
        cls.admin = User.objects.create_superuser("admin")
        cls.article = BlogPost.objects.create(title="NumPy 笔记", text="图像分块", owner=cls.lin)
        cls.other = BlogPost.objects.create(title="散点图", text="使用 Matplotlib", owner=cls.kai)
        # 让第一篇拥有更新的日期，确认首页确实按日期排序。
        BlogPost.objects.filter(pk=cls.other.pk).update(
            date_added=cls.article.date_added - timedelta(days=1)
        )
        cls.create_url = reverse("blogs:create")
        cls.edit_url = reverse("blogs:edit", args=[cls.article.pk])
        cls.new_values = {"title": "新标题", "text": "更新后的正文"}

    def test_guest_can_list_and_read_every_post(self):
        response = self.client.get(reverse("blogs:home"))
        self.assertEqual(list(response.context["posts"]), [self.article, self.other])
        for post in (self.article, self.other):
            self.assertContains(response, post.title)
            self.assertContains(response, post.get_absolute_url())
            self.assertContains(self.client.get(post.get_absolute_url()), post.text)

    def test_about_page_is_public(self):
        self.assertTemplateUsed(self.client.get(reverse("blogs:about")), "blogs/about.html")

    def test_index_excerpt_preserves_decimal_and_full_article(self):
        first = "这一次验证集的分类准确率为 95.6%。"
        rest = "这句话只出现在详情页。"
        self.article.text = first + rest
        self.article.save()
        index = self.client.get(reverse("blogs:home"))
        self.assertContains(index, first)
        self.assertNotContains(index, rest)
        self.assertContains(self.client.get(self.article.get_absolute_url()), first + rest)

    def test_search_matches_title_or_body(self):
        for query, expected in [
            ("  numpy  ", [self.article]),
            ("分块", [self.article]),
            ("Matplotlib", [self.other]),
            ("不存在的内容", []),
            (" ", [self.article, self.other]),
        ]:
            with self.subTest(query=query):
                response = self.client.get(reverse("blogs:home"), {"q": query})
                self.assertEqual(response.context["q"], query.strip())
                self.assertEqual(list(response.context["posts"]), expected)

    def test_guest_writes_require_login(self):
        for url in (self.create_url, self.edit_url):
            for response in (self.client.get(url), self.client.post(url, self.new_values)):
                self.assertRedirects(response, f"{reverse('login')}?next={url}")
        self.article.refresh_from_db()
        self.assertEqual(self.article.title, "NumPy 笔记")
        self.assertEqual(BlogPost.objects.count(), 2)

    def test_login_and_logout(self):
        login = self.client.post(reverse("login"), {
            "username": self.lin.username, "password": self.password, "next": self.edit_url,
        })
        self.assertRedirects(login, self.edit_url)
        self.assertEqual(self.client.get(reverse("logout")).status_code, 405)
        self.assertRedirects(self.client.post(reverse("logout")), reverse("blogs:home"))
        self.assertEqual(self.client.get(self.edit_url).status_code, 302)

    def test_mine_is_private_and_only_lists_own_posts(self):
        url = reverse("blogs:mine")
        self.assertRedirects(self.client.get(url), f"{reverse('login')}?next={url}")
        self.client.force_login(self.lin)
        self.assertEqual(list(self.client.get(url).context["posts"]), [self.article])

    def test_create_uses_signed_in_user_and_permits_same_title(self):
        self.client.force_login(self.lin)
        form = self.client.get(self.create_url).context["form"]
        self.assertFalse(form.is_bound)
        self.assertEqual(list(form.fields), ["title", "text"])
        response = self.client.post(self.create_url, {
            "title": self.article.title, "text": "另一篇同名文章", "owner": self.kai.pk,
        })
        self.assertEqual(BlogPost.objects.count(), 3)
        new_post = BlogPost.objects.get(text="另一篇同名文章")
        self.assertEqual(new_post.owner, self.lin)
        self.assertRedirects(response, new_post.get_absolute_url())
        self.assertEqual(self.client.get(new_post.get_absolute_url()).status_code, 200)

    def test_author_edits_same_record_and_keeps_owner_and_date(self):
        self.client.force_login(self.lin)
        original_date = self.article.date_added
        form = self.client.get(self.edit_url).context["form"]
        self.assertEqual(form.initial["title"], self.article.title)
        self.assertEqual(form.initial["text"], self.article.text)
        response = self.client.post(self.edit_url, {**self.new_values, "owner": self.kai.pk})
        self.assertRedirects(response, self.article.get_absolute_url())
        self.article.refresh_from_db()
        self.assertEqual(BlogPost.objects.count(), 2)
        self.assertEqual(self.article.owner, self.lin)
        self.assertEqual(self.article.date_added, original_date)
        self.assertEqual(self.article.title, self.new_values["title"])
        self.assertEqual(self.article.text, self.new_values["text"])
        self.assertContains(self.client.get(reverse("blogs:home")), self.new_values["title"])

    def test_non_owner_can_read_but_cannot_open_or_submit_editor(self):
        self.client.force_login(self.kai)
        detail = self.client.get(self.article.get_absolute_url())
        self.assertContains(detail, self.article.text)
        self.assertNotContains(detail, self.edit_url)
        self.assertEqual(self.client.get(self.edit_url).status_code, 403)
        self.assertEqual(self.client.post(self.edit_url, self.new_values).status_code, 403)
        self.article.refresh_from_db()
        self.assertEqual(self.article.title, "NumPy 笔记")
        self.assertEqual(self.article.text, "图像分块")
        self.assertEqual(self.article.owner, self.lin)

    def test_invalid_forms_never_write(self):
        self.client.force_login(self.lin)
        for url in (self.create_url, self.edit_url):
            for title, text in [("  ", "内容"), ("标题", ""), ("a" * 181, "内容")]:
                response = self.client.post(url, {"title": title, "text": text})
                self.assertEqual(response.status_code, 200)
                self.assertTrue(response.context["form"].errors)
        self.article.refresh_from_db()
        self.assertEqual(self.article.title, "NumPy 笔记")
        self.assertEqual(BlogPost.objects.count(), 2)

    def test_unknown_post_returns_not_found(self):
        self.client.force_login(self.lin)
        for name in ("blogs:detail", "blogs:edit"):
            self.assertEqual(self.client.get(reverse(name, args=[999])).status_code, 404)

    def test_write_requires_csrf_token(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.lin)
        for url in (self.create_url, self.edit_url):
            self.assertEqual(client.post(url, self.new_values).status_code, 403)

    def test_post_body_escapes_html(self):
        self.article.text = "<b>正文</b>"
        self.article.save()
        detail = self.client.get(self.article.get_absolute_url())
        self.assertContains(detail, "&lt;b&gt;正文&lt;/b&gt;")

    def test_admin_can_add_post_with_owner(self):
        self.client.force_login(self.admin)
        response = self.client.post(reverse("admin:blogs_blogpost_add"), {
            **self.new_values, "owner": self.lin.pk, "_save": "保存",
        })
        self.assertEqual(response.status_code, 302)
        self.assertEqual(BlogPost.objects.get(title="新标题").owner, self.lin)

    def test_admin_cannot_change_or_delete_another_authors_post(self):
        self.client.force_login(self.admin)
        for action in ("change", "delete"):
            url = reverse(f"admin:blogs_blogpost_{action}", args=[self.article.pk])
            self.assertEqual(self.client.post(url, self.new_values).status_code, 403)
        self.article.refresh_from_db()
        self.assertEqual(self.article.title, "NumPy 笔记")
