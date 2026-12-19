from django.contrib import admin

from .models import BlogPost


@admin.register(BlogPost)
class BlogPostAdmin(admin.ModelAdmin):
    list_display = ["title", "owner", "date_added"]
    list_select_related = ["owner"]
    search_fields = ["title", "text", "owner__username"]
    date_hierarchy = "date_added"
    actions = None  # 禁止批量删除绕过逐篇作者校验。

    def get_readonly_fields(self, request, obj=None):
        # 超级用户可以在录入初始文章时选择作者，之后作者不可变更。
        if obj is None and request.user.is_superuser:
            return ("date_added",)
        return ("date_added", "owner")

    def get_changeform_initial_data(self, request):
        return {"owner": request.user.pk}

    def save_model(self, request, obj, form, change):
        if not change and not request.user.is_superuser:
            obj.owner = request.user
        super().save_model(request, obj, form, change)

    def has_change_permission(self, request, obj=None):
        return super().has_change_permission(request, obj) and (
            obj is None or obj.owner_id == request.user.pk
        )

    def has_delete_permission(self, request, obj=None):
        return super().has_delete_permission(request, obj) and (
            obj is None or obj.owner_id == request.user.pk
        )
