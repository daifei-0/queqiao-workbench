#!/usr/bin/env python3
"""鹊桥 AI 一键登录与双分组令牌自动绑定助手。

从 stdin 读取 JSON: {"username": "...", "password": "..."}
输出 JSON 到 stdout（绝不打印完整密钥到 stderr，也不把密码写盘）。

双分组策略（已实测验证）：
  1. 生图/视频分组：生图(视频)分组  -> 写入 imageModelKey
  2. 对话/文本分组：国模分组(特价)  -> 写入 textModelKey

对每个目标分组：
  - 先查账号下是否已有该分组的启用令牌（status == 1），有则直接复用（绝不重复创建）；
  - 没有才自动新建一个专用令牌；
  - 通过 POST /api/token/<id>/key 拉取真实未脱敏 48 位 Key（补 sk- 前缀）。
"""
import http.cookiejar
import json
import sys
import urllib.error
import urllib.request

ORIGIN = "https://queqiaoaiai.com"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) QueqiaoWorkbench/0.2.7"
IMAGE_GROUP = "生图(视频)分组"
TEXT_GROUP = "国模分组(特价)"


def make_opener():
    cj = http.cookiejar.CookieJar()
    return urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))


def api_json(opener, method, path, data=None, headers=None, timeout=25):
    url = ORIGIN + path if path.startswith("/") else path
    h = {"User-Agent": UA, "Accept": "application/json"}
    if headers:
        h.update(headers)
    body = None
    if data is not None:
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        h.setdefault("Content-Type", "application/json")
    req = urllib.request.Request(url, data=body, headers=h, method=method)
    try:
        with opener.open(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            try:
                return resp.status, json.loads(raw)
            except Exception:
                return resp.status, {"raw": raw[:300]}
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", errors="replace")
        try:
            return e.code, json.loads(raw)
        except Exception:
            return e.code, {"message": raw[:300]}
    except Exception as e:
        return 0, {"message": str(e)}


def mask_key(k):
    k = str(k or "")
    if len(k) <= 10:
        return k
    return k[:7] + "…" + k[-4:]


def normalize_sk(k):
    k = str(k or "").strip()
    if not k:
        return ""
    return k if k.startswith("sk-") else ("sk-" + k)


def reveal_key(opener, auth_h, token_obj):
    tid = token_obj.get("id")
    if tid is not None:
        st, data = api_json(opener, "POST", f"/api/token/{tid}/key", data={}, headers=auth_h)
        if st == 200 and isinstance(data, dict) and data.get("success"):
            d = data.get("data")
            raw_k = d.get("key") if isinstance(d, dict) else d
            if raw_k and "*" not in str(raw_k):
                return normalize_sk(raw_k)
    k = str(token_obj.get("key") or "")
    if k and "*" not in k and len(k) >= 32:
        return normalize_sk(k)
    return ""


def list_tokens(opener, auth_h):
    st, data = api_json(opener, "GET", "/api/token/?p=0&size=100", headers=auth_h)
    if st != 200 or not isinstance(data, dict) or not data.get("success"):
        msg = data.get("message") if isinstance(data, dict) else str(data)
        raise RuntimeError(f"获取令牌列表失败（HTTP {st}）：{msg}")
    d = data.get("data")
    if isinstance(d, dict):
        return d.get("items") or []
    return d if isinstance(d, list) else []


def ensure_group_token(opener, auth_h, tokens, group_name, default_name):
    enabled = [t for t in tokens if isinstance(t, dict) and t.get("status") == 1]
    hit = next((t for t in enabled if t.get("group") == group_name and t.get("name") == default_name), None)
    if not hit:
        hit = next((t for t in enabled if t.get("group") == group_name), None)
    created = False
    if not hit:
        payload = {
            "name": default_name,
            "group": group_name,
            "remain_quota": 0,
            "unlimited_quota": True,
            "expired_time": -1,
        }
        st, res = api_json(opener, "POST", "/api/token/", data=payload, headers=auth_h)
        if st != 200 or not isinstance(res, dict) or not res.get("success"):
            msg = res.get("message") if isinstance(res, dict) else str(res)
            raise RuntimeError(f"自动创建「{group_name}」令牌失败：{msg}")
        created = True
        tokens = list_tokens(opener, auth_h)
        enabled = [t for t in tokens if isinstance(t, dict) and t.get("status") == 1]
        hit = next((t for t in enabled if t.get("group") == group_name and t.get("name") == default_name), None) \
            or next((t for t in enabled if t.get("group") == group_name), None)
    if not hit:
        raise RuntimeError(f"未找到或未能创建「{group_name}」可用令牌")
    full_key = reveal_key(opener, auth_h, hit)
    if not full_key:
        raise RuntimeError(f"未能获取「{group_name}」完整密钥（令牌 ID={hit.get('id')}）")
    return {
        "key": full_key,
        "masked": mask_key(full_key),
        "group": group_name,
        "name": hit.get("name") or default_name,
        "created": created,
    }, tokens


def main():
    raw_in = sys.stdin.read()
    try:
        req_data = json.loads(raw_in or "{}")
    except Exception:
        print(json.dumps({"ok": False, "code": "bad_input", "error": "输入格式错误"}, ensure_ascii=False))
        return 1

    username = str(req_data.get("username") or "").strip()
    password = str(req_data.get("password") or "")
    if not username or not password:
        print(json.dumps({"ok": False, "code": "bad_input", "error": "请输入鹊桥账号和密码"}, ensure_ascii=False))
        return 1

    opener = make_opener()
    st, login_data = api_json(opener, "POST", "/api/user/login", data={"username": username, "password": password})
    if st == 0:
        print(json.dumps({"ok": False, "code": "network", "error": "无法连接鹊桥服务器：" + str(login_data.get("message") or "")}, ensure_ascii=False))
        return 1
    if st in (403, 429):
        print(json.dumps({"ok": False, "code": "rate_limited", "httpStatus": st, "error": str(login_data.get("message") or "请求过于频繁")}, ensure_ascii=False))
        return 1
    if st != 200 or not isinstance(login_data, dict) or not login_data.get("success"):
        msg = (login_data.get("message") if isinstance(login_data, dict) else "") or "账号或密码错误"
        print(json.dumps({"ok": False, "code": "auth_failed", "httpStatus": st, "error": msg}, ensure_ascii=False))
        return 1

    d = login_data.get("data") or {}
    access_token = str(d.get("access_token") or d.get("token") or "")
    user_obj = d.get("user") if isinstance(d.get("user"), dict) else d
    user_id = str(user_obj.get("id") or "")
    display_user = str(user_obj.get("username") or username)

    if not access_token:
        print(json.dumps({"ok": False, "code": "server_error", "error": "登录成功但未返回访问凭证"}, ensure_ascii=False))
        return 1

    auth_h = {"Authorization": "Bearer " + access_token}
    if user_id:
        auth_h["New-Api-User"] = user_id

    try:
        tokens = list_tokens(opener, auth_h)
        img_info, tokens = ensure_group_token(opener, auth_h, tokens, IMAGE_GROUP, "鹊桥创作工作台-生图")
        txt_info, tokens = ensure_group_token(opener, auth_h, tokens, TEXT_GROUP, "鹊桥创作工作台-对话")
    except Exception as e:
        print(json.dumps({"ok": False, "code": "token_error", "error": str(e)}, ensure_ascii=False))
        return 1

    print(json.dumps({
        "ok": True,
        "username": display_user,
        "imageKey": img_info["key"],
        "imageMasked": img_info["masked"],
        "imageGroup": img_info["group"],
        "imageCreated": img_info["created"],
        "textKey": txt_info["key"],
        "textMasked": txt_info["masked"],
        "textGroup": txt_info["group"],
        "textCreated": txt_info["created"],
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
