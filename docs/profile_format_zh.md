# 产品 Profile 文件格式

[English](profile_format.md)

本文是 ESP-Weaver 产品 Profile 文件格式（版本 1）的规范说明：文件包含哪些字段、如何校验、仓库索引如何生成。编写 profile（即界面中的「产品配置文件」）时以本文为准。

如何从固件侧编写第一份 profile，以及集成在运行时如何使用 profile——文件从哪些来源加载、设备如何绑定产品、profile 变更后会发生什么，以及
`devices` / `services` 块完整的实体与属性参考——见集成仓库
[esp_weaver](https://github.com/espressif/esp_weaver) 中的《开发产品
Profile：从固件到 Home Assistant》与《设备 Profile 详细说明》。本仓库不依赖它们的任何特定版本。乐鑫自己的 profile 另遵循
[`vendors/espressif/CONVENTIONS.md`](../vendors/espressif/CONVENTIONS.md)。

## 文件结构

```yaml
version: 1                          # schema 版本，固定为 1
vendor: acme                        # 厂商 ID（规则见下）；必填
vendor_label: "Acme"                # 可选，厂商显示名
vendor_labels:                      # 可选，厂商名的多语言译名
  zh-Hans: "Acme"
product: plug                       # 产品 ID（规则见下）；必填
product_label: "Acme smart plug"    # 可选，列表中显示的默认名
product_labels:                     # 可选，产品名的多语言译名
  zh-Hans: "Acme 智能插头"
model: "P1"                         # 必填：与设备上报的型号逐字节比对
devices:                            # 产品上报的每个设备类型
  - type: esp.device.switch
    name: "Plug"                    # 可选：仅适用于同名的设备实例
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
| `vendor` | 是 | 厂商 ID：小写字母、数字、`_`、`-`、`.`，以字母或数字开头。在本仓库中必须与 `vendors/` 下的厂商目录名一致 |
| `vendor_label` | 否 | 厂商的默认显示名，可使用任何语言；没有匹配的译名时显示该名称 |
| `vendor_labels` | 否 | 厂商显示名的多语言译名，键为 Home Assistant 语言代码 |
| `product` | 是 | 产品 ID：规则同 `vendor`。在本仓库中必须与文件名（去掉 `.yaml`）一致 |
| `product_label` | 否 | 列表中显示的默认名，最长 120 字符，可使用任何语言 |
| `product_labels` | 否 | 产品名的多语言译名，键为 Home Assistant 语言代码；每个值最长 120 字符 |
| `model` | 是 | 最长 60 字符。产品设备上报的型号，逐字节比对；它在列表中显示在名称之后（`<名称>-<型号>`），也是设备页的型号标识。参考 profile 写 `"*"`。省略此键或写 `""` 都会被拒绝 |
| `devices` | 否 | 设备类型定义，即节点的 `esp.device.*`；同一 `(type, name)` 不可出现两次 |
| `services` | 否 | 服务类型定义，即节点的 `esp.service.*`；未声明的类型来自集成内置的服务层 |

### ID：`vendor` 与 `product`

二者合起来构成产品 ID `acme/plug`，保存在每台绑定该产品的设备中。由此有三条规则：

- **发布后不得修改 ID**：修改后，对已绑定的设备而言即为另一个产品。显示名（label 字段）可以随时修改，ID 不可修改。
- **ID 不是名称**：使用小写字母，空格改为下划线（`Acme Home` → `acme_home`）。带空格或大写字母的写法会被校验拒绝，并给出修改方法；名称应写入
  `vendor_label` / `product_label`。
- 集成不从文件名或目录名推断 ID，文件无论放在何处，其标识都保持不变；仓库额外要求
  ID 与路径一致，仅用于防止填写错误。

### 一个产品，每种 RainMaker SDK 一个文件：`classic/` 和 `neo/`

基于 ESP RainMaker 和基于 ESP RainMaker Neo 的设备，同一个参数的上报可能不同（例如乐鑫的灯，`Light Mode` 在前者上报 0～2，在后者上报 1～2），而 profile 声明的内容必须与设备上报的完全一致。因此每个产品文件都必须按固件所用的 SDK，放在厂商目录下的 `classic/` 或 `neo/` 中；在两种 SDK 上都有固件的厂商，应为同一个产品按 SDK 各提供一个文件：

```
vendors/acme/classic/plug.yaml        vendor: acme, product: plug
vendors/acme/neo/plug.yaml            vendor: acme, product: plug
```

- 这两个文件是同一个产品：文件名、`vendor`、`product`、`model` 和显示名都相同。目录不计入 ID（两个文件的 ID 都是 `acme/plug`），仅用于区分文件对应哪种 SDK 的设备。名称和显示名中不要包含 SDK。
- 集成在产品列表中只列一行（`Acme smart plug-P1`），用户选中该产品时下载两个文件。随后扫描两种 SDK 的设备；设备列表不显示设备所用的 SDK，集成根据发现设备时的 mDNS 服务自行记录。用户选中某台设备后，使用对应其 SDK 的文件进行核对。
- 文件的选取：使用该 SDK 目录下的文件（ESP RainMaker Neo 设备对应 `neo/plug.yaml`）。两种 SDK 上报内容相同的厂商，在两个目录下各放一个内容相同的文件。
- 仅在一个子目录下有文件的产品，只适用于该 SDK 的设备。
- 一个目录下每个产品只能有一个文件；厂商目录下只接受 `classic` 和 `neo` 两个子目录。直接放在厂商目录下的 YAML 文件（`vendors/acme/plug.yaml`）会被拒绝：每个产品文件都必须位于这两个目录之一。
- ESP RainMaker Neo 的 `properties` 多一个标志 `indexed`，与 `read`、`write`
  一样参与比对：固件为参数设置了该标志时，应写
  `properties: [read, write, indexed]`；固件未设置时，不要写。
- ESP RainMaker Neo 的 `data_type` 多一个 `int64`，与其他类型一样参与比对：`int` 不等于 `int64`。
- ESP RainMaker Neo 固件会为参数上报 `unit`。上报的单位必须与实体显示的 `unit`
  一致（例如 `°C` 对应 `celsius`，`°F` 对应 `fahrenheit`），否则实体不会创建。
- ESP RainMaker Neo 只接受不超过 15 字节且不含 `.` 的 ID 来创建设备或参数。`neo/` 下的文件以其他 ID 填写 `param`，或以其他 ID 的设备 `name` 限定一个块时，会被拒绝：ESP RainMaker Neo 固件不可能上报这样的 ID。
- 用户导入的文件直接保存在自定义目录下，不属于任何一组，对两种设备都适用。手动放到自定义目录的 `<vendor>/classic/` 或 `<vendor>/neo/` 下的文件，按仓库中的规则处理。

### 显示名：labels

`product_label` / `vendor_label` 是默认名，可使用厂商选择的任何语言；没有匹配的译名时，显示默认名。`product_labels` / `vendor_labels` 是额外的译名。

键必须是 Home Assistant 的语言代码，例如：

| 语言 | 代码 |
|----------|------|
| 英文 | `en` |
| 简体中文 | `zh-Hans` |
| 繁体中文 | `zh-Hant` |
| 日文 | `ja` |
| 德文 | `de` |
| 法文 | `fr` |

其他键（如 `en-Hans`、`zh_CN`、语言全名）会被校验拒绝：Home Assistant
不会上报这类代码，对应的译名不会匹配任何用户。地区变体（如
`en-GB`）没有对应条目时使用主语言（`en`）的译名。

### `model`

固件用 `esp_rmaker_node_add_model` 设置的型号，逐字节比对。它是区分同厂商两款产品的依据，也是集成在连接设备前用来筛选的字段。乐鑫按设备类型编写的参考 profile 使用 `"*"`，对应固件上报型号为 `*` 的设备；厂商的设备应列在厂商自己的产品下，不应列在参考 profile 下。

## 设备块与服务块

`devices:` 声明节点上报的每个设备类型，`services:` 声明服务类型。每块包含固件上报的 `type`（精确匹配）、可选的实例 `name`，以及将 Home Assistant 实体映射到设备参数的 `entities`（`platform`、`key`、`name`、`attributes`）。一份产品
profile 必须声明节点的每个设备类型；共享的 `esp.service.*` 是例外，由集成内置的服务层提供，profile 声明了某个服务类型时以 profile 为准。

实体块的细节——25 个平台、`bounds`、`scale`、`map`、`options` 等属性字段、告警与阈值块——属于集成的参考内容，见 esp_weaver 仓库中《设备
Profile 详细说明》的字段参考一节。

## 内容哈希与索引

仓库根目录的 `index.json` 列出每个产品的 ID、显示名、`model`、路径和内容哈希。内容哈希只覆盖解析后的 `devices`、`services` 和 `model`：修改其中任何一项都会改变哈希，已绑定的设备将其视为一次 profile 更新。注释和四个 label 字段不计入哈希，但修改 label 会改变索引中记录的显示信息，因此两类改动之后都必须重新生成索引。

不要手动编辑 `index.json`。请使用以下命令重新生成：

```bash
tools/build_index.sh .          # 生成 index.json
tools/build_index.sh . --validate   # 按 CI 的标准校验全部文件
tools/build_index.sh . --check      # 检查 index.json 是否为最新
```

校验与索引工具来自 [`aioespweaver`](https://github.com/espressif/aioespweaver)（版本固定在 `requirements.txt`，需要 Python 3.14+），与集成运行时使用的代码完全一致，因此工具接受的文件即集成能够列出和加载的文件。

## 提交

见 README 的 [Submitting](../README.md#submitting) 一节。概括如下：每个产品一个文件，放在 `vendors/<vendor>/classic/` 或 `vendors/<vendor>/neo/` 下；提交 PR 前先运行
`tools/build_index.sh . --validate`，再运行 `tools/build_index.sh .`，并将重新生成的 `index.json` 与 YAML 一起提交（在 GitLab 上同样手动执行）；CI 不生成索引，只通过 `--check` 检查已提交的索引是否为最新。
