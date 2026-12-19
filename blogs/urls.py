from django.urls import path
from django.views.generic import TemplateView

from . import views


app_name = "blogs"
urlpatterns = [
    path("", views.home, name="home"),
    path("about/", TemplateView.as_view(template_name="blogs/about.html"), name="about"),
    path("mine/", views.mine, name="mine"),
    path("posts/new/", views.create, name="create"),
    path("posts/<int:pk>/", views.detail, name="detail"),
    path("posts/<int:pk>/edit/", views.edit, name="edit"),
]
