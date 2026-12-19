#!/usr/bin/env python
"""项目管理命令入口。"""
import os
import sys

from django.core.management import execute_from_command_line


if __name__ == "__main__":
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "Blog.settings")
    execute_from_command_line(sys.argv)
