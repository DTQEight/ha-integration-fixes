# 美的净水器（ED / Water Drinking Appliance）实体不生成

## 现象

净水器条目能添加、状态是 `loaded`，但实体数恒为 **0**，日志里也没有任何报错。

排查时能看到设备其实已经连通并上报数据：

```
DEBUG (净水机) [midealan.device] Connecting to 192.168.31.66:6444
DEBUG (净水机) [midealan.devices.ed] Received:
  {'_device_type': <DeviceType.ED: 237>, 'model': '6320095K', subtype 709,
   'power': True, 'water_consumption': 7638, 'in_tds': 144, 'out_tds': 43,
   'child_lock': True, 'filter1': 0, 'filter2': 0, 'filter3': 0,
   'life1': 22, 'life2': 27, 'life3': 0}
```

## 根因

`sensor.py` / `switch.py` / `lock.py` 的实体创建都有同一道过滤（以 sensor 为例，第 56 行）：

```python
if (config["type"] != Platform.SENSOR
    or not supports_device(device.model, device.subtype, config)
    or (not config.get("default") and entity_key not in extra_sensors)):
    continue
```

`midea_devices.py` 的 `0xED` 段里，净水器的实体（`in_tds`、`out_tds`、`water_consumption`、
`life1~3`、`power`、`child_lock`）**都没有 `"default": True`**，属于「额外实体」，
必须在条目选项里显式勾选，平台才会创建。

不是版本缺失、不是 IP 问题、不是 token 问题。

## 解决

添加完设备后，进入条目配置：

```
设置 → 设备与服务 → Midea AC LAN（净水机）→ 配置
  sensors : in_tds / out_tds / water_consumption / life1 / life2 / life3
  switches: power / child_lock
```

对应的 OptionsFlow 字段：

```json
{
  "ip_address": "192.168.31.66",
  "refresh_interval": 30,
  "sensors": ["in_tds", "out_tds", "water_consumption", "life1", "life2", "life3"],
  "switches": ["power", "child_lock"]
}
```

## 验证

勾选保存后实体立即生成（示例设备 `210006722454684`）：

| 实体 | 值 | 名称 |
|---|---|---|
| `sensor.*_in_tds` | 144 | 原水 TDS |
| `sensor.*_out_tds` | 43 | 纯水 TDS |
| `sensor.*_water_consumption` | 7638 | 总耗水量 |
| `sensor.*_life1` | 22 | PCB 滤芯剩余寿命 |
| `sensor.*_life2` | 27 | RO 滤芯剩余寿命 |
| `sensor.*_life3` | 0 | 滤芯3剩余寿命 |
| `switch.*_power` | on | 电源开关 |
| `lock.*_child_lock` | locked | 童锁 |

## 备注

- `filter1 / filter2 / filter3` 与 `life1~3` 共用同一属性，勾选后未必单独成实体，属正常。
- 该设备 `model 6320095K / subtype 709` 不在 `doc/ED.md` 已验证列表（`63000622/395` 茶吧机、`703` 软水机）内，
  但基础属性读写正常，可直接用。
