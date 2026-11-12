# -*- coding: utf-8 -*-
"""pytest 入口配置。

背景：这个仓库历史上用的是「模块顶层直接跑」的独立测试脚本
（tests/test_skills.py、test_classify.py …），import 就会执行，其中
test_parsing.py 还会真实联网。直接 `pytest tests/` 会把它们 import 进来，
导致卡住两分钟、甚至异常退出。

所以：用 pytest 时把脚本式用例排除，只收集 pytest 风格的用例；
脚本式用例仍按 README 第 9 节单独运行（python tests/test_classify.py）。
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

collect_ignore = [
    "smoke_test.py",
    "test_skills.py",
    "test_classify.py",
    "test_parsing.py",
    "test_frontend.py",
    "test_server_noise.py",
]
