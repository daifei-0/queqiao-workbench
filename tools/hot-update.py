#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""鹊桥创作工作台 · 全应用热更新与远程功能权限引擎

子命令：
  python tools/hot-update.py check [--manifest-url URL] [--timeout 8]
  python tools/hot-update.py apply [--zip-file PATH] [--manifest-url URL] [--dry-run]

设计要点：
  1. 双源容灾：优先拉取国内镜像（queqiaoaiai.com/downloads/queqiao-workbench-latest.json），
     失败自动降级到 GitHub raw（raw.githubusercontent.com/daifei-0/queqiao-workbench/main/manifest.json），
     全离线时回退本地缓存 workbench/.remote-config.json 或随包 manifest.json。
  2. 全应用覆盖热更新：可替换 lib/ tools/ skills/ locale/ media/ writing-dna/ package.json
     manifest.json 等全部代码，支持后续大改版甚至新增/下线整套子应用。
  3. 用户数据绝对隔离：严格保护 workbench/ image-studio/ drafts/ .git/ _tmp/ dist/ 及
     lib/*.snapshot.json，更新前自动备份，任何步骤异常立即回滚。
"""

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
PLUGIN = os.path.dirname(HERE)
CACHE_PATH = os.path.join(PLUGIN, "workbench", ".remote-config.json")
LOCAL_MANIFEST = os.path.join(PLUGIN, "manifest.json")
PKG_JSON = os.path.join(PLUGIN, "package.json")

MANIFEST_URLS = [
    ("domestic", "https://queqiaoaiai.com/downloads/queqiao-workbench-latest.json"),
    ("github", "https://raw.githubusercontent.com/daifei-0/queqiao-workbench/main/manifest.json"),
]
DEFAULT_DOWNLOAD_URLS = [
    "https://queqiaoaiai.com/downloads/queqiao-workbench-latest.zip",
    "https://github.com/daifei-0/queqiao-workbench/archive/refs/heads/main.zip",
]
BACKUP_DOWNLOAD_URL = "https://queqiaoaiai.com/downloads/queqiao-workbench-latest.zip"
GITHUB_URL = "https://github.com/daifei-0/queqiao-workbench"
UA = "QueqiaoWorkbench/0.2.8 (+https://queqiaoaiai.com)"

# 严禁被热更新覆盖或删除的用户数据/运行态路径
PROTECTED_ROOTS = {
    "workbench", "image-studio", "drafts", ".git", "_tmp", "dist",
    "node_modules", ".env", ".jzl.env", "aws.env", "install-report.md",
}
PROTECTED_LIB_FILES = {
    "db.snapshot.json", "materials.snapshot.json", "xhs-hot.snapshot.json",
    "gzh-hot.snapshot.json", "sports.snapshot.json", "topics.generated.json",
    "vd744-analysis.json", "vd744-index.json", "img-catalog.json",
    "gzh-deep-stats.json", "gzh-rank-summary.json",
}
BACKUP_TARGETS = [
    "lib", "tools", "skills", "locale", "media", "writing-dna",
    "package.json", "manifest.json", "cordis.patch.yml", "install.py",
]


def read_json(path, default=None):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def write_json_atomic(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + f".tmp.{os.getpid()}"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def current_version():
    pkg = read_json(PKG_JSON, {}) or {}
    return str(pkg.get("version") or "0.0.0").strip()


def parse_ver(v):
    nums = [int(x) for x in re.findall(r"\d+", str(v or "0"))]
    while len(nums) < 3:
        nums.append(0)
    return tuple(nums[:4])


def http_get_bytes(url, timeout=10):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def fetch_remote_manifest(custom_url=None, timeout=8):
    candidates = [("custom", custom_url)] if custom_url else list(MANIFEST_URLS)
    errors = []
    for src, url in candidates:
        try:
            raw = http_get_bytes(url, timeout=timeout)
            data = json.loads(raw.decode("utf-8"))
            if isinstance(data, dict) and data.get("version"):
                data["_fetchedAt"] = int(time.time())
                data["_source"] = src
                data["_sourceUrl"] = url
                try:
                    write_json_atomic(CACHE_PATH, data)
                except Exception:
                    pass
                return data, src, errors
            errors.append(f"{src}: invalid manifest payload")
        except Exception as e:
            errors.append(f"{src}: {e}")
    cached = read_json(CACHE_PATH)
    if isinstance(cached, dict) and cached.get("version"):
        return cached, "cache", errors
    local = read_json(LOCAL_MANIFEST, {}) or {}
    return local, "local", errors


def default_features():
    local = read_json(LOCAL_MANIFEST, {}) or {}
    return local.get("features") or {
        "apps": {"gzh": True, "image": True},
        "modules": {},
        "capabilities": {"aiSellingPoints": True, "redfoxSource": True},
        "notice": None,
    }


def cmd_check(args):
    cur = current_version()
    manifest, src, errors = fetch_remote_manifest(args.manifest_url, timeout=args.timeout)
    latest = str(manifest.get("version") or cur).strip()
    has_update = parse_ver(latest) > parse_ver(cur)
    features = manifest.get("features") if isinstance(manifest.get("features"), dict) else default_features()
    return {
        "ok": True,
        "currentVersion": cur,
        "latestVersion": latest,
        "hasUpdate": has_update,
        "releasedAt": manifest.get("releasedAt") or "",
        "changelog": manifest.get("changelog") or [],
        "source": src,
        "sourceErrors": errors[:3],
        "downloadUrls": manifest.get("downloadUrls") or DEFAULT_DOWNLOAD_URLS,
        "backupDownloadUrl": manifest.get("backupDownloadUrl") or BACKUP_DOWNLOAD_URL,
        "githubUrl": manifest.get("githubUrl") or GITHUB_URL,
        "features": features,
        "notice": features.get("notice") if isinstance(features, dict) else None,
    }


def _sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest().lower()


def _detect_strip_prefix(names):
    top = set()
    for n in names:
        p = n.replace("\\", "/").lstrip("/")
        if not p or p.endswith("/"):
            continue
        top.add(p.split("/", 1)[0])
    if len(top) == 1:
        cand = next(iter(top))
        if f"{cand}/package.json" in [x.replace("\\", "/").lstrip("/") for x in names]:
            return cand + "/"
    return ""


def _backup_current(backup_dir):
    os.makedirs(backup_dir, exist_ok=True)
    for rel in BACKUP_TARGETS:
        src = os.path.join(PLUGIN, rel)
        dst = os.path.join(backup_dir, rel)
        if os.path.isdir(src):
            shutil.copytree(src, dst, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        elif os.path.isfile(src):
            shutil.copy2(src, dst)


def _restore_backup(backup_dir):
    for rel in BACKUP_TARGETS:
        src = os.path.join(backup_dir, rel)
        dst = os.path.join(PLUGIN, rel)
        if os.path.isdir(src):
            for dp, _, fns in os.walk(src):
                r = os.path.relpath(dp, src)
                tdir = dst if r == "." else os.path.join(dst, r)
                os.makedirs(tdir, exist_ok=True)
                for fn in fns:
                    shutil.copy2(os.path.join(dp, fn), os.path.join(tdir, fn))
        elif os.path.isfile(src):
            shutil.copy2(src, dst)


def cmd_apply(args):
    cur = current_version()
    manifest, src, _ = fetch_remote_manifest(args.manifest_url, timeout=args.timeout)
    tmp_root = os.path.join(PLUGIN, "_tmp")
    os.makedirs(tmp_root, exist_ok=True)
    zip_path = args.zip_file
    used_url = "local-file" if zip_path else ""
    expected_sha = str(manifest.get("sha256") or "").strip().lower()

    if not zip_path:
        urls = manifest.get("downloadUrls") or DEFAULT_DOWNLOAD_URLS
        dl_errors = []
        zip_path = os.path.join(tmp_root, f"update-{int(time.time())}.zip")
        for u in urls:
            try:
                raw = http_get_bytes(u, timeout=60)
                if len(raw) < 10240:
                    raise RuntimeError(f"download too small ({len(raw)} bytes)")
                with open(zip_path, "wb") as f:
                    f.write(raw)
                used_url = u
                break
            except Exception as e:
                dl_errors.append(f"{u}: {e}")
        if not used_url:
            return {"ok": False, "error": "所有下载源均失败：" + " | ".join(dl_errors)}
        if expected_sha and "queqiao-workbench-latest.zip" in used_url:
            actual = _sha256_file(zip_path)
            if actual != expected_sha:
                return {"ok": False, "error": f"安装包 SHA256 校验失败（期望 {expected_sha[:12]}，实际 {actual[:12]}）"}

    if not os.path.isfile(zip_path):
        return {"ok": False, "error": f"找不到更新包：{zip_path}"}

    with zipfile.ZipFile(zip_path, "r") as zf:
        names = zf.namelist()
        prefix = _detect_strip_prefix(names)
        rel_files = []
        for info in zf.infolist():
            if info.is_dir():
                continue
            norm = info.filename.replace("\\", "/").lstrip("/")
            if prefix and norm.startswith(prefix):
                rel = norm[len(prefix):]
            else:
                rel = norm
            if not rel or ".." in rel.split("/"):
                continue
            top = rel.split("/", 1)[0]
            if top in PROTECTED_ROOTS:
                continue
            if top == "lib" and os.path.basename(rel) in PROTECTED_LIB_FILES:
                continue
            rel_files.append((info, rel))

        rel_set = {r for _, r in rel_files}
        if "package.json" not in rel_set or "lib/index.js" not in rel_set:
            return {"ok": False, "error": "更新包结构校验失败：缺少 package.json 或 lib/index.js"}

        if args.dry_run:
            return {
                "ok": True,
                "dryRun": True,
                "fromVersion": cur,
                "filesCount": len(rel_files),
                "sourceUrl": used_url,
            }

        backup_dir = os.path.join(tmp_root, f"backup-{cur}-{int(time.time())}")
        _backup_current(backup_dir)
        try:
            for info, rel in rel_files:
                dst = os.path.join(PLUGIN, rel.replace("/", os.sep))
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                with zf.open(info, "r") as src_f, open(dst, "wb") as dst_f:
                    shutil.copyfileobj(src_f, dst_f)

            gen_cat = os.path.join(PLUGIN, "tools", "gen-catalog.py")
            if os.path.isfile(gen_cat):
                env = dict(os.environ)
                env["PYTHONIOENCODING"] = "utf-8"
                proc = subprocess.run(
                    [sys.executable, "-X", "utf8", gen_cat],
                    cwd=PLUGIN,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    env=env,
                    timeout=90,
                )
                if proc.returncode != 0:
                    raise RuntimeError("gen-catalog.py failed: " + (proc.stderr or proc.stdout)[-300:])

            new_ver = current_version()
            return {
                "ok": True,
                "updated": True,
                "fromVersion": cur,
                "toVersion": new_ver,
                "sourceUrl": used_url,
                "filesUpdated": len(rel_files),
                "backupDir": os.path.relpath(backup_dir, PLUGIN),
                "restartRequired": True,
            }
        except Exception as e:
            _restore_backup(backup_dir)
            return {
                "ok": False,
                "rolledBack": True,
                "error": f"热更新失败并已自动回滚：{e}",
            }


def main():
    p = argparse.ArgumentParser(description="鹊桥创作工作台全应用热更新工具")
    sub = p.add_subparsers(dest="cmd", required=True)
    p_chk = sub.add_parser("check")
    p_chk.add_argument("--manifest-url", default=None)
    p_chk.add_argument("--timeout", type=int, default=8)

    p_app = sub.add_parser("apply")
    p_app.add_argument("--zip-file", default=None)
    p_app.add_argument("--manifest-url", default=None)
    p_app.add_argument("--timeout", type=int, default=10)
    p_app.add_argument("--dry-run", action="store_true")

    args = p.parse_args()
    res = cmd_check(args) if args.cmd == "check" else cmd_apply(args)
    sys.stdout.write(json.dumps(res, ensure_ascii=False) + "\n")
    return 0 if res.get("ok") else 1


if __name__ == "__main__":
    sys.exit(main())
