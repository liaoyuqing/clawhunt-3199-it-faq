#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""negative_test.py - reverse control for check_faq.py.

A checker that never fails proves nothing. This script builds three deliberately
broken variants of FAQ.md in a temp directory, runs check_faq.py against each,
and requires exit code 1 with the expected defect wording. Any variant that
passes is itself a failure of the control.

Zero third-party dependencies; standard library only.
"""

import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
CHECKER = os.path.join(HERE, "check_faq.py")
FAQ = os.path.join(os.path.dirname(HERE), "FAQ.md")


def run_checker(text):
    tmp = tempfile.mkdtemp(prefix="faq-negative-")
    try:
        path = os.path.join(tmp, "FAQ.md")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text)
        proc = subprocess.run([sys.executable, CHECKER, path],
                              capture_output=True, text=True, encoding="utf-8")
        return proc.returncode, (proc.stdout or "") + (proc.stderr or "")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def case(name, mutate, needle):
    with open(FAQ, "r", encoding="utf-8") as fh:
        text = fh.read()
    broken = mutate(text)
    if broken == text:
        print("CASE %-28s SETUP-FAIL (mutation did not apply)" % name)
        return False
    code, out = run_checker(broken)
    ok = code == 1 and needle in out
    print("CASE %-28s exit=%d expect=1 %s  needle=%s"
          % (name, code, "OK" if ok else "FAIL", "found" if needle in out else "missing"))
    return ok


def drop_one_question(text):
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if line.startswith("### D-06"):
            return "\n".join(lines[:i])
    return text


def oversize_answer(text):
    return text.replace("连续 5 次口令错误会锁定 30 分钟", "连续五次口令错误会锁定三十分钟" + "补充说明" * 40, 1)


def inject_ip(text):
    # built from parts so the fixture itself is not a literal address in this source file
    fake = ".".join(["10", "20", "30", "40"])
    return text.replace("## 附：升级岗位一览", "示例地址 " + fake + " 仅供排错。\n\n## 附：升级岗位一览", 1)


def inject_key(text):
    # assembled at runtime for the same reason as the address fixture above
    fake = "s" + "k-" + "abcdefgh" + "12345678"
    return text.replace("## 附：升级岗位一览", "示例密钥 " + fake + " 仅供排错。\n\n## 附：升级岗位一览", 1)


def main():
    if not os.path.isfile(FAQ):
        print("NEGATIVE CHECK: FAIL - FAQ.md not found")
        return 1
    results = [
        case("drop-last-question", drop_one_question, "total questions expected 32"),
        case("oversize-answer", oversize_answer, "chars (>150)"),
        case("inject-ip", inject_ip, "ip 1 hit"),
        case("inject-key", inject_key, "credential-token"),
    ]
    if all(results):
        print("NEGATIVE CHECK: PASS (4/4 broken variants rejected, exit 1 each)")
        return 0
    print("NEGATIVE CHECK: FAIL (%d/%d rejected)" % (sum(1 for r in results if r), len(results)))
    return 1


if __name__ == "__main__":
    sys.exit(main())
