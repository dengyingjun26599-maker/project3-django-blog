from django import forms
from django.contrib.auth.forms import UserCreationForm, UsernameField

from .models import BlogPost


class SignupForm(UserCreationForm):
    username = UsernameField(label="用户名", max_length=30, strip=False)

    def clean_username(self):
        username = self.cleaned_data["username"]
        if any(char.isspace() for char in username):
            raise forms.ValidationError("用户名不能包含空白字符。")
        # admin 的前台署名也要保留，防止与站主混淆。
        if username.casefold() in {"admin", "邓俊杰"}:
            raise forms.ValidationError("该名称为站主保留，请换一个用户名。")
        return super().clean_username()


class BlogPostForm(forms.ModelForm):
    class Meta:
        model = BlogPost
        # 公开表单只接收正文和标题。作者由服务器根据登录会话决定。
        fields = ["title", "text"]
        widgets = {
            "title": forms.TextInput(attrs={"placeholder": "输入文章标题"}),
            "text": forms.Textarea(attrs={"rows": 14, "placeholder": "写下你的想法…"}),
        }
