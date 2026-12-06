# 面板接口实测记录

面板是自建改版的 SSPanel 风格，无公开文档。以下内容由页面 JS 与实测逆出，**面板升级后可能失效**。

## 域名

| 域名 | 备注 |
|---|---|
| `w1.xmoney.top` | 主入口，直连可用（实测 4G/家宽均可达） |
| `cdn.xmoney.top` | 备用，走 Cloudflare |
| `v2free.net` / `www.v2free.net` | 走 Cloudflare，与上面共享账号库 |

某个域名登录报异常时先换域名，账号数据是同一套。

## 登录

```
POST {host}/auth/login
Content-Type: application/x-www-form-urlencoded; charset=UTF-8
X-Requested-With: XMLHttpRequest
Referer: {host}/auth/login

email=<账号>&passwd=<密码>&agree=1&code=&remember_me=1
```

**字段名全小写。** 传 `Email` / `Password` 时面板**不报错**，只在返回体里写「邮箱不存在」——
这是最容易误判成"账号没注册"的地方。

返回：

| 情况 | 响应 |
|---|---|
| 成功 | `{"ret":1,"msg":"登录成功"}`，同时 Set-Cookie；部分版本直接 302 到 `/user` |
| 失败 | `{"ret":0,"msg":"邮箱不存在"}` / `{"ret":0,"msg":"密码错误"}` 等 |

注意 302：跟随重定向会把 `/user` 的 HTML 当 JSON 解析而报 `JSONDecodeError`。
判断会话是否有效更可靠的做法是 GET `/user` 看页面里有没有 `/link/`。

## 注册相关字段

`POST {host}/auth/send`，参数 `email=<完整邮箱>`：

- 未注册 → 发验证码邮件
- 已注册 → `{"ret":0,"msg":"此邮箱已经注册"}`

注册页 `/auth/register` 需要：邮箱账号 + 邮箱域名后缀（下拉，含 qq.com/163.com/gmail.com 等）、
密码、邮箱验证码、邀请码。

## 用户中心

```
GET {host}/user          （需要登录 Cookie）
```

页面里可提取：

| 内容 | 提取方式 |
|---|---|
| 订阅 token | 正则 `/link/([A-Za-z0-9]+)`，取出现次数最多的 |
| 剩余流量 | `主套餐剩余:[VIP2] 43.07GB` |
| 账号等级 | `帐号等级:VIP2` |
| 到期时间 | `套餐到期时间 2028-11-30 09:36:03` |
| 下次重置 | `下次重置:2026-12-26` |

页面底部还有一段 `$chatwoot.setCustomAttributes({...})`，里面是结构化的账号信息
（`vip_class`、`node_group`、`traffic`、`plan`、`expire`、`user_id`），比正则更稳，可作为后续优化点。

## 订阅

```
GET {host}/link/{token}?clash={0|2|pro}      （需要登录 Cookie，但 token 本身即可用）
```

| 参数 | 内容 |
|---|---|
| `clash=2` | Clash.Meta 优化版，含 `xhttp-opts`、`anytls`、`hysteria2`，**默认用这个** |
| `clash=0` | 通用版，字段更保守 |
| `clash=pro` | Pro 版，体积更大 |

实测 `clash=2` 体积约 163～166 KB，298 个节点。

token 等同账号凭据：拿到 token 就能在任何地方拉订阅，**不要贴进聊天、不要提交到仓库**。

## 节点命名惯例

- `🇭🇰 香港5-VIP88-0.8倍率` — 地区 + 编号 + 等级 + 计费倍率
- `...-谷歌学术...` — 针对 Google Scholar 优化的线路
- `bt下载-乌克兰-VIP88-0.5倍率` — BT 专用，常规翻墙不要用（另有计费口径）
- `不限流量【不保证可用】日本` — 免费节点，实测基本不可用

倍率数字越小越省流量。脚本默认过滤掉名字带 `BT` / `过期` / `官网` / `剩余流量` 的条目，
过滤词在 `config.yaml` 的 `exclude_keywords` 里可改。

## 风控与 Cookie

- 频繁登录会触发风控，脚本优先复用 `cookies.txt`
- Cookie 失效表现为 `/user` 页面不含 `/link/`，此时删 `cookies.txt` 重新登录即可
- Cookie 文件落在配置目录，**不在技能目录**
