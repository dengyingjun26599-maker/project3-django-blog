from django import forms

from .models import BlogPost


class BlogPostForm(forms.ModelForm):
    class Meta:
        model = BlogPost
        # 公开表单只接收正文和标题。作者由服务器根据登录会话决定。
        fields = ["title", "text"]
        widgets = {
            "title": forms.TextInput(attrs={"placeholder": "输入文章标题"}),
            "text": forms.Textarea(attrs={"rows": 14, "placeholder": "写下你的想法…"}),
        }
