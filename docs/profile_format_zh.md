# 产品 Profile 文件格式

[English](profile_format.md)

本文是 ESP-Weaver 产品 Profile 文件格式（版本 1）的规范说明：文件包含哪些
字段、如何校验、仓库索引如何生成。写 Profile 文件以本文为准。

如何从固件侧写出第一份 Profile，以及集成在运行时如何使用 Profile——
文件从哪些来源加载、设备如何绑定产品、Profile 变更后会发生什么，以及
`devices` / `services` 块完整的实体与属性参考——见集成仓库
[esp_weaver](https://github.com/espressif/esp_weaver) 中的《开发产品
Profile：从固件到 Home Assistant》与《设备 Profile 详细说明》。本仓库
不依赖它们的任何特定版本。
乐鑫自家的 Profile 另遵循
[`vendors/espressif/CONVENTIONS.md`](../vendors/espressif/CONVENTIONS.md)。

## 文件结构

```yaml
version: 1                          # schema 版本，固定为 1
vendor: acme                        # 厂商 id（规则见下）；必填
vendor_label: "Acme"                # 可选，厂商显示名
vendor_labels:                      # 可选，厂商名的多语言译名
  zh-Hans: "Acme"
product: plug                       # 产品 id（规则见下）；必填
product_label: "Acme smart plug"    # 可选，列表中显示的默认名
product_labels:                     # 可选，产品名的多语言译名
  zh-Hans: "Acme 智能插头"
model: "P1"                         # 必填：与设备上报的型号逐字节比对
devices:                            # 产品上报的每个设备类型
  - type: esp.device.switch
    name: "Plug"                    # 可选：只限定同名的那一台设备实例
    entities:
      - platform: switch
        name: "Switch"
        key: switch
        attributes:
          state:
            param: "Power"
            data_type: bool
            properties: [read, write]
services:                           # 服务类型；可选，块结构与 devices 相同
  - type: esp.service.schedule
    entities:
      - platform: none
        name: "Schedules"
        key: schedules
```

## 顶级字段

| 字段 | 必填 | 含义 |
|-------|----------|---------|
| `version` | 是 | Schema 版本，固定为 `1` |
| `vendor` | 是 | 厂商 id：小写字母、数字、`_`、`-`、`.`，以字母或数字开头。在本仓库中必须与文件所在文件夹名一致 |
| `vendor_label` | 否 | 厂商的默认显示名，可用任何语言；没有匹配的译名时显示它 |
| `vendor_labels` | 否 | 厂商显示名的多语言译名，键为 Home Assistant 语言代码 |
| `product` | 是 | 产品 id：规则同 `vendor`。在本仓库中必须与文件名（去掉 `.yaml`）一致 |
| `product_label` | 否 | 列表中显示的默认名，最长 120 字符，可用任何语言 |
| `product_labels` | 否 | 产品名的多语言译名，键为 Home Assistant 语言代码；每个值最长 120 字符 |
| `model` | 是 | 最长 60 字符。产品设备上报的型号，逐字节比对；它跟在列表名字之后（`名字-型号`），也是设备页的型号标识。参考 Profile 写 `"*"`。省略此键或写 `""` 都会被拒绝 |
| `devices` | 否 | 设备类型定义，即节点的 `esp.device.*`；同一 `(type, name)` 不可出现两次 |
| `services` | 否 | 服务类型定义，即节点的 `esp.service.*`；未声明的类型来自集成内置的服务层 |

### id：`vendor` 与 `product`

两者合起来是产品 id `acme/plug`，会存进每个绑定该产品的设备里。由此有三条：

- **发布后永不改 id**——改了对已绑定的设备而言就是另一个产品。显示名
  （label 字段）可以随便改，id 不能。
- **id 不是名字**：写小写、空格换下划线（`Acme Home` → `acme_home`）。
  写成带空格或大写的名字会被校验拒绝并说明改法；名字应该写到
  `vendor_label` / `product_label` 里。
- 集成从不从文件名或文件夹推断 id，文件放在哪里都保持身份；仓库额外要求
  id 与路径一致，只是防写错。

### 显示名：labels

`product_label` / `vendor_label` 是默认名，用厂商自己的语言写即可；没有
匹配的译名时，所有人都看到它。`product_labels` / `vendor_labels` 是额外
的译名。

键必须是 Home Assistant 的语言代码：

| 语言 | 代码 |
|----------|------|
| 英文 | `en` |
| 简体中文 | `zh-Hans` |
| 繁体中文 | `zh-Hant` |
| 日文 | `ja` |
| 德文 | `de` |
| 法文 | `fr` |

写其他键（如 `en-Hans`、`zh_CN`、语言全名）会被校验拒绝：Home Assistant
永远不会上报这种代码，译名写了也永远匹配不上任何用户。地区变体如
`en-GB` 在没有自己的条目时会用主语言（`en`）的译名。

### `model`

固件用 `esp_rmaker_node_add_model` 设置的型号，逐字节比对。它是区分同厂
商两款产品的依据，也是集成在连接设备前用来筛选的字段。乐鑫按设备类型
写的参考 Profile 用 `"*"`，对应固件上报型号为 `*` 的设备；厂商的设备应
列在厂商自己的产品下，不要列到参考 Profile 下。

## device 与 service 块

`devices:` 放节点上报的每个设备类型，`services:` 放服务类型。每块写固件
上报的 `type`（精确匹配）、可选的实例 `name`，以及把 HA 实体映射到设备
参数的 `entities`（`platform`、`key`、`name`、`attributes`）。一份产品
Profile 必须声明节点的每个设备类型；共享的 `esp.service.*` 是例外，由
集成内置的服务层补齐，Profile 自己声明了则以自己的为准。

实体块的细节——25 个平台、`bounds`、`scale`、`map`、`options` 等属性
字段、告警与阈值块——是集成的参考内容，见 esp_weaver 仓库中《设备
Profile 详细说明》的字段参考一节。

## 内容 Hash 与索引

仓库根目录的 `index.json` 列出每个产品的 id、显示名、`model`、路径和
内容 Hash。内容 Hash 只覆盖解析后的 `devices`、`services` 和 `model`：
改动其中任何一个都会改变 Hash，被已绑定设备视为一次 Profile 更新。
注释和四个 label 字段不在 Hash 内，但改 label 会改变索引里记录的显示
信息，所以两类改动后都要重新生成索引。

不要手工编辑 `index.json`。用下面的命令重新生成：

```bash
tools/build_index.sh .          # 生成 index.json
tools/build_index.sh . --validate   # 按 CI 的标准校验全部文件
tools/build_index.sh . --check      # 检查 index.json 是否为最新
```

工具在本仓库内自包含（`tools/profilelib/`，只需要带 PyYAML 和 voluptuous
的 Python），实现与集成相同的 schema 和 Hash，因此工具接受的文件就是
集成能列出和加载的文件。

## 提交

见 README 的 [Submitting](../README.md#submitting) 一节。简而言之：一个
产品一个文件，放在 `vendors/<vendor>/` 下；提 PR 前先跑
`tools/build_index.sh . --validate`，再跑 `tools/build_index.sh .`
把重新生成的 `index.json` 与 YAML 一起提交（GitLab 上同样手动）；
CI 不负责生成，只用 `--check` 检查已提交的索引是否为最新。
