# Product profile format

[中文](profile_format_zh.md)

This document is the canonical specification of the ESP-Weaver product
profile file format (version 1): what a profile file contains, how its
fields are validated, and how the repository index is built from it. A profile
file must conform to this document.

How to write a first profile from the firmware side, and how the
integration *uses* profiles at runtime - where files are loaded from, how
a device is bound to a product, what happens when a profile changes, and
the full entity/attribute reference for the `devices` / `services`
blocks - are covered by the integration's guides in the
[esp_weaver repository](https://github.com/espressif/esp_weaver)
("Developing a product profile" and "Device profiles in detail"). This
repository does not depend on any particular revision of them.
Espressif's own profiles additionally follow
[`vendors/espressif/CONVENTIONS.md`](../vendors/espressif/CONVENTIONS.md).

## File structure

```yaml
version: 1                          # schema version, always 1
vendor: acme                        # vendor ID (rules below); required
vendor_label: "Acme"                # optional display name for the vendor
vendor_labels:                      # optional localized vendor names
  zh-Hans: "Acme"
product: plug                       # product ID (rules below); required
product_label: "Acme smart plug"    # optional default name shown in the list
product_labels:                     # optional localized list names
  zh-Hans: "Acme 智能插头"
model: "P1"                         # required: matched exactly against what the device reports
devices:                            # every device type the product reports
  - type: esp.device.switch
    name: "Plug"                    # optional: restrict to one device instance name
    entities:
      - platform: switch
        name: "Switch"
        key: switch
        attributes:
          state:
            param: "Power"
            data_type: bool
            properties: [read, write]
services:                           # service types; optional, same block structure
  - type: esp.service.schedule
    entities:
      - platform: none
        name: "Schedules"
        key: schedules
```

## Top-level fields

| Field | Required | Meaning |
|-------|----------|---------|
| `version` | yes | Schema version, always `1` |
| `vendor` | yes | Vendor ID: lowercase letters, digits, `_`, `-`, `.`, starting with a letter or digit. In this repository it must equal the name of the vendor's directory under `vendors/` |
| `vendor_label` | no | Default display name for the vendor, in any language. Shown when no localized name matches |
| `vendor_labels` | no | Localized vendor display names keyed by Home Assistant language code |
| `product` | yes | Product ID: same rules as `vendor`. In this repository it must equal the file name without `.yaml` |
| `product_label` | no | Default name shown in the list, up to 120 characters, in any language |
| `product_labels` | no | Localized list names keyed by Home Assistant language code. Each value is up to 120 characters |
| `model` | yes | Up to 60 characters. The model the product's devices report, compared byte for byte; it follows the name in the list and is the device page's model ID. The reference profiles declare `"*"`. Omitting the key, or writing `""`, is an error |
| `devices` | no | Device type definitions, the node's `esp.device.*`. A `(type, name)` pair must not appear twice |
| `services` | no | Service type definitions, the node's `esp.service.*`. Types not declared are taken from the integration's built-in service layer |

### IDs: `vendor` and `product`

Together they form the product ID, `acme/plug`, which is stored with every
device bound to the product. Three consequences:

- **Do not change an ID once published** - renaming it makes it a different
  product for bound devices. Display names (the label
  fields) may be changed at any time; IDs must not.
- An ID is not a name. Write it lowercase, with spaces as `_`
  (`Acme Home` → `acme_home`). Validation rejects anything else and states how
  to fix it; write the name as it should be shown in `vendor_label` /
  `product_label` instead.
- The integration never derives an ID from the file's name or directory, so a
  file keeps its identity wherever it is placed. The repository additionally
  requires the IDs to agree with the path, as a check against mistakes.

### One product, a file for each RainMaker SDK: `classic/` and `neo/`

A device built on ESP RainMaker and one built on ESP RainMaker Neo can
report the same parameter differently (Espressif's light reports
`Light Mode` as 0-2 on one and 1-2 on the other), and a profile states
exactly what the device reports. Every product file is therefore placed
under `classic/` or `neo/` inside its vendor's directory, according to the
SDK its firmware is built on, and a vendor with firmware on both SDKs
provides one file per SDK for the product:

```
vendors/acme/classic/plug.yaml        vendor: acme, product: plug
vendors/acme/neo/plug.yaml            vendor: acme, product: plug
```

- The two files are one product: same file name, same `vendor`, `product`,
  `model` and labels. The directory is not part of the ID (`acme/plug` for
  both); it only indicates which SDK's devices the file is for. Do not include the
  SDK in the name or the label.
- The integration lists the product once (`Acme smart plug-P1`) and downloads both files
  when it is selected. It then scans for devices of both SDKs; the device list
  does not show which SDK a device is built on; the integration determines it from
  the mDNS service under which the device is discovered. The device the user selects is
  checked against the file for its SDK.
- The file used is the one in the SDK's directory (`neo/plug.yaml` for an
  ESP RainMaker Neo device). A vendor whose firmware reports the same on
  both SDKs places a file with the same content in each directory.
