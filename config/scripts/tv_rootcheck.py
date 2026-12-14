#!/usr/bin/env python3
"""检测创维电视的 root 是否还活着。

三层校验，任一失败即判定 root 掉了：
  1. adb 能连上（电视没掉线/ADB 没关）
  2. init.svc.rshd == running（开机自启的 root shell 服务还在）
  3. TCP 2323 发 `id`，返回里含 uid=0(root)（真的有 root，不是假象）

用法:
  python tv_rootcheck.py            # 输出 JSON，退出码 0=正常 1=异常
  python tv_rootcheck.py --binary   # 只输出 1/0，给 HA command_line 用

环境变量（与 wake_tv.py 一致）:
  TV_ADB_HOST  默认 192.168.31.124
  TV_ADB_PORT  默认 5555
  TV_ROOT_PORT 默认 2323
  TV_ADB_KEY   默认 /config/.android/adbkey

注意: 需要 /system/bin/su 与 rshd 服务（见 tvdesk-launcher/docs/devices/skyworth-65g5d/root.md）。
"""
import json
import os
import socket
import sys

from adb_shell.adb_device import AdbDeviceTcp
from adb_shell.auth.keygen import keygen
from adb_shell.auth.sign_pythonrsa import PythonRSASigner

HOST = os.environ.get("TV_ADB_HOST", "192.168.31.124")
PORT = int(os.environ.get("TV_ADB_PORT", "5555"))
ROOT_PORT = int(os.environ.get("TV_ROOT_PORT", "2323"))
KEY_PATH = os.environ.get("TV_ADB_KEY", "/config/.android/adbkey")


def get_signer():
    if not os.path.exists(KEY_PATH):
        os.makedirs(os.path.dirname(KEY_PATH), exist_ok=True)
        keygen(KEY_PATH)
    return PythonRSASigner.FromRSAKeyPath(KEY_PATH)


def check_rshd():
    """服务在不在跑。"""
    device = AdbDeviceTcp(HOST, PORT, default_transport_timeout_s=9.0)
    device.connect(rsa_keys=[get_signer()], auth_timeout_s=5.0)
    try:
        state = device.shell("getprop init.svc.rshd").strip()
    finally:
        device.close()
    return state


def check_root_uid():
    """走 2323 拿一次 uid，验证是真 root。"""
    with socket.create_connection((HOST, ROOT_PORT), timeout=8) as s:
        s.sendall(b"id\ngetprop init.svc.rshd\n")
        s.settimeout(5)
        buf = b""
        while True:
            try:
                chunk = s.recv(4096)
            except socket.timeout:
                break
            if not chunk:
                break
            buf += chunk
    return "uid=0(root)" in buf.decode("utf-8", "replace")


def main():
    result = {"ok": False, "rshd": None, "root_uid": False, "error": None}
    try:
        result["rshd"] = check_rshd()
        result["root_uid"] = check_root_uid()
        result["ok"] = result["rshd"] == "running" and result["root_uid"]
    except Exception as exc:  # adb 连不上 / 端口拒绝 / 认证失败
        result["error"] = f"{type(exc).__name__}: {exc}"

    if "--binary" in sys.argv:
        print("1" if result["ok"] else "0")
    else:
        print(json.dumps(result, ensure_ascii=False))
    sys.exit(0 if result["ok"] else 1)


if __name__ == "__main__":
    main()
