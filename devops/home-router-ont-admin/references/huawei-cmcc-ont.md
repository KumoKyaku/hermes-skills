# 华为系移动光猫（HSAN / /webcmcc/）细节

## 指纹

- 登录页 `/webcmcc/index.html`，`<title>` 是 `WEB登陆页面`，HTML 头带 `<!-- DTS2017082408289 -->`。
- 404 页响应头 `Server: HSANHomeGateway` → 华为家庭网关固件（HSAN = Huawei Service Access Node 系列）。
- 页面引用 `./script/aes_1.js` → 密码客户端 AES 加密。

## 登录流程（读 index.html 内联 JS 得到）

- 页面加载即调 `init_login()`：`/boaform/web_query_user_show` 把默认用户名填进输入框，`/boaform/web_login_error` 查锁定。
- 提交走 `login()`：
  - 用户名 `useradmin` → 提交到 `/aoaform/web_login_exe.cgi`
  - 其他用户名（含 `user`、`CMCCAdmin`）→ `/boaform/web_login_exe.cgi`
  - 密码字段名 `web_login_password`，值是 `encryted_pwd(密码)` 的 AES 结果，不是明文。
- 三次错误后（第 3 次起）服务端标记 `three_error_login`，页面 `alert("密码错误三次，请一分钟之后重新登录！")` 并 disabled 四个控件；一分钟后再试会自动解除。

## 未授权可读接口（登录前）

统一 POST 到 `<path>.cgi`，body `mode_name=<path>&nonedata=<随机小数>`。

| 接口 | 返回要点 |
|---|---|
| `/boaform/web_query_user_show` | `web_user_name`（普通账号，常见 `user`）、`web_tele_account_name`（超级管理员账号名，常见 `CMCCAdmin`）、`telecomNameModify`/`userNameModify` 是否允许改账号名 |
| `/boaform/web_Capability_show` | `g_areainfo`（省分）、`g_operator`（运营商标识）、`g_lanportnum`、`g_usbportnum`、`g_wlannum`（SSID 数量）、`itms_reg_status`、`g_result`、`ForceRegister` |
| `/boaform/web_login_error` | `result`: `other` = 未锁定；`three_error_login` = 已锁一分钟 |
| `web_reg_info_show` / `web_deviceinfo_show` / `web_sn_show` 等 | 多数固件 404，别一上去就赌接口名 |

`web_Capability_show` 的 `ForceRegister`/`areainfo` 逻辑：某些省分（如浙江）未注册设备的非 `user` 账号会被强制跳注册向导，超密登录进不去属正常现象。

## 接口探测：400 与 404 的语义（省时间的关键）

批量探测：`curl -s -o /dev/null -w "%{http_code}" --max-time 4 "http://192.168.1.1<path>"`（或在页面上下文 fetch）。

| 返回 | 含义 |
|---|---|
| **404** + 响应体带 `Server: HSANHomeGateway` | 路径在固件里真的不存在，跳过 |
| **400** + `Your client has issued a malformed or illegal request` | 路径存在（或受保护），但**没有会话 / 会话已过期** —— 不是"接口被封" |
| 200 + JSON | 可读 |

`user` 会话约 5 分钟无操作自动登出，所以提权链接必须在刚登录的红热状态下打开；未登录时直接 GET 那些 `.gch` 路径一律 400。

已实测 404 的接口名（别再赌，直接跳过）：`device_info_status`、`web_deviceinfo_show`、`formGetDevinfo`、`web_sn_show`、`admin/formDeviceInfo`、`formBackupCfg`、`admin/formBackupCfg`、`formUploadCfg`、`formSetTelnet`、`admin/formTelnet`、`web_telnet_show`、`web_sysinfo_show`、`web_version_show`、`formWlanBasicShow`、`web_dev_info`、`web_logout`、`admin/formLogin`、`web_reg_info_show`、`/webcmcc/reg.html`。

- 未授权**拿不到 SN**：`web_sn_show` 一类全是 404，SN 只能从机身标签或 user 界面的设备信息里拿。
- `/usr=CMCCAdmin&psw=...&cmd=1&telnet.gch` 在无会话下实测 400；本次未能验证成功，**不要把它写成给用户的保底方案**，只能作为"重登后顺手试一次"。

## 超密与型号常识

- 移动通用默认超密 `aDm8H%MdA`；部分批次是 `admin` / `Cmcc10086#`。
- 少数型号超密由 SN 派生（如 h2-3e：SN 第 3~5 位 + `8m%` + SN 末 3 位；SN 形如 `241281-CMSAR72A7PWS` 时算出 `SAR8m%PWS`）。**社区经验，不是所有固件通用，必须实测验证。**
- 开 telnet 的历史 URL：`http://192.168.1.1/usr=CMCCAdmin&psw=aDm8H%25MdA&cmd=1&telnet.gch`（`%25` 是 `%` 的 URL 编码）。前提是超密正确；返回 `TelnetSet Success!` 才算开。

## 回复用户的格式（已验证好用）

一句"我直接登过试了"开头 → 表格给设备实际情况（型号/运营商/账号名/接口实测值）→ 分开讲普通用户密码（标签）与超密（已失效/未失效）→ 三条路用编号列表 → 最后一句问要不要继续（算超密/改设置）。用户要的是结论和可点击的下一步，不是密码学讲座。
