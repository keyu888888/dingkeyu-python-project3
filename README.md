# Blog 课程项目

Python 程序设计课程练习 19-1 Blog 和 19-5 Protected Blog。首页展示所有作者的文章。登录用户可以写文章，每篇文章的前台编辑权限归作者。

## 目录

| 路径 | 职责 |
| --- | --- |
| `Blog/` | 项目配置、数据库设置和总路由 |
| `blogs/` | 文章模型、后台管理、首页、新建和编辑表单、权限测试 |
| `accounts/` | 用户注册、登录和退出 |
| `blogs/templates/blogs/`、`accounts/templates/registration/` | 博客及账号页面模板 |
| `blogs/static/blogs/` | 页面样式和首页封面 |
| `blogs/migrations/` | 创建文章表及作者外键的迁移 |
| `requirements.txt` | 可复现的依赖版本 |

## 本机验收环境

| 组件 | 实际版本 |
| --- | --- |
| Python | 3.14.0（Windows x64） |
| Django | 6.1.4 |
| asgiref | 3.13.0 |
| sqlparse | 0.6.1 |
| tzdata | 2026.6 |
| SQLite | 3.50.4（由 Python 提供） |

## 从干净仓库运行

在 Windows PowerShell 中进入含 `manage.py` 的仓库根目录。先确认 `python --version` 指向 Python 3.14，再执行下列命令。执行 `createsuperuser` 时按提示为自己的本地账号设置用户名和密码。

```powershell
python --version
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py createsuperuser
.\.venv\Scripts\python.exe manage.py runserver
```

打开 [首页](http://127.0.0.1:8000/) 或 [Django 后台](http://127.0.0.1:8000/admin/)。新数据库启动时首页显示「还没有文章。」。进入后台并登录后，在「博客 → 文章」点击「增加文章」，填写标题和正文、选择作者、保存。重复一次，退出登录后就能在首页看到两篇文章。也可以从前台注册一个普通账号，再从「写文章」入口发布。

在另一个 PowerShell 窗口进入同一目录运行验收命令。Django 测试会自行建立与本机数据隔离的测试数据库。

```powershell
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
.\.venv\Scripts\python.exe manage.py test --verbosity 2
```

## URL 与权限

| 地址 | URL 名称 | 用途 |
| --- | --- | --- |
| `/` | `blogs:index` | 游客和登录用户都能阅读全部文章 |
| `/posts/new/` | `blogs:new_post` | 登录用户填写标题和正文，作者由服务器取当前用户 |
| `/posts/<post_id>/edit/` | `blogs:edit_post` | 作者可以编辑自己的文章，其他登录用户得到 404 |
| `/accounts/register/` | `accounts:register` | 注册后自动登录 |
| `/accounts/login/` | `accounts:login` | 登录，也接收受保护页面传来的返回地址 |
| `/accounts/logout/` | `accounts:logout` | 通过页面按钮提交 POST 退出 |
| `/admin/` | `admin:index` | 具备后台权限的管理员管理文章 |

游客访问新建或编辑地址时会跳转到登录页。首页按 `date_added` 升序排列，时间相同的文章按主键升序排列，使顺序稳定。前台编辑视图先根据文章主键和当前用户筛选文章，再创建表单。

仓库提交模板、静态文件、迁移和测试代码。SQLite 数据库、虚拟环境、缓存和本地凭证由项目级 `.gitignore` 排除，助教通过迁移和后台表单生成自己的演示数据。
