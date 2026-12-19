# jj手记 · Django 个人博客

Python Programming · Project 3。访客可以浏览全部文章、搜索标题和正文。访客可以注册，登录后可写文章，作者可以在「我的文章」里编辑自己的内容。首页的两篇示例文章取材于 NumPy 图像分块和鸢尾花分类可视化实验。

## 本地运行

在 Windows 电脑上使用 Python 3.14 和 Django 5.2.20 验证。项目和应用分别为 `Blog`、`blogs`，数据库使用 SQLite。无需其他数据库服务或外部前端资源。

**Windows 快速启动**　解压源码，确保能在终端运行 `python`，双击 `start.cmd`。首次运行会创建项目专用虚拟环境，从 PyPI 安装依赖，执行迁移并准备演示数据。在浏览器打开 [博客首页](http://127.0.0.1:8000/)。保持终端窗口开启，按 Ctrl+C 停止。已有环境可重复启动。

**手动启动**　在包含 `manage.py` 的文件夹中打开 PowerShell，执行以下命令。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py prepare_demo
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

macOS 或 Linux 可用 `python3 -m venv .venv`，其余命令把解释器改成 `.venv/bin/python`。如端口已占用，可将最后一行的 8000 换成 8001，访问对应端口。

## 阅读与操作

- 按 `/` 聚焦搜索框，输入关键词筛选标题和正文。按 Esc 清除关键词，再按一次移出焦点。关闭 JavaScript 后仍可按回车搜索。
- 月亮或太阳按钮切换深浅配色。默认跟随初次访问时的系统偏好，手动选择保存在本机浏览器。
- 首页的蓝色线稿由 49 个椭圆组成，呼应图像编码笔记里的 49 个分块。启用系统减弱动态效果后线稿保持静止。窄屏收起线稿，保留阅读和写作空间。
- 阅读长文时，页面上沿显示滚动进度。博客使用系统字体，无需在线字体、图片或前端框架。

## 注册与访问范围

点击导航栏或登录页的「注册」，也可以直接访问 [注册页](http://127.0.0.1:8000/accounts/signup/)。用户名不超过 30 个字符，密码需通过 Django 的校验。注册后自动登录，普通作者可以发布文章、修改自己的文章，不能进入管理后台。正文支持用两个井号加空格标记小标题，用单独一行的三个反引号包围代码块。

默认地址 127.0.0.1 指向当前电脑。其他人可以下载源码，在自己的电脑运行并注册，也可使用初始化生成的两个普通账号演示权限。各电脑的账号和文章互相独立。课程演示无需公网部署。

## 账号及初始文章

`prepare_demo` 首次创建本地账号，随机密码写入本机项目根目录的 `.demo-accounts.json`，可在编辑器中打开。用户名对应的值是该账号的初始密码。请勿分享这个文件、数据库或 `.secret-key`。所有这些文件已被 Git 忽略。登录后点击右上角用户名可退出。

| 账号 | 类型 | 用途 |
| --- | --- | --- |
| admin | 超级用户 | [管理后台](http://127.0.0.1:8000/admin/) 录入文章。前台署名为邓俊杰 |
| lin | 普通作者 | 新增文章、编辑自己的文章 |
| kai | 普通作者 | 阅读 lin 的文章，测试编辑限制 |

默认命令仅在 admin 尚无文章时导入 `demo_posts.json` 中的两篇短文。重复运行不会重置现有账号的密码或覆盖已编辑的文章。若手动修改密码，本地文件不会同步，忘记时可用虚拟环境执行 `python manage.py changepassword lin` 等命令重设。

**复现后台手工录入**　在新数据库完成迁移后，使用 `python manage.py prepare_demo --accounts-only` 代替默认的初始化命令，再手动启动服务。用 admin 登录管理后台，在「个人博客 → 文章 → 增加」分别填写两篇文章的标题和正文，作者选 admin，分别保存。可从 `demo_posts.json` 取材。回到后台列表确认有两篇文章。以下命令均假设已激活虚拟环境，也可以使用上面的完整解释器路径。

## 课堂演示

1. 退出登录，访问首页和详情页。搜索「鸢尾花」检查检索结果。直接打开 `/posts/new/` 应跳到登录页。
2. 用 lin 登录，点击「写文章」，填写标题和正文。发布后记下详情页地址，例如 `/posts/3/`。编辑时会预填原值。修改标题，点击「保存修改」，刷新页面确认标题保留、文章数量不变。
3. 在另一个浏览器窗口用 kai 登录。阅读上一步的详情页，页面无编辑按钮。手动打开同一文章的编辑地址，例如 `/posts/3/edit/`，应显示 403。编号以实际地址为准。
4. 返回原文，确认标题未变。自动化测试还会验证非作者直接提交表单时不能写入。

## 代码与验证

| 位置 | 说明 |
| --- | --- |
| `Blog/settings.py`、`Blog/urls.py` | 本地配置、认证路由、后台和应用入口 |
| `blogs/models.py` | BlogPost 保存标题、正文、自动创建时间和作者，先按时间再按主键降序排列 |
| `blogs/forms.py`、`blogs/views.py` | 表单只接收标题和正文。新增时由会话指定作者，编辑前检查作者并绑定原记录 |
| `blogs/admin.py` | 后台录入及对象级修改和删除权限 |
| `templates/`、`static/` | 响应式模板、椭圆线稿、深浅主题、搜索和字数提示 |
| `blogs/management/commands/prepare_demo.py` | 准备本地演示数据 |
| `blogs/tests.py`、`blogs/test_demo.py`、`blogs/test_signup.py` | 访问控制、表单、搜索、后台、初始化测试 |

```powershell
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test blogs -v 2
```

测试使用独立数据库。预期通过 25 项测试。此项目面向本地课程演示，默认开启调试模式，服务绑定本机回环地址。
