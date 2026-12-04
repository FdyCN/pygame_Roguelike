"""文档和代码不许对不上。

这个项目栽过好几次：README 写 28 个测试（实际 100）、写 6 把武器（实际 10）、
v1 的年份写错。所以把关键数字做成机器校验。
"""
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_gdd_facts_match_code():
    result = subprocess.run(
        [sys.executable, "tools/doc_facts.py", "--check"],
        cwd=ROOT, capture_output=True, text=True, timeout=60,
    )
    assert result.returncode == 0, (
        "docs/GDD.md 的数据块和代码不一致：\n" + result.stdout + result.stderr
        + "\n修复：python tools/doc_facts.py --write"
    )


def test_docs_exist():
    for name in ("GDD.md", "ROADMAP.md", "architecture.md", "v1-vs-v2.md"):
        assert os.path.exists(os.path.join(ROOT, "docs", name)), f"缺 docs/{name}"
