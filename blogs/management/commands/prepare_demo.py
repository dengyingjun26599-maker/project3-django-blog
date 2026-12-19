"""Prepare local demonstration accounts and optional initial blog posts."""

import json
import os
import secrets

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from blogs.models import BlogPost


def read_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise CommandError(f"无法读取 {path.name}，请检查文件和 JSON 格式。") from exc


def local_passwords(path, missing):
    """数据库重建时沿用本地演示密码，已有账号的密码一律不改。"""
    if path.exists():
        passwords = read_json(path)
        if not isinstance(passwords, dict) or any(
            not isinstance(passwords.get(name), str) or not passwords[name]
            for name in missing
        ):
            raise CommandError("本地演示账号文件不完整，请检查 .demo-accounts.json。")
        return passwords

    passwords = {name: secrets.token_urlsafe(16) for name in missing}
    # 排他创建，防止意外覆盖已有文件。密码不写入终端或日志。
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as output:
        json.dump(passwords, output, indent=2)
    return passwords


def seed_posts(admin):
    articles = read_json(settings.BASE_DIR / "demo_posts.json")
    if not isinstance(articles, list) or len(articles) != 2:
        raise CommandError("demo_posts.json 应包含两篇文章。")
    for item in articles:
        if not isinstance(item, dict) or any(
            not isinstance(item.get(k), str) or not item[k].strip() for k in ("title", "text")
        ):
            raise CommandError("示例文章应包含标题和正文。")
        post = BlogPost(owner=admin, title=item["title"], text=item["text"])
        try:
            post.full_clean()
        except ValidationError as exc:
            raise CommandError("示例文章格式有误，请核对标题长度和正文。") from exc
        post.save()


class Command(BaseCommand):
    help = "准备本地演示账号和两篇示例文章，保留已有账号和内容。"

    def add_arguments(self, parser):
        parser.add_argument(
            "--accounts-only", action="store_true", help="仅准备账号，留待后台手动录入文章。"
        )

    @transaction.atomic
    def handle(self, *args, **options):
        User = get_user_model()
        path = settings.BASE_DIR / ".demo-accounts.json"
        names = ("admin", "lin", "kai")
        users = User.objects.in_bulk(names, field_name="username")
        for name, user in users.items():
            privileged = name == "admin"
            if user.is_staff != privileged or user.is_superuser != privileged:
                raise CommandError("请核对权限，admin 应为超级管理员，lin 和 kai 应为普通账号。")
        missing = [name for name in names if name not in users]
        if missing:
            passwords = local_passwords(path, missing)
            for name in missing:
                manager = User.objects
                create_user = manager.create_superuser if name == "admin" else manager.create_user
                users[name] = create_user(username=name, password=passwords[name])
            self.stdout.write(f"新建账号的密码保存在 {path.name}，请勿提交或分享该文件。")

        # 只判断是否已有文章，避免修改标题后重跑命令又生成同一篇文章。
        admin = users["admin"]
        if not options["accounts_only"] and not BlogPost.objects.filter(owner=admin).exists():
            seed_posts(admin)
            self.stdout.write("已录入两篇示例文章。")
        self.stdout.write(self.style.SUCCESS("本地演示准备完成。"))
