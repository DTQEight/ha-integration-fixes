# 自用 Home Assistant 集成修复

个人在真实环境里踩到、并且验证过修复效果的 HA 相关补丁合集。每条都写清楚**现象 → 根因 → 改了什么**，方便以后对照版本回查。

## 收录内容

| 目录 | 类型 | 内容 |
|---|---|---|
| [`custom_components/china_southern_power_grid_stat`](custom_components/china_southern_power_grid_stat) | 完整集成 | 南方电网电费集成，修复新版 HA 打开「配置」时的 `OptionsFlow` 崩溃 |
| [`patches/midea_ac_lan`](patches/midea_ac_lan) | 补丁 | 美的空调（Midea AC LAN）局域网发现地址被路由器改写成网关，导致添加设备失败 |
| [`docs/midea-ed-extra-entities.md`](docs/midea-ed-extra-entities.md) | 配置说明 | 美的净水器（ED）实体恒为 0：属「额外实体」，必须在条目配置里勾选 sensor / switch |
| [`docs/postmortem-2026-12-05-midea.md`](docs/postmortem-2026-12-05-midea.md) | 排查记录 | 美的设备集体离线 → DHCP 换 IP → ARP 补丁 → 净水器实体缺失的完整复盘与 7 条经验 |
| [`docs/ui-readability.md`](docs/ui-readability.md) | 前端修复 | 深色主题下配置流程输入框「白底浅字」、卡片 8~10px 小字过暗：`readability.js` 运行时对比度兜底 + 字号色板调整 |
| [`docs/bemfa-cloud-sync.md`](docs/bemfa-cloud-sync.md) | 配置说明 | HA 设备同步到巴法云（Bemfa Cloud），再由米家/小爱同学语音控制 |
| [`dashboards/csg-dashboard.yaml`](dashboards/csg-dashboard.yaml) | 仪表盘 | 用电仪表盘，纯内置卡片，无前端依赖 |
| [`custom_components/map_tiles`](custom_components/map_tiles) | 完整集成 | HA 2026.11 地图底图空白：服务端代理 OSM 瓦片超时，改为走本地 HTTP 代理 |
| [`patches/map_tiles`](patches/map_tiles) | 补丁 | 上述 map_tiles 的两行 diff，便于 HA 升级后重新套用 |
| [`dashboards/sixty-hub`](dashboards/sixty-hub) | 仪表盘 + 脚本 | 60s 全部接口接入 HA：本地容器 + `sixy.py` 聚合 + 8 个 `command_line` 传感器 + 自绘卡片 |
| [`dashboards/floor3d`](dashboards/floor3d) | 前端卡片 | 纯 Three.js 自绘 3D 户型卡片，玻璃墙、家具、自动取景、自由缩放 |
| [`config`](config) | 完整配置快照 | 当前 HA 全部功能：configuration / automations / scripts / scenes / www / blueprints / 仪表盘 / 6 个自定义集成 |
| [`deploy/docker-compose.yml`](deploy/docker-compose.yml) | 部署 | HA（host 网络）+ 60s（4399）的容器编排模板 |

安装方式：完整集成直接复制 `custom_components/<集成>` 到 HA 的 `config/custom_components/`；补丁按各自目录里的说明应用；需要整套复刻时直接用 `config/`。

---

## 1. 南方电网电费集成

