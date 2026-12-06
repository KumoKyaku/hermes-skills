---
name: home-router-ont-admin
description: "Use when 登光猫/路由器后台：账号密码、超密、锁定。"
version: 1.0.0
author: 阿库娅 💧
tags: [router, ont, 光猫, cmcc, huawei, admin, credentials, wifi, bridge]
---

# 家用光猫 / 路由器后台管理

触发："光猫账号密码是什么"、"进不去 192.168.1.1"、"想改 WiFi/桥接/端口映射"、"超级管理员密码"、"后台登录页打不开"。

用户环境：光猫 `http://192.168.1.1`（移动 CMCC，华为 HSAN 系），另有一台 TP-Link 路由器（标称管理地址 `http://192.168.0.1`，但**可能根本不在链路里**）。

**先确认谁在发 IP**：跑 `ipconfig /all` 看「DHCP 服务器」。是 `192.168.1.1` → 电脑直连光猫，DHCP 池 / IP-MAC 绑定 / 防蹭网全在光猫上解决，跟 TP-Link 没关系；是 `192.168.0.1` 才轮到 TP-Link 接手。**别用 `tplogin.cn` 判断路由器在不在线** —— 它解析到 TP-Link 的公网引导站，永远返回 200。

## 铁律

1. **先实测再回答**。不要凭"移动通用默认密码是 aDm8H%MdA"直接回给用户 —— 装机时被改过是常态，用户拿错密码白折腾。打开页面、读接口、试一次，然后带着实测结论回答。
2. **登录失败次数是有限的**。后端计错误次数，华为光猫 3 次错就锁 1 分钟（输入框直接 disabled）。**乱猜密码是本类任务最大的时间浪费** —— 每试一次都先用未授权接口查锁定状态。
3. **密码永远不请用户贴在聊天里**。普通用户密码在机身标签上，用户自己填；可以让用户贴的是 **SN 码/型号/标签照片**。
4. **改配置前先问**。桥接、恢复出厂、端口映射会让用户断网，只回答"密码是什么"时不要顺手改任何设置。

## 流程

### 1. 打开管理页，认厂商

```python
new_tab("http://192.168.1.1/webcmcc/index.html?none=0.1"); wait_for_load()
print(js("document.title"))
print(js("document.documentElement.outerHTML.slice(0,3000)"))
```

判读指纹（比猜型号准）：

| 线索 | 结论 |
|---|---|
| HTML 注释 `DTS2017...`、`init_login()`、路径 `/webcmcc/` | 华为系定制 Web 框架 |
| 路径 `/boaform/`、`/aoaform/` + `Server: HSANHomeGateway` | 华为 HSAN 家庭网关（BOA 嵌入式 web server） |
| 404 页里带 `Server:` 头 | 任何厂商都能这样拿到 server 标识 |

### 2. 未授权接口直接问出账号名和地区（关键一步）

华为 BOA 支持 `POST <path>.cgi`，登录前就能读设备能力。在页面上下文里 fetch（同源，免 cookie 麻烦）：

```python
print(js("""(async () => {
  const out=[];
  for (const p of ["/boaform/web_query_user_show","/boaform/web_Capability_show","/boaform/web_login_error"]) {
    const r = await fetch(p+".cgi",{method:"POST",headers:{"content-type":"application/x-www-form-urlencoded"},body:"mode_name="+p+"&nonedata=0.1"});
    out.push(p+" :: "+ (await r.text()).slice(0,300));
  }
  return out.join("\\n---\\n");
})()"""))
```

拿到什么（字段名跨华为光猫版本稳定）：

- `web_user_name` → 普通用户账号（通常是 `user`，登录页自动填的就是它）
- `web_tele_account_name` → **超级管理员账号名**（通常 `CMCCAdmin`）—— 账号名不用猜了
- `g_areainfo` / `g_operator` → 地区省分 + 运营商（决定默认密码表用哪一列）
- `g_lanportnum` / `g_wlannum` → 端口数、SSID 数量
- `/boaform/web_login_error.cgi` → `three_error_login` = 已锁定，先等一分钟别试

### 3. 试默认密码（一次一个，看弹窗文本）

必须走页面 JS 提交：华为光猫密码是前端 AES 加密的（`aes_1.js` 的 `encryted_pwd()`），**手写 curl 提交明文密码永远失败**。用 `fill_input` + 点提交。

提交前先覆盖 alert 再点（见下方 pitfall），失败文本能直接读出来。

移动/电信/联通常见默认（顺序试，读懂失败信息再决定要不要继续）：

