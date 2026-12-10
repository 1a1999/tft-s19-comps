# Cloudflare Pages 上线清单（S19 双端阵容库）

> 目标：把 `tft_site/deploy.zip` 变成一个 `https://你的域名` 的独立网站。
> 站点有两个板块：**金铲铲**（默认首页）和 **云顶之弈**，靠顶部按钮切换。
> 全程约 20 分钟操作 + 等 DNS 生效（通常 1 小时内）。

---

## 第 0 步：准备

- 支付宝/微信（买域名）
- 身份证（域名实名认证，几小时~3 个工作日）
- Cloudflare 账号（邮箱注册即可，免费）

---

## 第 1 步：买域名（10 分钟）

1. 打开腾讯云 `dnspod.cn` 或阿里云 `wanwang.aliyun.com`
2. 搜索候选（带关键词利于收录）：
   - `jcc-comps.com`
   - `tft19.cn`
   - `jinchanchan-comps.com`
   - `s19-comps.com`
3. 下单付款 → 按提示做**实名认证**（上传身份证 + 人脸）
4. ⚠️ 域名持有人姓名，以后若要迁回国内备案必须一致，一开始就填真实信息

价格参考：`.com` 首年 30~80 元、续费 70~90/年；`.top`/`.xyz` 首年十几块。

---

## 第 2 步：把域名接到 Cloudflare（5 分钟）

1. 登录 `dash.cloudflare.com` → **Add a site** → 输入你的域名 → 选 **Free** 计划
2. Cloudflare 扫描完 DNS 后，给你**两个 NS 地址**，形如：
   - `xxx.ns.cloudflare.com`
   - `yyy.ns.cloudflare.com`
   （先复制下来）
3. 回到腾讯云/阿里云 → **域名管理 → DNS 修改（修改 DNS 服务器）** → 选"自定义 DNS" → 填这两个 NS → 保存
4. 等生效：一般 10 分钟~几小时，最长 24 小时
5. Cloudflare 发来 **"Your site is active"** 邮件 = 成功

**常见坑**：不要在有"云解析 DNS"的页面里加记录，一定要改**域名的 NS 服务器**。

---

## 第 3 步：上传站点（5 分钟）

1. Cloudflare 左侧 **Workers & Pages** → **Create** → **Pages** → **Upload assets**
2. 项目名填 `jcc-comps`（随意，英文）
3. 把 `tft_site/deploy.zip` 直接拖进去（或选"选择文件夹"指向 `tft_site/deploy`）
4. 点 **Deploy site**
5. 拿到临时域名 `xxx.pages.dev`，先点开确认页面正常（图、tab、符文都能点）

> `deploy.zip` 内顶层就是 `index.html`，不会多出一层目录，可直接上传。

---

## 第 4 步：绑自定义域名（3 分钟）

1. 进入该项目 → **Custom domains** → **Set up a domain**
2. 输入 `你的域名` → 确认（Cloudflare 自动添加 CNAME）
3. 再添加一次 `www.你的域名`（两个都加，用户带不带 www 都能开）
4. **SSL/TLS** 模式选 **Full**（默认即可，Pages 自带证书）

---

## 第 5 步：自己验证（2 分钟）

- 手机**用流量**（不用 WiFi）打开 `https://你的域名`，看是否秒开
- 微信里发给朋友自己看：是否显示**标题 + 封面图**（og:image 已改成绝对地址，会正常显示）
- 浏览器地址栏有锁图标 = HTTPS 正常

---

## 第 6 步：以后改内容怎么更新

```bash
cd tft_site
python cloud_fetch.py          # 抓云顶最新实排（官方 API，想更新榜单就跑）
python comp_augments.py        # 重算「符文 × 阵容」推荐
python build_site.py           # 重新构建 dist
python deploy_prep.py 你的域名  # 补齐 SEO + 打包 deploy.zip
```

然后 Cloudflare 项目 → **Deployments** → 上传新的 `deploy.zip`。
**域名和链接不会变**，只是内容被替换。

## 两个板块的直链

站点支持用参数直接打开某个板块，方便分别发到不同社群：

| 用途 | 链接 |
|---|---|
| 铲端（默认，发群里用这个） | `https://你的域名/` |
| 云顶（发云顶玩家群 / 贴吧） | `https://你的域名/?end=pc` |

两个板块的分享封面（og 图）是同一张，微信里都会显示标题 + 封面。

---

## 第 7 步：让搜索引擎收录

1. **Google Search Console**（`search.google.com/search-console`）
   - 添加资源 → 选"域名" → 按提示到 Cloudflare DNS 加一条 TXT 记录
   - 提交 `https://你的域名/sitemap.xml`
2. **百度搜索资源平台**（`ziyuan.baidu.com`）
   - 添加站点 → 选 CNAME 验证（到 Cloudflare DNS 加记录）
   - 提交 sitemap
   - ⚠️ 百度对海外节点（Cloudflare）收录较慢，通常 1~4 周才见收录，属正常
3. 日常：站点跟着版本更新（每天刷新脚本），**更新频率本身是加分项**

---

## 需要知道的取舍

- Cloudflare 免费版**没有中国大陆节点**，多数地区 1~2 秒打开，但晚高峰/部分运营商可能变慢
- 若粉丝反馈慢，再走"国内服务器 + ICP 备案"迁回（材料清单可另出）
- 备案期间新域名不能解析访问，所以**先用 Cloudflare 顶着**是稳妥的
