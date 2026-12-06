# 网盘 / 资源站直链获取（galgame、破解游戏、汉化补丁、存档）

配套 `windows-content-download` 主文。此文件只记站点级事实与坑，通用手法在主文。

## 一句话结论

中文 galgame / 破解游戏圈的资源 99% 挂在网盘或需要登录的积分墙后。**能自动化的只有「站点自己的直链出口」**（Dropbox / pCloud / 自建对象存储 / 平台托管下载）。找资源的正确姿势是：先确认这个站有没有直链出口，没有就换站，不要在百度/夸克分享页上浪费时间。

## 站点性质

| 站点 | 性质 | 可用性 |
|------|------|--------|
| acgmgo.info | WordPress 搬运站，下载按钮走 download-info-page 插件（dlipp） | ✅ AJAX 可拿到 Dropbox 直链 |
| km-acg.com / galgamewebsite.com / touchgal-game.com / kakagal.com / bbftt.github.io | 同一批搬运站/镜像，文案几乎一致 | 链接多为飞猫/蘑菇云中转（要注册）或网盘 |
| vikacg.com（维咔 V 站） | 自建博客，正文写「百度秒链 / Mega」 | ❌ 内容段被「Pay points / Login」遮罩，需注册 + 10 积分，拿不到 |
| moyu.moe（鲲 Galgame 补丁，开源项目 KunMoe/kun-galgame-patch） | 补丁/存档专用站，资源多是「平台托管下载」直链 | ⚠️ NSFW 资源需先点「我已知晓，仍要查看」；部分资源被隐藏后页面显示「资源不存在」 |
| 2dfmax.top | uncen404 的 AI 无码补丁站，`/downloads/<id>` | 补丁为主，无本体 |
| myabandonware.com | 老游戏归档站 | ✅ 有日语 Disc Image + 多语种补丁（简体中文补丁约 6 MB），老 galgame 兜底 |
| 3h3.com（当游网） | 补丁/存档聚合 | ❌ 存档直链（`th1.3h3.com`）早失效，返回的是「文件已失效」HTML 重定向页，不是压缩包 |
| 百度 / 夸克 / 迅雷 / PikPak | 网盘 | ❌ 无客户端/无登录下不了；夸克非会员限速，网页端要扫码 |

## 鲲 Galgame 补丁站（moyu.moe）的接口

列表 API 从 DevTools 的 resource timing 里能看到：

```
GET /api/v1/patch/<galgame_id>/view?content_limit=all
```

- `galgame_id` 是站内游戏编号（缘之空 = 51），不是资源 id
- 未点 NSFW 确认时 `data` 为 null / 返回 405；先点页面上的「我已知晓，仍要查看」再请求
- 资源详情页 `/resource/<id>` 直接打开常报「资源不存在」，但列表页能列出——说明资源被隐藏或仅登录可见，不是路由写错，别反复重试
- 改动过 exe 或版本不同的汉化包，**存档目录名可能与原版不同**（原版 Sphere 系在 `%APPDATA%\Sphere\<game>\save`，全 CG 存档是覆盖 `system.dat`）；先在游戏目录找 `save` 文件夹

## 通用排查顺序（拿不到链接时）

1. 页面里有下载按钮但 `href` 空 → 读 jQuery handler 源码找 AJAX（主文技巧 1）
2. 页面源码里搜 `.zip/.rar/.7z/dropbox/pcloud` 字符串，链接可能是 JS 拼的
3. 用 `performance.getEntriesByType('resource')` 看页面实际请求了哪些 API
4. curl 拿到 `Just a moment...` → 换真实浏览器 + 系统代理
5. 以上都不行 → 这站要登录/付费，换站，不要在同一个站上试第五种办法

## 时间成本红线

找资源超过 3-4 轮工具调用还没拿到直链，就应向用户汇报现状并给出选项（换站/换盘/用户提供账号），而不是继续试接口。这类站点封得很死，边际收益极低。