- A product with a file in one directory only is available for that SDK's
  devices only.
- A directory holds one file per product, and `classic` and `neo` are the
  only directories accepted under a vendor. A YAML file directly under the
  vendor (`vendors/acme/plug.yaml`) is rejected: every product file is in
  one of the two.
- ESP RainMaker Neo has one additional `properties` flag, `indexed`. It is
  compared like `read` and `write`: write
  `properties: [read, write, indexed]` for a parameter whose firmware sets
  it, and omit it for one whose firmware does not.
- ESP RainMaker Neo has one additional `data_type`, `int64`, compared like the
  others: `int` is not `int64`.
- ESP RainMaker Neo firmware reports a `unit` on a parameter. Where it does,
  it must be the `unit` the entity shows (for example `celsius` for `°C` and `fahrenheit`
  for `°F`), or the entity is not created.
- ESP RainMaker Neo creates a device or a parameter only under an ID of 15
  bytes at most, without a `.`. A file under `neo/` that names a `param`, or
  restricts a block to a device `name`, by any other ID is rejected: no Neo
  firmware could report it.
- A file the user imports is saved directly in the custom directory, in
  neither set, and is available for both. A file placed there manually under
  `<vendor>/classic/` or `<vendor>/neo/` is treated as in the repository.

### Display names: labels

`product_label` / `vendor_label` are the default names, in any
language the vendor chooses; they are shown whenever no localized name
matches. `product_labels` / `vendor_labels` add translations.

Keys must be language codes Home Assistant reports, for example:

| Language | Code |
|----------|------|
| English | `en` |
| Simplified Chinese | `zh-Hans` |
| Traditional Chinese | `zh-Hant` |
| Japanese | `ja` |
| German | `de` |
| French | `fr` |

Any other key (for example `en-Hans`, `zh_CN`, or a language's full name)
is rejected by validation: Home Assistant never reports such a code, so the
translation would never match any user, without any error. A regional tag such as
`en-GB` uses the base language's entry (`en`) when it has none of its own.

### `model`

The model the firmware sets with `esp_rmaker_node_add_model`, compared byte
for byte. It distinguishes a vendor's two lights, and is what the
integration matches a discovered device against before connecting. Espressif's
per-type reference profiles declare `"*"`, for devices whose firmware reports
`*`; a vendor's device belongs under the vendor's own product, never under
a reference one.

## Device and service blocks

`devices:` declares every device type the node reports; `services:` declares
service types. Each block names a `type` exactly as the firmware reports
it, an optional instance `name`, and `entities` mapping Home Assistant
entities to device parameters (`platform`, `key`, `name`, `attributes`).
A product profile must declare every device type of the node; the shared
`esp.service.*` types are the exception, supplied by the integration's
built-in service layer unless the profile declares them itself.

The entity block in detail - the 25 platforms, attribute fields such as
`bounds`, `scale`, `map` and `options`, alert and threshold blocks - is part of the
integration's reference and is described in the field reference of its
"Device profiles in detail" guide in the esp_weaver repository.

## Content hash and the index

`index.json` at the repository root lists each product's ID, display names,
`model`, path and content hash. The content hash covers the parsed
`devices`, `services` and `model` only: changing any of them changes the
hash and is treated as a profile update by bound devices. Comments and the
four label fields are outside the hash, but label changes still change the
display metadata recorded in the index, so the index must be regenerated
after either kind of change.

Do not edit `index.json` manually. Regenerate it with:

```bash
tools/build_index.sh .          # write index.json
tools/build_index.sh . --validate   # validate the files, as CI does
tools/build_index.sh . --check      # report whether index.json is current
```

The tooling comes from [`aioespweaver`](https://github.com/espressif/aioespweaver)
(pinned in `requirements.txt`, requiring Python 3.14+), which is the same code
the integration runs at runtime, so a file the tool accepts is one the
integration lists and loads.

## Submitting

See [Submitting](../README.md#submitting) in the README. In short: one
product per file under `vendors/<vendor>/classic/` or
`vendors/<vendor>/neo/`, run
`tools/build_index.sh . --validate` before opening the pull request,
then run `tools/build_index.sh .` and commit the regenerated
`index.json` together with the YAML (the same is done manually on GitLab); CI
never regenerates it; it only checks that the committed index is
current (`--check`).
