import re

from django.conf import settings
from django.db import models
from django.urls import reverse


class BlogPost(models.Model):
    title = models.CharField("标题", max_length=180)
    text = models.TextField("正文")
    date_added = models.DateTimeField("发布日期", auto_now_add=True)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="blog_posts",
        verbose_name="作者",
    )

    class Meta:
        # 同时发布的文章以主键确定先后，改标题不会影响排序。
        ordering = ["-date_added", "-pk"]
        verbose_name = "文章"
        verbose_name_plural = "文章"

    def __str__(self):
        return self.title

    @property
    def blocks(self):
        """分离标题、代码和正文。内容交给模板自动转义，不把用户输入当 HTML。"""
        lines = []
        in_code = False
        for line in self.text.splitlines():
            if line.strip().startswith("```"):
                if lines:
                    yield ("code" if in_code else "text"), "\n".join(lines)
                lines = []
                in_code = not in_code
            elif in_code:
                lines.append(line)
            elif not line.strip() or line.startswith("## "):
                if lines:
                    yield "text", "\n".join(lines)
                    lines = []
                if line.startswith("## "):
                    yield "heading", line[3:]
            else:
                lines.append(line)
        if lines:
            yield ("code" if in_code else "text"), "\n".join(lines)

    @property
    def excerpt(self):
        """优先显示首段中的完整句子，避免在列表里截断一个短句。"""
        first = self.text.strip().partition("\n")[0].strip()
        for end in re.finditer(r"[。！？][”’」]?|[.!?](?=\s|$)", first):
            if end.end() >= 16:
                return first[:end.end()]
        return first

    def get_absolute_url(self):
        return reverse("blogs:detail", args=[self.pk])
