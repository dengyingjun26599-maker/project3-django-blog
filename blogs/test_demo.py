"""Run the demonstration setup against temporary files and the test database."""

import json
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase

from .models import BlogPost


User = get_user_model()


class PrepareDemoTests(TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        base = Path(directory.name)
        self.enterContext(self.settings(BASE_DIR=base))
        self.accounts = base / ".demo-accounts.json"
        self.posts = base / "demo_posts.json"

    def prepare(self, *args):
        output = StringIO()
        call_command("prepare_demo", *args, stdout=output)
        return output.getvalue()

    def test_accounts_only_and_manual_admin_workflow(self):
        output = self.prepare("--accounts-only")
        self.assertFalse(BlogPost.objects.exists())
        passwords = json.loads(self.accounts.read_text(encoding="utf-8"))
        self.assertEqual(set(passwords), {"admin", "lin", "kai"})
        self.assertEqual(len(set(passwords.values())), 3)
        for name, password in passwords.items():
            user = User.objects.get(username=name)
            self.assertEqual(user.is_superuser, name == "admin")
            self.assertEqual(user.is_staff, name == "admin")
            self.assertTrue(user.check_password(password))
            self.assertNotIn(password, output)

        admin = User.objects.get(username="admin")
        BlogPost.objects.create(owner=admin, title="手工录入", text="正文")
        self.prepare()
        self.assertEqual(BlogPost.objects.count(), 1)

    def test_repeat_preserves_edits_and_existing_passwords(self):
        self.posts.write_text(
            json.dumps([{"title": "甲", "text": "第一篇"}, {"title": "乙", "text": "第二篇"}]),
            encoding="utf-8",
        )
        self.prepare()
        admin = User.objects.get(username="admin")
        self.assertEqual(BlogPost.objects.filter(owner=admin).count(), 2)
        original = self.accounts.read_bytes()
        BlogPost.objects.filter(title="甲").update(title="已修改")
        admin.set_unusable_password()
        admin.save()
        self.prepare()
        admin.refresh_from_db()
        self.assertFalse(admin.has_usable_password())
        self.assertEqual(self.accounts.read_bytes(), original)
        self.assertCountEqual(BlogPost.objects.values_list("title", flat=True), ["已修改", "乙"])

    def test_missing_user_reuses_saved_local_password(self):
        self.prepare("--accounts-only")
        passwords = json.loads(self.accounts.read_text(encoding="utf-8"))
        User.objects.filter(username="kai").delete()
        self.prepare("--accounts-only")
        self.assertTrue(User.objects.get(username="kai").check_password(passwords["kai"]))

    def test_existing_ordinary_admin_is_not_promoted(self):
        admin = User.objects.create_user(username="admin")
        with self.assertRaises(CommandError):
            self.prepare("--accounts-only")
        admin.refresh_from_db()
        self.assertFalse(admin.is_superuser)
        self.assertEqual(User.objects.count(), 1)
