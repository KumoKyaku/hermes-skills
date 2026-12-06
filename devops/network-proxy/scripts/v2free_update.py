#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V2free 机场订阅维护脚本。

职责：
  1. 用面板账号登录，拿到会话 Cookie（持久化，避免频繁登录触发风控）
  2. 从用户中心页提取订阅 token，下载 Clash(Meta) 订阅
  3. 可选：通过 mihomo 的 RESTful API 批量测节点延迟，输出推荐列表
  4. 可选：按延迟重排节点，生成精简后的可用配置

只做「读订阅 + 写本地配置」，不执行任何下载来的脚本或程序。

用法见 SKILL.md / README.md。
"""

import argparse
import http.cookiejar
import json
import os
import re
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

# 禁止在技能目录生成 __pycache__（技能目录可能受版本控制，保持干净）
sys.pycache_prefix = os.environ.get("SKILL_PYCACHE_PREFIX") or os.path.join(
    tempfile.gettempdir(), "SkillPyCache"
)

SKILL_NAME = "v2free-proxy"
UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)

# 面板登录接口的坑：字段名是小写 email/passwd，不是 Email/Password。
# 传大写字段面板不会报错，只会回「邮箱不存在」，极易误判为账号未注册。
LOGIN_FIELDS = ("email", "passwd", "agree", "code", "remember_me")


# ---------------------------------------------------------------- 配置

def config_dir() -> str:
    """配置目录：优先环境变量覆盖，否则按 XDG/APPDATA 规范。"""
    override = os.environ.get("V2FREE_PROXY_CONFIG_DIR")
    if override:
        return os.path.abspath(override)
    if os.name == "nt":
        base = os.environ.get("APPDATA") or os.path.expanduser("~")
        return os.path.join(base, "SkillConfig", SKILL_NAME)
    xdg = os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config")
    return os.path.join(xdg, "SkillConfig", SKILL_NAME)


def load_config() -> dict:
    """读取 config.yaml；缺失时给出明确指引而不是 traceback。"""
    import yaml  # 局部导入，:help 等子命令无需依赖

    path = os.path.join(config_dir(), "config.yaml")
    if not os.path.isfile(path):
        example = os.path.join(
            os.path.dirname(os.path.abspath(__file__)), "..", "config.yaml.example"
        )
        sys.exit(
            f"未找到配置文件：{path}\n"
            f"请复制模板后填写账号：\n  copy \"{os.path.normpath(example)}\" \"{path}\""
        )
    with open(path, encoding="utf-8") as fh:
        cfg = yaml.safe_load(fh) or {}

    if not cfg.get("panel_host") or not cfg.get("email") or not cfg.get("password"):
        sys.exit(f"配置不完整：{path} 需要 panel_host / email / password")
    cfg["panel_host"] = cfg["panel_host"].rstrip("/")
    cfg.setdefault("mixed_port", 7890)
    cfg.setdefault("external_controller", "127.0.0.1:9090")
    cfg.setdefault("controller_secret", "")
    cfg.setdefault("exclude_keywords", [])
    cfg.setdefault("include_keywords", [])
    cfg.setdefault("probe", {})
    return cfg


def output_dir(cfg: dict) -> str:
    """订阅输出目录。留空时用 %USERPROFILE%\\OneDrive\\翻墙\\v2free，不硬编码用户名。"""
    explicit = (cfg.get("output_dir") or "").strip()
    if explicit:
        path = os.path.expandvars(os.path.expanduser(explicit))
    else:
        home = os.path.expanduser("~")
        path = os.path.join(home, "OneDrive", "翻墙", "v2free")
    os.makedirs(path, exist_ok=True)
    return path


def detect_mihomo(cfg: dict) -> str:
    """探测 mihomo 可执行文件：配置优先，其次常见目录，最后 PATH。"""
    explicit = (cfg.get("mihomo_path") or "").strip()
    if explicit and os.path.isfile(explicit):
        return explicit
    home = os.path.expanduser("~")
    candidates = [
        os.path.join(home, "OneDrive", "翻墙", "v2rayN-windows-64", "bin", "mihomo",
                     "mihomo.exe" if os.name == "nt" else "mihomo"),
    ]
    for cand in candidates:
        if os.path.isfile(cand):
            return cand
    for base, _dirs, files in os.walk(os.path.join(home, "OneDrive"), topdown=True):
        # 限制搜索深度，避免遍历整个 OneDrive
        if base.count(os.sep) - os.path.join(home, "OneDrive").count(os.sep) > 4:
            continue
        for name in files:
            if name in ("mihomo.exe", "mihomo"):
                return os.path.join(base, name)
    return "mihomo"


# ---------------------------------------------------------------- 面板交互

def new_session() -> tuple:
    """带 Cookie 持久化的会话；Cookie 存在配置目录，避免每次重复登录。"""
    jar_path = os.path.join(config_dir(), "cookies.txt")
    jar = http.cookiejar.MozillaCookieJar(jar_path)
    if os.path.isfile(jar_path):
        try:
            jar.load(ignore_discard=True, ignore_expires=True)
        except Exception:
            pass
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
    opener.addheaders = [("User-Agent", UA)]
    return opener, jar


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """登录接口成功时回 302 到 /user；跟随重定向会把 HTML 当 JSON 解析。"""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def session_valid(cfg: dict, opener) -> bool:
    """用 Cookie 探一次用户中心：页面里出现 /link/ 说明会话还有效。"""
    try:
        with opener.open(cfg["panel_host"] + "/user", timeout=20) as resp:
            return "/link/" in resp.read().decode("utf-8", "replace")
    except Exception:
        return False


def login(cfg: dict, opener, jar) -> None:
    """登录面板。失败直接退出并给出中文原因。"""
    data = urllib.parse.urlencode(
        {
            "email": cfg["email"],
            "passwd": cfg["password"],
            "agree": "1",
            "code": "",
            "remember_me": "1",
        }
    ).encode()
    req = urllib.request.Request(
        cfg["panel_host"] + "/auth/login",
        data=data,
        headers={
            "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
            "X-Requested-With": "XMLHttpRequest",
            "Referer": cfg["panel_host"] + "/auth/login",
        },
    )
    raw = ""
    no_redirect = urllib.request.build_opener(
        urllib.request.HTTPCookieProcessor(jar), _NoRedirect()
    )
    no_redirect.addheaders = [("User-Agent", UA)]
    try:
        with no_redirect.open(req, timeout=30) as resp:
            raw = resp.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as exc:
        # 3xx 表示登录成功后的跳转；把它的响应体读掉即可
        raw = exc.read().decode("utf-8", "replace") if exc.fp else ""

    payload = {}
    if raw.strip().startswith("{"):
        try:
            payload = json.loads(raw)
        except json.JSONDecodeError:
            payload = {}
    if payload.get("ret") not in (1, None):
        sys.exit(f"登录失败：{payload.get('msg')}（检查 config.yaml 的 email/password）")
    if not payload and not session_valid(cfg, opener):
        sys.exit("登录失败：面板未返回可识别的响应，且会话仍无效")
    try:
        jar.save(ignore_discard=True, ignore_expires=True)
    except Exception:
        pass
    print(f"✓ 登录成功：{cfg['email']}")


def ensure_login(cfg: dict, opener, jar) -> None:
    """会话有效就复用，避免反复登录触发风控。"""
    if session_valid(cfg, opener):
        print("✓ 复用已有会话")
        return
    login(cfg, opener, jar)


def fetch_user_page(cfg: dict, opener, jar) -> str:
    """抓用户中心页；会话失效时重新登录一次。"""
    url = cfg["panel_host"] + "/user"
    with opener.open(url, timeout=30) as resp:
        html = resp.read().decode("utf-8", "replace")
    if "/link/" not in html:
        ensure_login(cfg, opener, jar)
        with opener.open(url, timeout=30) as resp:
            html = resp.read().decode("utf-8", "replace")
    return html


def parse_account(html: str) -> dict:
    """从用户中心页抽流量/到期等摘要信息，用于人读的输出。"""
    plain = re.sub(r"<[^>]+>", " ", html)
    plain = re.sub(r"&nbsp;?", " ", plain)
    info = {}
    for key, pattern in (
        ("剩余流量", r"主套餐剩余:\s*(\[[^\]]*\]\s*[\d.]+\s*[A-Za-z]+)"),
        ("今日已用", r"今日已用:\s*(\S+)"),
        ("下次重置", r"下次重置:\s*(\S+)"),
        ("账号等级", r"帐号等级:\s*([^\s|]+)"),
        ("到期时间", r"套餐到期时间\s*(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})"),
    ):
        match = re.search(pattern, plain)
        if match:
            info[key] = match.group(1)
    return info


def find_sub_token(html: str) -> str:
    """从用户中心页提取订阅 token（/link/<token>）。"""
    tokens = re.findall(r"/link/([A-Za-z0-9]+)", html)
    if not tokens:
        sys.exit("未在用户中心页找到订阅链接 /link/<token>，面板结构可能已变更")
    # 取出现次数最多的，避免页面里其他装饰性链接干扰
    return max(set(tokens), key=tokens.count)


def download_subscription(cfg: dict, opener, token: str, clash_mode: str = "2") -> str:
    """下载 Clash 订阅正文。clash=2 是 Clash.Meta 优化版。"""
    url = f"{cfg['panel_host']}/link/{token}?clash={clash_mode}"
    with opener.open(url, timeout=60) as resp:
        body = resp.read().decode("utf-8", "replace")
    if "proxies:" not in body:
        sys.exit(f"订阅内容异常（不含 proxies:），前 200 字符：{body[:200]}")
    return body


# ---------------------------------------------------------------- 节点处理

def load_yaml(text: str) -> dict:
    import yaml
    return yaml.safe_load(text)


def filter_names(names: list, cfg: dict) -> list:
    """按配置的关键词做黑白名单过滤。"""
    exclude = [k.lower() for k in cfg.get("exclude_keywords") or []]
    include = [k.lower() for k in cfg.get("include_keywords") or []]
    result = []
    for name in names:
        low = name.lower()
        if any(k in low for k in exclude):
            continue
        if include and not any(k in low for k in include):
            continue
        result.append(name)
    return result


def controller_get(cfg: dict, path: str) -> dict:
    """访问 mihomo RESTful API。"""
    url = "http://" + cfg["external_controller"] + path
    req = urllib.request.Request(url)
    if cfg.get("controller_secret"):
        req.add_header("Authorization", "Bearer " + cfg["controller_secret"])
    with urllib.request.urlopen(req, timeout=10) as resp:
        return json.loads(resp.read().decode("utf-8", "replace"))


def probe_delays(cfg: dict, names: list) -> dict:
    """并发测延迟。返回 {节点名: 毫秒}，失败为 None。"""
    probe = cfg.get("probe") or {}
    timeout_ms = int(probe.get("timeout_ms") or 3000)
    test_url = probe.get("url") or "http://www.gstatic.com/generate_204"
    concurrency = int(probe.get("concurrency") or 12)

    def one(name: str):
        path = "/proxies/{}/delay?timeout={}&url={}".format(
            urllib.parse.quote(name, safe=""), timeout_ms, urllib.parse.quote(test_url, safe="")
        )
        try:
            data = controller_get(cfg, path)
            return name, data.get("delay")
        except Exception:
            return name, None

    delays = {}
    with ThreadPoolExecutor(max_workers=concurrency) as pool:
        for name, delay in pool.map(one, names):
            delays[name] = delay
    return delays


def sort_proxies_by_delay(doc: dict, delays: dict, keep_top: int) -> dict:
    """按延迟重排节点，但严格保护分流组。

    两条铁律（都是踩过的坑）：
      1. 只重排「节点成员」的位置，组里的 DIRECT / REJECT / 其它组名保持原位不动。
         否则 🧱国内网络 这种分流组的首选会被换成境外节点，GEOIP,CN 的国内流量
         全部走代理，几十 GB 套餐几小时就能耗光。
      2. keep_top 裁剪后，必须把被裁掉的节点从各组里摘掉，否则组引用了不存在的
         节点，mihomo 直接拒绝加载整份配置。
    """
    proxies = doc.get("proxies") or []
    node_names = {p["name"] for p in proxies if p.get("name")}

    def key(item):
        delay = delays.get(item.get("name"))
        return (delay is None, delay if delay is not None else 10 ** 9)

    ordered = sorted(proxies, key=key)
    kept_nodes = None
    if keep_top:
        alive = [p for p in ordered if delays.get(p.get("name")) is not None][:keep_top]
        if alive:
            ordered = alive
            kept_nodes = {p["name"] for p in alive}
    doc["proxies"] = ordered

    good_rank = [p["name"] for p in ordered if delays.get(p.get("name")) is not None]

    for group in doc.get("proxy-groups") or []:
        members = group.get("proxies") or []
        if not members:
            continue

        # 裁剪模式下先摘掉不存在的节点
        if kept_nodes is not None:
            members = [m for m in members if m not in node_names or m in kept_nodes]

        # 只对节点成员换位，非节点成员（DIRECT/REJECT/其它组）原位保留
        pool = [m for m in good_rank if m in set(members)]
        it = iter(pool)
        rebuilt = []
        for member in members:
            if member in node_names:
                try:
                    rebuilt.append(next(it))
                except StopIteration:
                    pass  # 测速失败的节点，直接丢掉
            else:
                rebuilt.append(member)
        group["proxies"] = rebuilt or members
    return doc


# ---------------------------------------------------------------- 命令

def cmd_update(cfg: dict, clash_mode: str) -> None:
    """登录 → 拉订阅 → 写文件。"""
    opener, jar = new_session()
    ensure_login(cfg, opener, jar)
    html = fetch_user_page(cfg, opener, jar)
    info = parse_account(html)
    for key in ("剩余流量", "今日已用", "下次重置", "账号等级", "到期时间"):
        if key in info:
            print(f"  {key}: {info[key]}")

    token = find_sub_token(html)
    body = download_subscription(cfg, opener, token, clash_mode)
    doc = load_yaml(body)
    names = [p.get("name") for p in (doc.get("proxies") or []) if p.get("name")]
    kept = filter_names(names, cfg)

    out = output_dir(cfg)
    stamp = time.strftime("%Y-%m-%d %H:%M:%S")
    raw_path = os.path.join(out, "clash_raw.yaml")
    main_path = os.path.join(out, "clash.yaml")

    # 注入管理接口，probe 子命令要靠它批量测延迟；订阅原文另存一份保持纯净
    usable = body
    if "external-controller" not in body:
        header = "external-controller: {}\n".format(cfg["external_controller"])
        if cfg.get("controller_secret"):
            header += "secret: '{}'\n".format(cfg["controller_secret"])
        usable = header + body

    with open(raw_path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(body)
    with open(main_path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(usable)

    meta = {
        "panel": cfg["panel_host"],
        "email": cfg["email"],
        "token": token,
        "updated_at": stamp,
        "nodes_total": len(names),
        "nodes_after_filter": len(kept),
        "account": info,
    }
    with open(os.path.join(out, "sub_meta.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(meta, fh, ensure_ascii=False, indent=2)

    print(f"✓ 订阅已更新：{main_path}")
    print(f"  节点总数 {len(names)}，过滤后 {len(kept)}，更新于 {stamp}")


def cmd_probe(cfg: dict, apply: bool, keep_top: int) -> None:
    """测延迟 → 输出推荐列表 → 可选重排配置。"""
    out = output_dir(cfg)
    main_path = os.path.join(out, "clash.yaml")
    if not os.path.isfile(main_path):
        sys.exit(f"未找到 {main_path}，请先执行 update")

    with open(main_path, encoding="utf-8") as fh:
        body = fh.read()
    doc = load_yaml(body)
    names = filter_names([p.get("name") for p in (doc.get("proxies") or []) if p.get("name")], cfg)

    try:
        version = controller_get(cfg, "/version")
    except Exception:
        sys.exit(
            "连不上 mihomo 的 RESTful API（{}）。请先启动 mihomo，并确认配置里有 "
            "external-controller".format(cfg["external_controller"])
        )
    print(f"mihomo {version.get('version')}，开始测 {len(names)} 个节点…")

    delays = probe_delays(cfg, names)
    alive = sorted(((d, n) for n, d in delays.items() if d), key=lambda x: x[0])

    print(f"\n可用节点 {len(alive)}/{len(names)}")
    for delay, name in alive[:25]:
        print(f"  {delay:>5} ms  {name}")

    rec_path = os.path.join(out, "recommend.txt")
    with open(rec_path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("# V2free 节点延迟排序（毫秒），由 scripts/v2free_update.py probe 生成\n")
        for delay, name in alive:
            fh.write(f"{delay}\t{name}\n")
    print(f"\n完整排序已写入 {rec_path}")

    if apply:
        if not alive:
            sys.exit("没有可用节点，放弃重排")
        sort_proxies_by_delay(doc, delays, keep_top)
        import yaml
        with open(main_path, "w", encoding="utf-8", newline="\n") as fh:
            yaml.safe_dump(doc, fh, allow_unicode=True, sort_keys=False, width=4096)
        print(f"✓ 已按延迟重排 {main_path}（keep_top={keep_top or '不裁剪'}），重启 mihomo 生效")


def cmd_show(cfg: dict) -> None:
    """只看账号状态，不下载订阅。"""
    opener, jar = new_session()
    ensure_login(cfg, opener, jar)
    info = parse_account(fetch_user_page(cfg, opener, jar))
    for key, value in info.items():
        print(f"{key}: {value}")


def main() -> None:
    parser = argparse.ArgumentParser(description="V2free 机场订阅维护")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_update = sub.add_parser("update", help="登录并拉取最新订阅")
    p_update.add_argument("--clash-mode", default="2", choices=["0", "2", "pro"],
                          help="订阅格式：0=通用 2=Clash.Meta(默认) pro=Pro")

    p_probe = sub.add_parser("probe", help="测节点延迟（需要 mihomo 在跑）")
    p_probe.add_argument("--apply", action="store_true", help="按延迟重排并覆盖 clash.yaml")
    p_probe.add_argument("--keep-top", type=int, default=0, help="只保留最快的 N 个节点")

    sub.add_parser("show", help="查看账号流量与到期时间")

    args = parser.parse_args()
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

    cfg = load_config()
    if args.cmd == "update":
        cmd_update(cfg, args.clash_mode)
    elif args.cmd == "probe":
        cmd_probe(cfg, args.apply, args.keep_top)
    elif args.cmd == "show":
        cmd_show(cfg)


if __name__ == "__main__":
    main()