基于 [CubicPill/china_southern_power_grid_stat](https://github.com/CubicPill/china_southern_power_grid_stat) 的 fork，改动只有一处兼容性修复：

- 新版 Home Assistant 中 `OptionsFlow.config_entry` 变成只读属性，原代码 `self.config_entry = config_entry` 会抛
  `AttributeError: property 'config_entry' of 'CSGOptionsFlowHandler' object has no setter`，
  导致点「配置」直接报错。改为私有字段 + 只读属性。

复制安装：

```bash
cp -r custom_components/china_southern_power_grid_stat /path/to/config/custom_components/
```

### 附带的仪表盘

`dashboards/csg-dashboard.yaml` 是一套现成的「用电」仪表盘，用 HA 内置卡片（tile / sections / history-graph / markdown）搭成，不依赖任何 HACS 前端组件：

- 渐变头部：余额、欠费、本月用电与电费
- 本月：本月用电/电费、昨日用电、最近日用电/电费
- 阶梯电量：当前档位、剩余电量、电价
- 月度与年度对比：上月、今年、去年
- 近 7 天用电趋势图

启用方法：

1. 把 `csg-dashboard.yaml` 放到 HA 配置目录（与 `configuration.yaml` 同级）
2. 在 `configuration.yaml` 追加：

```yaml
lovelace:
  mode: storage
  dashboards:
    csg-power:
      mode: yaml
      title: 用电
      icon: mdi:lightning-bolt
      show_in_sidebar: true
      require_admin: false
      filename: csg-dashboard.yaml
```

3. 重启 HA，访问 `/csg-power`

> 实体 ID 形如 `sensor.csgaccount_<账号>_<缴费号>_balance`，请把文件里的 `csgaccount` 前缀替换成你自己的。想让 HA 首页直接显示这个仪表盘：左下角头像 → 仪表盘 → 默认仪表盘 → 选「用电」。

## 支持功能

- ✅支持南方电网覆盖范围内的电费数据查询（广东、广西、云南、贵州、海南）
- ✅支持使用手机号、短信验证码和密码（可选）登录，支持南网在线APP、微信、支付宝扫码登录
- ✅支持多个南网账户（每个账户一个集成），支持单个账户下的多个缴费号
- ✅数据自动抓取和更新（默认间隔4小时，可配置）
- ✅全程GUI配置，无需编辑yaml进行配置（暂不支持yaml配置）

可接入如下数据：

- 当前余额和欠费
- 当前阶梯电量数据（档位、阶梯剩余电量、阶梯电价）
- 昨日用电量
- 最新一日用电量、电费（取有数据的最近一日）
- 本年度总用电量、总电费（非实时，更新到上个月）
- 本年度每月用电量、电费（非实时，更新到上个月）
- 上年度总用电量、总电费
- 上年度每月用电量、电费
- 当月累计用电量、电费（非实时，有2天左右的延迟）
- 当月每日用电量、电费（非实时，有2天左右的延迟）
- 上月累计用电量、电费
- 上月每日用电量、电费

❌**不支持**阶梯电费设置（仅能获取当前所在阶梯）、峰谷电价设置和电费计算（本插件只进行数据抓取和转换，不进行任何计算），
暂时也没有支持计划（南网暂时没有统一的API），如有需求，建议单独创建对应的电价实体。

❌因为南网登录API调整，不再支持登录态失效之后自动重新登录，需要手动重新登录。
## 使用方法

使用[HACS](https://hacs.xyz/)添加本仓库（自定义仓库），或直接复制 `custom_components/china_southern_power_grid_stat` 到 HA 的配置目录。

注意：本集成需求`Home Assistant`最低版本为`2022.11`。

### 配置界面

支持的登录方式

<img src="https://raw.githubusercontent.com/CubicPill/china_southern_power_grid_stat/master/img/setup_login.png" alt="" style="width: 400px;">

配置界面

<img src="https://raw.githubusercontent.com/CubicPill/china_southern_power_grid_stat/master/img/setup_add_account.png" alt="" style="width: 400px;">

添加缴费号

<img src="https://raw.githubusercontent.com/CubicPill/china_southern_power_grid_stat/master/img/setup_select_account.png" alt="" style="width: 400px;">

传感器列表
- 余额
- 欠费
- 当前阶梯档位
- 当前阶梯剩余电量
- 当前阶梯电价
- 上月电费
- 上月用电量
- 当月用电量
- 当月电费
- 本年度电费
- 本年度用电量
- 上年度电费
- 上年度用电量
- 最近日用电量
- 最近日电费
- 昨日用电量




传感器额外参数（每月用量、每日用量）

<img src="https://raw.githubusercontent.com/CubicPill/china_southern_power_grid_stat/master/img/sensor_attr.png" alt="" style="width: 400px;">

参数设置

<img src="https://raw.githubusercontent.com/CubicPill/china_southern_power_grid_stat/master/img/setup_params.png" alt="" style="width: 400px;">

### 数据更新策略

由于上月数据和去年数据在生成之后一般不会发生变化，因此对于上月累计用电量、上月每日用电量、上年度累计用电量、上年度每月用电量，数据更新间隔将会与一般更新间隔有所不同。
具体更新策略如下：

对于上月数据，在每月前3天（1~3日）将会跟随一般更新间隔更新（默认为4小时），其余时间将会停止更新，但数据依然可用。

对于去年数据，在每年一月的前7天（1月1日~1月7日）将会每天更新（在每天第一次触发更新时更新），其余时间将会停止更新，但数据依然可用。

如果需要强制刷新数据，重载集成即可。

## 一些技术细节

### 登录接口加密原理

登录接口的请求数据和返回数据都经过加密，其中请求数据经过两层加密：整个请求数据的`AES`加密和密码字段的`RSA`
公钥加密（密钥、公钥具体值见代码）。

加密前的请求数据结构如下：

```json5
{
  "areaCode": "xxx",
  "acctId": "xxx",
  "logonChan": "xxx",
  "credType": "xxx",
  "credentials": "xxx"  // <- encrypted with RSA
}
```

返回数据同样经过`AES`加密，密钥与请求数据相同。但返回值其中暂时不包含有用信息，验证状态码正常后可以直接忽略内容。

### Web端接口和App端接口

对于南网API相关信息的提取主要通过Web端的抓包和JS代码获取。
之后因为登录态有效期问题，对App端抓包进行比对后切换到App端API。
经过验证，Web端（网上营业厅）和App端（南网在线）的API接口基本相同，差别主要在于：

|              | Web                        | App                     |
|--------------|----------------------------|-------------------------|
| API路径        | ucs/ma/wt/                 | ucs/ma/zt/              |
| 支持登录方式       | 手机号+验证码（+密码），南网在线/微信/支付宝扫码 | 手机号+验证码（+密码），微信/支付宝跳转登录 |
| token有效期     | 几小时（有待进一步确认）               | 较长（有待进一步确认）                      |
| Cookies      | token包含在cookies中           | 无cookies                |
| 敏感信息（姓名、地址等） | 部分信息用“*”隐去                 | 有明文全文                   |

另外在HTTP请求头上有细微的差别（如：UA），但实际上对于请求的返回结果没有影响。

### API 实现库

本项目代码中的[`csg_client/__init__.py`](https://github.com/CubicPill/china_southern_power_grid_stat/blob/master/custom_components/china_southern_power_grid_stat/csg_client/__init__.py)
是对南网在线 App API 的实现，可以独立于此项目单独使用。
详细使用方法见`csg_client_demo.py`

## 2. 美的空调局域网发现地址修复

**现象**：集成能发现设备、云端登录也成功、token/key 正常返回，但添加时报 `Preset account login failed!`。

**根因**：部分路由器会中继/NAT 美的设备的 UDP 广播，导致发现的地址变成网关地址：

```
Cloud login success, account 17817******
Token and key for device 210006722454675 returned by cloud
connect device 210006722454675(192.168.31.1:6444) using method 1 token/key failed
connect device 210006722454675(192.168.31.1:6444) using method 2 token/key failed
```

`192.168.31.1` 是路由器，不是空调，所以连接必然失败；失败后插件回退到内置的共享账号（预置账号）取 token，而预置账号早已失效，于是报出上面那句误导性的错误。

**修复**：发现完成后按 MAC 从 `/proc/net/arp` 反查真实 IP，替换被改写过的地址。补丁见 [`patches/midea_ac_lan/discovery_arp_fix.patch`](patches/midea_ac_lan/discovery_arp_fix.patch)，应用说明见[该目录文档](patches/midea_ac_lan)。

## 3. HA 设备同步到巴法云（小爱同学语音控制）

把 HA 里的美的空调、抽油烟机等实体推到巴法云，再由米家绑定巴法、小爱语音控制。用的是官方自定义集成 **Bemfa Cloud**（`bemfa/bemfa_cloud_ha`，domain `bemfa_cloud`，方向 HA → 巴法云）。

前提是先搞清方向：`behome` 是巴法云 → HA，`bemfa_cloud` 才是 HA → 巴法云，两者可共存且不会回环。

完整步骤、topic 生成规则、重复设备迁移和限制说明见 [`docs/bemfa-cloud-sync.md`](docs/bemfa-cloud-sync.md)。

## 4. HA 2026.11 地图底图空白

**现象**：地图页只有「家」图钉和米色底色，没有街道、海岸线、地名；浏览器控制台报
`net::ERR_ABORTED /api/map_tiles/tilejson.json`。

**根因**：HA 2026.11 改为**服务端代理** OSM 矢量瓦片，上游是 `vector.openstreetmap.org`。
该域名在部分网络直连超时，`UPSTREAM_TIMEOUT = 10s` 后接口返回 502，前端拿不到 TileJSON 就不会请求任何瓦片。

**修复**：覆盖内置 `map_tiles`，在拉取上游时加 `proxy=` 参数（两行改动）。

```bash
cp -r custom_components/map_tiles /path/to/config/custom_components/
```

组件里 `MAP_TILES_PROXY` 默认 `http://192.168.31.1:7890`，换成自己的代理；diff 见 [`patches/map_tiles`](patches/map_tiles)。

修复前后：`tilejson.json` 从 `502 / 10.5s` 变成 `200 / 1.8KB / 0.01s`，矢量瓦片 `89KB`、栅格瓦片 `38KB` 均正常返回。

> 地图上只有「家」没有人的轨迹是另一件事：需要在 `person` 上关联带 GPS 的 `device_tracker`（HA 手机 App，定位权限设为“始终允许”）。

## 5. 60s 资讯接入 HA

把 [vikiboss/60s](https://github.com/vikiboss/60s) 全部接口接进 HA：本地容器 `vikiboss/60s`（端口 4399）做数据源，
`sixy.py` 分 8 组聚合，8 个 `command_line` 传感器承载，前端用自绘卡片展示。

企微推送改为**等上游出当天简报再推**，而不是固定 07:30 推昨天的内容：

- `每日简报`（rest）轮询从 6 小时缩到 15 分钟，上游一更新就能感知
- 自动化触发器：`sensor.mei_ri_jian_bao` 状态变化、`news` 属性变化、07:30 兜底
- 两个条件：简报日期 = 今天、**内容指纹**（`日期|首条新闻前 40 字`）与 `input_text.brief_last_fingerprint` 不同
- 推送完成后把指纹写回 `input_text.brief_last_fingerprint`，同时更新 `input_datetime.brief_last_push`

> 为什么不用"当天是否推过"去重：上游会先发布一个日期是今天、正文还是昨天的占位版本（11-18 上午就是这种情况），
> 那种版本一旦推出去就会把"今日已推"的标记用掉，等真正的今日内容到位反而不再推。
> 改成内容指纹后，同一天内容刷新会补推一次。

上游一般凌晨 0~8 点发布；没出之前 07:30 兜底也不会推（日期条件会拦住），所以不会出现"早上收到昨天的简报"。

关键点：

- 单组输出 1.3–10.1KB，避开 HA 状态属性 16KB 上限（此前知乎 48KB 直接被丢弃，页面空白）
- 文件缓存 + 公共 API 兜底 + 失败结果缓存 30 分钟，避免重复打上游
- 仪表盘 `.storage/lovelace_dashboards` 条目必须含 `url_path`，否则启动报 `KeyError: 'url_path'`，整站实体集体 unavailable

文件、部署步骤、分组与刷新频率见 [`dashboards/sixty-hub`](dashboards/sixty-hub)。

## 6. 自绘 3D 户型卡片

纯 Three.js 实现的 3D 户型：玻璃墙体、简化家具、地板分色、阴影、8 角点自动取景、双指/滚轮自由缩放（3.5–45）。

```yaml
type: custom:floor3d-card
height: 560
```

户型与家具数据写在 `floor3d-card.js` 顶部常量（1 单位 ≈ 1 米），不依赖底图。文件与交互说明见 [`dashboards/floor3d`](dashboards/floor3d)。

> 模块 URL 必须带版本号（`?v=5`），否则浏览器 31 天强缓存会让更新看不见；这是本卡片多次「配置错误」的真正原因。

## 7. 完整配置快照

[`config/`](config) 是当前 HA 实例的完整导出，可直接作为复刻起点：

| 内容 | 说明 |
|---|---|
| `configuration.yaml` | 全部集成配置：rest / command_line / template / shell_command / rest_command / frontend / lovelace / http |
| `automations.yaml` | 5 条自动化：小爱控制电视、净水器日报、设备开关通知、滤芯不足提醒、简报更新即推送 |
| `scripts.yaml` / `scenes.yaml` | 脚本与场景 |
| `csg-dashboard.yaml` | 用电仪表盘（旧版 YAML 模式） |
| `scripts/*.py` | `sixy.py` 聚合、`wake_tv.py` 电视唤醒、`wecom_report_trigger.py`、`bemfa_send.py` |
| `www/` | 3D 卡片、60s 卡片、科技感首页卡片（`tech/`） |
| `blueprints/` | 自动化蓝图 |
| `custom_components/` | map_tiles（含代理补丁）、xiaomi_home、midea_ac_lan、china_southern_power_grid_stat、bemfa_cloud、behome |
| `.storage/lovelace*` | 4 个仪表盘与资源清单（含 `url_path`） |

**未包含（有意排除）**：`secrets.yaml`、`.storage/auth*`、`.storage/core.*`、`home-assistant_v2.db*`、日志、`6s_cache`、`tts`、所有 `*.bak*`。

首次部署：

```bash
cp config/secrets.example.yaml config/secrets.yaml   # 填入企微 Webhook
docker compose -f deploy/docker-compose.yml up -d
```

`custom_components/` 内的第三方集成（xiaomi_home、midea_ac_lan 等）属于 HACS 组件，升级请走 HACS，不要直接改这里的副本。

## 8. 科技感首页与主题

- [`config/www/tech/tech-home.js`](config/www/tech/tech-home.js)：`custom:tech-home`，纯原生自绘。深空底 + 网格 + 扫描线 + 玻璃面板，包含电费统计、四个房间（气候/电视/风扇）、净水环形仪表、快捷入口；点击实体弹 more-info，点击芯片直接开关。
- [`config/themes/tech_dark.yaml`](config/themes/tech_dark.yaml)：赛博青暗色主题，通过 `frontend.themes` 加载。主题值必须全部是字符串，写成列表会报 `value should be a string at 'success-color'` 并导致整组主题加载失败。
- 启用方式：个人资料 → 主题 → `tech_dark`（每个浏览器保存一次）。也可调用 `frontend.set_theme` 全局临时生效，但重启后不持久。

设计参考（只借鉴思路，未引入依赖）：Mushroom 的磁贴与芯片、Bubble Card 的玻璃拟态、card-mod 的霓虹描边、ApexCharts 系的等宽数字与深色数据面板。

### 米家设备区块

卡片中部新增 `MI HOME / 米家设备` 网格，数据来自 `xiaomi_home` 集成：

- 11 个磁贴：空调、吸顶灯、电脑插座、小风扇、NAS 插座、摄像机、主卧风扇、小爱音箱、热水器、智能插排、玄关灯
- 开关/灯/风扇类点击即开关；空调、热水器、音箱点击打开 more-info
- 开启态：图标发光 + 青色描边 + 右侧状态点；关闭态统一灰显
- 状态文本按域区分：`ON/OFF`、空调显示模式与当前温度、热水器显示水温、音箱显示播放状态
- 响应式：4 列 → 1100px 以下 3 列 → 760px 以下 2 列

新增设备只需在 `tech-home.js` 顶部的 `MI` 数组追加一项（`kind` 取 `switch` / `light` / `fan` / `climate` / `media_player` / `water_heater`），并把 `extra_module_url` 的 `?v=` 递增。

### 摄像头预览

摄像头本身只接在 go2rtc（`streams.camera1`，小米 `chuangmi.camera.81ac1`，H.265），HA 里没有对应实体，所以先补一个 `generic` 摄像头再在卡片里预览：

- 实体：`camera.camera_01`，`still_image_url` 指向 go2rtc 的 `/api/frame.jpeg?src=camera1`（约 2 fps），`stream_source` 指向 `rtsp://127.0.0.1:8554/camera1`
- 卡片布局：16:9 画面 + HUD（角标、REC、时间/分辨率/编码）+ 右侧状态面板（在线状态、型号、电源与详情按钮）
- 预览用快照轮询而不是直播：H.265 无法在浏览器直接播放，`camera_view: live` 会黑屏；点「详情」进 more-info 再决定是否看流
- 内嵌的是原生 `hui-picture-entity-card`（`camera_view: auto`），由 `window.loadCardHelpers()` 创建，鉴权、快照刷新都交给前端自己处理

> HA 2026.11 的 `generic` 摄像头已不支持 YAML 配置（没有 `async_setup_platform`），只能在 UI 里加配置项。批量/无头部署时可以直接写 `.storage/core.config_entries`：新建一条 `domain: generic`、`version: 2` 的条目，`options` 里放 `stream_source` / `still_image_url` / `name` / `content_type` 与 `advanced`（`framerate`、`verify_ssl` 必填）。改之前先停容器，避免被运行中的实例覆盖。

### 表单输入框看不清

深色主题下，设备命名、集成配置等对话框的输入框会变成白底浅字。原因是这些 `ha-textfield` / `ha-select` 读的是另一组变量，只设 `primary-text-color` 不够。`tech_dark.yaml` 里补齐：

```yaml
input-fill-color: "rgba(148, 163, 184, 0.10)"
input-ink-color: "#e2e8f0"
input-label-ink-color: "#94a3b8"
mdc-text-field-fill-color: "rgba(148, 163, 184, 0.10)"
mdc-text-field-ink-color: "#e2e8f0"
mdc-select-fill-color: "rgba(148, 163, 184, 0.10)"
mdc-select-ink-color: "#e2e8f0"
text-primary-color: "#e2e8f0"
mdc-theme-on-surface: "#e2e8f0"
```

## 9. 反向代理（Cloudflare Tunnel）

公网访问走 Cloudflare Tunnel，不开放路由器端口：`https://ha.example.com` → 本机 `cloudflared`（host 网络）→ `http://127.0.0.1:8123`。

> 下文域名统一用 `example.com` 作示例，部署时替换成自己的域名。

**1. 隧道 ingress**（`cloudflared/config.yml`，本地管理模式）

```yaml
ingress:
  - hostname: ha.example.com
    service: http://127.0.0.1:8123
  - service: http_status:404
```

改完 `docker restart cloudflared`，日志出现 `Registered tunnel connection` 即成功。

当前全部入口（均为 host 网络回环 + Cloudflare 代理）：

| 域名 | 服务 | 本地端口 |
|---|---|---|
| `ha.example.com` | Home Assistant | 8123 |
| `nas.example.com` | UGOS Pro 桌面 | https 9443（`noTLSVerify`） |
| `2bt0.example.com` | 2bt0 资源库 | 8000 |
| `mp.example.com` | MoviePilot | 3000 |
| `115.example.com` | 115transfer | 3698 |
| `log.example.com` | 日志收集 | 5000（待清理旧 AAAA 记录） |
| `jellyfin.example.com` | Jellyfin | 8096 |
| `emby.example.com` | Emby | 18097 |
| `iptv.example.com` | IPTV 源站 | 1905 |
| `iptv-manager.example.com` | IPTV 管理后台 | 8080 |
| `litepan.example.com` | LitePan | 5211 |
| `net.example.com` | Net Dashboard | 18080 |
| `wxchat.example.com` | 微信代理 | 3610 |
| `qb.example.com` | qBittorrent / VueTorrent | 8091 |
| `tr.example.com` | Transmission | 9091 |
| `lucky.example.com` | Lucky 管理端 | 16601 |

未接入：natfrp（7102/6789，FRP 服务端）、MoviePilot API（3001）、Lucky HTTPS（16666）、go2rtc（1984）、OpenClaw（38789）、LinkStar（3333）、60s（4399，HA 已聚合）、RTSP（8554/8555）。

**2. DNS**：用隧道自带的 origin cert 建 CNAME，不必去后台手点

```bash
docker run --rm -u 0 \
  -e TUNNEL_ORIGIN_CERT=/home/nonroot/.cloudflared/cert.pem \
  -v /volume6/docker/cloudflared:/home/nonroot/.cloudflared \
  cloudflare/cloudflared:latest tunnel \
  --config /home/nonroot/.cloudflared/config.yml \
  route dns <tunnel-id> ha.example.com
```

**3. 关键坑：HA 2026.11 的 `http:` 段会被忽略**

`configuration.yaml` 里写 `http: use_x_forwarded_for / trusted_proxies` 后仍然 400，
日志报 `A request from a reverse proxy was received from 127.0.0.1, but your HTTP integration is not set-up for reverse proxies`。

原因是 2026.11 把 http 配置迁移到了 `.storage/http`，文件里带 `"yaml_migration_done": true`，
此后 YAML 段不再生效（新版用 `probatio.Schema` 校验，不报错，静默忽略）。直接改 storage 的 `stable` 节点：

```json
"use_x_forwarded_for": true,
"trusted_proxies": ["127.0.0.1", "::1", "192.168.31.0/24", "172.30.32.0/23"]
```

重启 HA 后 400 消失。`127.0.0.1` 必填——host 网络的 cloudflared 连 `127.0.0.1:8123`，HA 看到的对端就是它。

**4. 注意**

- Cloudflare 免费版请求体上限 100MB，HA 大备份上传会失败，备份走内网。
- 代理生效后 `ip_ban` 看到的是真实客户端 IP（来自 `X-Forwarded-For`），不要再按内网 IP 做白名单。
- 80/443 被 UGOS 系统 nginx 占用且会被系统升级覆盖，不要往那里加站点；内网反代用 Lucky（16601 端口 Web UI，配置为加密 `.lkcf`，只能界面改）。


## 10. 小米 Home 集成 OAuth 回调失败

**现象一**：完成小米账号授权后，浏览器跳回 `http://homeassistant.local:8123/api/webhook/...`，页面显示 `HTTP ERROR 502`，HA 日志里没有任何 webhook 记录。

**现象二**：把 `OAUTH_REDIRECT_URL` 改成内网 IP，小米授权页直接报 `invalid redirect uri`。

**根因**（两层）：

1. `custom_components/xiaomi_home/miot/const.py:142` 把回调写死为 `http://homeassistant.local:8123`，`config_flow.py:306` 用 `vol.In([OAUTH_REDIRECT_URL])` 渲染成单选，所以界面上「选不了」、也不能改。
2. 小米云端对该 `client_id` 校验回调地址，**只认这个值**，换成 IP 立即 `invalid redirect uri`。

所以只能让 `homeassistant.local` 真正可达。而 502 之所以出现，是因为请求根本没到 HA：

- 客户端系统代理（如 Clash `127.0.0.1:7890`）会截走这个域名；Windows 的默认绕过项 `<local>` 只匹配**不含点**的主机名，`homeassistant.local` 含点，照样走代理，代理解析不了就返回 502。
- 同时局域网 mDNS 不工作时，该名字本身也解析不出来。

**修复**（客户端 + HA 各一步）：

```powershell
# 1. 客户端 hosts（管理员）
<HA_IP> homeassistant.local

# 2. 系统代理绕过列表追加
ProxyOverride += ";*.local"
```

```yaml
# 3. HA 内网地址固定为 IP，避免其它集成继续生成 .local 链接
# .storage/core.config → data.internal_url
internal_url: "http://<HA_IP>:8123"
```

验证：`curl http://homeassistant.local:8123/` 返回 200 且耗时很短（说明走直连没走代理）。

**关于手机上添加**：手机改不了 hosts，只能依赖 mDNS（Android 一般可用，iOS 走 Bonjour）。建议先在电脑上把集成配好，手机只做使用方。

## Thank you
- [lyylyylyylyy](https://github.com/lyylyylyylyy): PR [#30](https://github.com/CubicPill/china_southern_power_grid_stat/pull/30) 短信验证码登录支持

感谢[瀚思彼岸](https://bbs.hassbian.com/)论坛以下帖子作者的辛苦付出，排名不分先后

- [不折腾，超简单接入电费数据](https://bbs.hassbian.com/thread-18474-1-1.html)
- [北京电费查询加强版](https://bbs.hassbian.com/thread-13820-1-1.html)
- [电费插件（Node-Red流）-广东南方电网](https://bbs.hassbian.com/thread-17830-1-1.html)
- [【抄作业】电费插件(NR流)-南网](https://bbs.hassbian.com/thread-18122-1-1.html)

自定义集成教程参考：[Building a Home Assistant Custom Component Part 1: Project Structure and Basics](https://aarongodfrey.dev/home%20automation/building_a_home_assistant_custom_component_part_1/)






