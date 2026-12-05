# 排查记录：美的设备集体不可用 + 净水器实体缺失（2026-12-05）

一次完整的「设备离线 → IP 漂移 → 补丁 → 实体为 0」排查。记下结论和踩坑，
下次遇到同类问题可以直接跳到对应小节。

## 环境

- HA（Docker，`network_mode: host`）跑在绿联 NAS，`192.168.31.52:8123`
- 主路由小米（含 IoT 广播中继），另有 TP-Link 易展 AP
- `midea_ac_lan`（wuwentao fork）5 台设备：3 台空调 + 抽油烟机 + 净水器
- 语音链路：小爱 → 巴法云 → HA，反过来 HA → 巴法云 → 米家
- 电视走 ADB（`shell_command` + `wake_tv.py`），企业微信推送走 `rest_command`

## 时间线

1. 夜里 00:26 全屋断电/路由重启，HA 起来后 5 台美的设备全部 `unavailable`，日志刷 5340 条
   `Unable to connect`。
2. 排查发现设备其实在线，只是 **DHCP 全部换了 IP**（`.65→.66`、`.174→.175`、`.180→.181`、
   `.183→.184`、`.210→.211`，整体 +1）。
3. 在路由器补了静态绑定（绑的是新 IP），但集成里存的还是旧 IP。
4. 应用 `patches/midea_ac_lan/discovery_arp_fix.patch`（修复发现地址被改写成网关）。
5. 净水器条目能加、但实体恒为 0，最终定位到「额外实体需要手动勾选」。

## 经验 1：设备集体离线，先怀疑 DHCP 换 IP，不要急着删条目

```bash
# 全段扫美的本地端口
for i in $(seq 1 254); do timeout 0.15 bash -c "echo > /dev/tcp/192.168.31.$i/6444" 2>/dev/null && echo "192.168.31.$i:6444"; done
```

`core.config_entries` 里保存的是旧的 `ip_address`，设备换 IP 后必然连不上。
静态绑定要在设备**已经拿到新地址之后**绑，旧绑定不会自动迁移。

## 经验 2：备份目录绝对不能放在 `custom_components/` 下面

`custom_components/midea_ac_lan.bak.20261205` 会被 HA 当成第二个集成加载，报：

```
Setup failed for custom integration 'midea_ac_lan':
Unable to import component: No module named 'custom_components.midea_ac_lan.bak'
```

**整个 midea_ac_lan 直接挂掉**，表现为 config flow 报 `Invalid handler specified`。
备份请放到 `/config/backup/` 这类不会被扫描的目录。

## 经验 3：「发现列表为空」≠ 广播不通

`config_flow.py` 里有：

```python
def _already_configured(self, device_id, ip_address) -> bool:
    for entry in self._async_current_entries():
        if str(device_id) == str(entry.data.get(CONF_DEVICE_ID)) \
           or ip_address == entry.data.get(CONF_IP_ADDRESS):
            return True
```

已配置的设备会被过滤掉。用 API 调试发现流程时，如果设备都已添加，列表当然是空的——
不要据此判断广播或网络有问题。用「容器内直连 6444」验证网络才是可靠的：

```bash
docker cp t_conn.py homeassistant:/tmp/ && docker exec homeassistant python /tmp/t_conn.py
```

## 经验 4：实体为 0，先查平台过滤，再怀疑版本

净水器案例的结论是：`midea_devices.py` 里这些实体没有 `"default": True`，
属于 extra entities，必须在条目「配置」里勾选。详见
[`midea-ed-extra-entities.md`](midea-ed-extra-entities.md)。

降级/换版本不会解决这类问题——先读懂过滤条件，再动手。

## 经验 5：用 REST API 调 HA 写中文，必须用 UTF-8 字节体

```powershell
$body = [Text.Encoding]::UTF8.GetBytes('{"name":"净水机"}')
Invoke-RestMethod -Uri "$base/api/config/config_entries/flow/$flow" -Method Post `
  -Headers $h -ContentType "application/json; charset=utf-8" -Body $body
```

直接传字符串会按本地代码页发送，写进配置的标题变成 `???`，企业微信推送里的中文也变问号。

## 经验 6：`rest_command` 调企业微信，失败不会进日志

企业微信 webhook 出错时仍返回 **HTTP 200**，错误在响应体的 `errcode`（`93000` hook 无效、
`45009` 超频）。`rest_command` 只看 HTTP 状态，所以失败是完全静默的。

排查推送问题时要单独验证通道，而不是只看自动化有没有触发：

```bash
curl -s -X POST "https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=xxx" \
  -H "Content-Type: application/json" \
  -d '{"msgtype":"text","text":{"content":"通道测试"}}'
```

## 经验 7：ADB 设备没有状态实体，就得自己造一个

电视由 `shell_command.tv_wake / tv_sleep` 驱动，HA 里原本没有任何电视实体，
所以「设备开关通知」永远收不到它。补一个 `command_line` 开关即可：

```yaml
command_line:
  - switch:
      name: "创维电视"
      unique_id: chuang_wei_dian_shi
      command_on: "python /config/scripts/wake_tv.py wake"
      command_off: "python /config/scripts/wake_tv.py sleep"
      command_state: "python /config/scripts/wake_tv.py state"
      value_template: "{{ value == 'AWAKE' }}"
      command_timeout: 30
```

## 总结

| 现象 | 真正原因 | 别做的事 |
|---|---|---|
| 设备全部 unavailable | DHCP 换 IP | 别删条目重建 |
| config flow 报 Invalid handler | 备份目录被当成集成 | 备份别放 `custom_components/` |
| 发现列表为空 | 设备已配置被过滤 | 别据此判断广播不通 |
| 净水器 0 实体 | extra entities 未勾选 | 别急着降级或换 fork |
| 中文变 `???` | API 请求编码 | 别用字符串 body |
| 推送没到但日志干净 | webhook 返回 200 + errcode | 别只看自动化触发 |
