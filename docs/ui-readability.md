# 深色主题下的可读性修复（输入框白底浅字 / 小字过暗）

## 现象

1. **配置流程输入框看不见字**
   「添加集成 → Midea AC LAN → 搜索」弹窗里，输入框是**白底**，标签 `IP地址*` 和占位符 `auto`
   却是浅色，几乎不可见。

2. **仪表盘小字发灰**
   `custom:tech-home` 卡片里大量 8~10px 的文字，配 `--muted: #64809f`，
   对比度约 3.4:1，低于 WCAG 4.5:1，中文尤其糊。

## 排查过程（两次失败，记下来避免重复踩）

| 尝试 | 结果 |
|---|---|
| 在主题里补 `mdc-text-field-fill-color / ink-color / label-ink-color` | ❌ 无效 |
| 再补 `wa-input-*` / `wa-form-control-*` / `sl-input-*` 令牌 | ❌ 无效 |

关键观察：输入框下划线是主题主色 `#22d3ee`，说明**主题确实生效**，
但填充色始终是白色 —— 该表单组件把内部结构封在 shadow DOM 里，
不响应这些历史令牌名，且浅色方案下默认填充就是白色。

结论：**靠主题变量无法可靠修复，必须运行时干预。**

## 最终方案

### 1. 主题内补充令牌（对其它表单仍有效）

`themes/tech_dark.yaml` 追加：

```yaml
wa-input-background-color: "rgba(148, 163, 184, 0.10)"
wa-input-color: "#e2e8f0"
wa-input-label-color: "#94a3b8"
wa-input-placeholder-color: "#7f9cbb"
wa-form-control-background-color: "rgba(148, 163, 184, 0.10)"
sl-input-background-color: "rgba(148, 163, 184, 0.10)"
# 其余同理
```

### 2. 运行时对比度兜底：`www/tech/readability.js`

遍历整个页面（**递归进入所有 shadowRoot**），对每个
`input / textarea / select` 计算背景与文字亮度：

```js
亮度 = (0.2126R + 0.7152G + 0.0722B) / 255
浅底(>0.75) 且 浅字(>0.55)  →  判定为不可读
```

命中后强制：

```js
background-color: rgba(148,163,184,.12)
color:            #e2e8f0
caret-color:      #22d3ee
```

同时把 `--mdc-text-field-label-ink-color` 等压成 `#94a3b8`，
并用 `MutationObserver` 监听弹窗创建，**每次打开对话框都会重新检查**。

注册方式（`configuration.yaml`）：

```yaml
frontend:
  extra_module_url:
    - /local/tech/readability.js?v=1
```

> 这是兜底方案：不依赖任何组件内部类名和令牌名，主题或 HA 升级后依然有效。

### 3. 字号与色板

| 文件 | 改动 |
|---|---|
| `www/tech/tech-home.js` | `--muted: #64809f → #94b0cc`；8px→10px、9px→10px、10px→11px（20 处） |
| `www/60s/card.js` | 9px、10px → 11px（7 处） |
| `www/3d/floor3d-card.js` | 无小于 11px 字号，未改 |

`#94b0cc` 在 `#0b1220` 背景上的对比度约 5.6:1。

## 生效方式

- JS/CSS 改动：改 `extra_module_url` 的 `?v=` 版本号后重启 HA，浏览器强制刷新
- 主题改动：调用 `frontend.reload_themes`，无需重启

## 经验

- HA 新版表单组件（Web Awesome / Shoelace 系）不读 MDC 令牌，**别指望主题修好输入框配色**
- 判断「主题是否生效」的技巧：看它有没有染上主题主色，而不是看背景
- 跨 shadow DOM 的可读性问题，用「计算亮度 + 内联样式」比猜变量名可靠