| 运营商 | 账号 | 密码 |
|---|---|---|
| 移动 | `CMCCAdmin` | `aDm8H%MdA` |
| 移动（部分） | `admin` | `Cmcc10086#` |
| 电信 | `telecomadmin` | `nE7jA%5m` 或 `admintelecom` |
| 联通 | `CUAdmin` | `CUAdmin` |
| 普通用户 | `user` / `useradmin` | 机身标签「默认终端配置密码」，一台一个 |

### 4. 超密被改过时，给用户这三条路（别自己乱试）

1. **只需改 WiFi 名/密码、看设备列表** → 普通用户 `user` + 标签密码够用，不需要超密。
2. **要桥接/端口映射** → 需要超密。部分华为网关超密按 **SN 派生**（历史规则：SN 第 3~5 位 + `8m%` + SN 末 3 位），让用户贴 SN 码来算。**注明这是待验证的经验规则，算出来要真登一次才算数**，别当定论。
3. **恢复出厂**（拔光纤 + 捅 Reset 到指示灯全亮三轮）→ 超密回到默认值，但要重新 LOID 注册，操作不当断网，先警告再动手。

其他途径：打 10086 让装维重新下发；华为老型号有 `/usr=CMCCAdmin&psw=<urlencoded超密>&cmd=1&telnet.gch` 开 telnet，但**同样需要正确超密**，不是免密后门 —— 别把它当万能钥匙。

> 别把「发短信 `CZKDMM` 到 10086」当成超密重置 —— 那重置的是**宽带拨号密码**。

### 5. user 与 CMCCAdmin 的能力边界（用户说"登进去了但没这个功能"时先答这个）

`user` 登录后菜单被砍，不是用户操作错、也不是页面没加载全：

| 功能 | user | CMCCAdmin |
|---|---|---|
| 看状态 / 连接设备 / 版本 | ✅ | ✅ |
| 改 WiFi 名 / 密码 / 信道 | ✅ | ✅ |
| **IP-MAC 绑定**（DHCP 静态地址分配 / MAC 地址过滤） | ❌ 菜单里根本没有 | ✅ 「网络 → LAN 侧地址配置」「安全 → MAC 地址过滤」|
| 改 DHCP 地址池 / 桥接 / 端口映射 / 改超密 | ❌ | ✅ |

所以"user 不能绑定 MAC"的唯一解是拿超密（或恢复出厂）。**别在 user 界面里帮用户找隐藏入口**，也别让他怀疑浏览器或缓存。

如果目标只是"这台电脑每次拿到同一个 IP"，有零权限兜底：Windows 静态 IP（高位地址 `.150` / `.200`），流程见技能 `windows-network-diagnostics`。回复里必须写清：静态 IP **不等于** MAC 绑定，防蹭网 / 防 IP 被占用仍然需要超密。

## Pitfalls

- **登录页 alert 会把 CDP 卡死（本类页面高发）**。老式后台用同步 XHR 提交，失败后 `alert()`；alert 阻塞 JS 线程 → 之后每次 `js()` 都 5s 超时，看着像浏览器 daemon 崩了。点击前先 `window.alert=function(m){window.__alerts.push(String(m))}`，读数组拿错误文本。已经卡住时 `Page.handleJavaScriptDialog` 也发不进去，只能 `goto_url` 重导航。
- **登录环节别用 `document.forms[0].onsubmit()` 之类绕路**，页面校验全在 `login()` 里，绕过去等于没提交。老老实实 `fill_input` + `click()`。
- **每次登录尝试都计入锁定计数**。换新 session、换标签页都不清计数 —— 计数在光猫里，跟浏览器无关。
- **`g_operator` 是 CMCC 不等于密码就是移动通用值**：省分固件、装机师傅、ITMS 下发都会改。
- 404 页里的 `Server:` 头是免费指纹，比看登录页样式更快判断厂商。
- 只读接口（`web_query_user_show`、`web_Capability_show`）在锁定期间照样能调，排障时先用它们。
- **`400 Bad Request` 先当成"没登录 / 会话过期"，别当成"接口被封"**。华为 BOA 对需要会话的 `.gch` / `.asp` / `/html/...` 路径，未登录时回 **400**；真正不存在的路径回 **404**（响应体带 `Server:` 头）。`user` 账号约 5 分钟无操作自动登出 —— 用户点你给的提权链接回 400，先让他**重新登录后 15 秒内**立刻再打开一次，仍然是 400 才能下"固件不支持"的结论。
- **别把"保存登录"弹窗当常规步骤**。用户拒绝过一次 vault 保存就别在同一轮再问（工具也会拒绝重复询问）；改走手动步骤：让他自己在已登录的浏览器里点链接，把结果贴回来。

## 支持文件

- `references/huawei-cmcc-ont.md` — 华为 HSAN/移动光猫接口与字段细节（实测响应、锁定语义、登录路径分支、回复格式）
