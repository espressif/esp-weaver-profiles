# Product profile format

[中文](profile_format_zh.md)

This document is the canonical specification of the ESP-Weaver product
profile file format (version 1): what a profile file contains, how its
fields are validated, and how the repository index is built from it. It is
the document to write a file against.

How to write a first profile from the firmware side, and how the
integration *uses* profiles at runtime — where files are loaded from, how
a device is bound to a product, what happens when a profile changes, and
the full entity/attribute reference for the `devices` / `services`
blocks — are covered by the integration's guides in the
[esp_weaver repository](https://github.com/espressif/esp_weaver)
("Developing a product profile" and "Device profiles in detail"). This
repository does not depend on any particular revision of them.
Espressif's own profiles additionally follow
[`vendors/espressif/CONVENTIONS.md`](../vendors/espressif/CONVENTIONS.md).

## File structure

```yaml
version: 1                          # schema version, always 1
vendor: acme                        # vendor id (rules below); required
vendor_label: "Acme"                # optional display name for the vendor
vendor_labels:                      # optional localized vendor names
  zh-Hans: "Acme"
product: plug                       # product id (rules below); required
product_label: "Acme smart plug"    # optional default name shown in the list
product_labels:                     # optional localized list names
  zh-Hans: "Acme 智能插头"
model: "P1"                         # required: matched exactly against what the device reports
devices:                            # every device type the product reports
  - type: esp.device.switch
    name: "Plug"                    # optional: narrow to one device instance name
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
| `vendor` | yes | Vendor id: lowercase letters, digits, `_`, `-`, `.`, starting with a letter or digit. In this repository it must equal the folder the file sits in |
| `vendor_label` | no | Default display name for the vendor, in any language. Shown when no localized name matches |
| `vendor_labels` | no | Localized vendor display names keyed by Home Assistant language code |
| `product` | yes | Product id: same rules as `vendor`. In this repository it must equal the file name without `.yaml` |
| `product_label` | no | Default name shown in the list, up to 120 characters, in any language |
| `product_labels` | no | Localized list names keyed by Home Assistant language code. Each value is up to 120 characters |
| `model` | yes | Up to 60 characters. The model the product's devices report, compared byte for byte; it follows the name in the list and is the device page's model id. `"*"` is what the reference profiles name. Leaving the key out, or writing `""`, is an error |
| `devices` | no | Device type definitions, the node's `esp.device.*`. No `(type, name)` twice |
| `services` | no | Service type definitions, the node's `esp.service.*`. Types not declared come from the integration's built-in service layer |

### Ids: `vendor` and `product`

Together they form the product id, `acme/plug`, which is stored with every
device bound to the product. Three consequences:

- **Never change an id once published** — renaming it makes it a different
  product as far as bound devices are concerned. Display names (the label
  fields) can change freely; ids cannot.
- An id is not a name. Write it lowercase, with spaces as `_`
  (`Acme Home` → `acme_home`). Validation rejects anything else and says how
  to fix it; write the name as it should be shown in `vendor_label` /
  `product_label` instead.
- The integration never reads an id off the file's name or folder, so a
  file keeps its identity wherever it is put. The repository additionally
  requires the ids to agree with the path, as a check against mistakes.

### Display names: labels

`product_label` / `vendor_label` are the default names, in whatever
language the vendor writes them; they are shown whenever no localized name
matches. `product_labels` / `vendor_labels` add translations.

Keys must be language codes Home Assistant reports:

| Language | Code |
|----------|------|
| English | `en` |
| Simplified Chinese | `zh-Hans` |
| Traditional Chinese | `zh-Hant` |
| Japanese | `ja` |
| German | `de` |
| French | `fr` |

Any other key (for example `en-Hans`, `zh_CN`, or a language's full name)
is refused by validation: Home Assistant never reports such a code, so the
translation would silently never match any user. A regional tag such as
`en-GB` uses the base language's entry (`en`) when it has none of its own.

### `model`

The model the firmware sets with `esp_rmaker_node_add_model`, compared byte
for byte. It is what tells a vendor's two lights apart, and what the
integration matches a discovered device against before connecting. Espressif's
per-type reference profiles name `"*"`, for devices whose firmware reports
`*`; a vendor's device belongs under the vendor's own product, never under
a reference one.

## Device and service blocks

`devices:` holds every device type the node reports; `services:` holds
service types. Each block names a `type` exactly as the firmware reports
it, an optional instance `name`, and `entities` mapping Home Assistant
entities to device parameters (`platform`, `key`, `name`, `attributes`).
A product profile has to declare every device type of the node; the shared
`esp.service.*` types are the exception, supplied by the integration's
built-in service layer unless the profile declares them itself.

The entity block in detail — the 25 platforms, attribute fields such as
`bounds`, `scale`, `map` and `options`, alert and threshold blocks — is the
integration's reference and lives in the field reference of its
"Device profiles in detail" guide in the esp_weaver repository.

## Content hash and the index

`index.json` at the repository root lists each product's id, display names,
`model`, path and content hash. The content hash covers the parsed
`devices`, `services` and `model` only: changing any of them changes the
hash and is treated as a profile update by bound devices. Comments and the
four label fields are outside the hash, but label changes still change the
display metadata recorded in the index, so the index must be regenerated
after either kind of change.

Never edit `index.json` by hand. Regenerate it with:

```bash
tools/build_index.sh .          # write index.json
tools/build_index.sh . --validate   # judge the files, as CI does
tools/build_index.sh . --check      # say whether index.json is current
```

The tooling is self-contained in this repository (`tools/profilelib/`,
needing only Python with PyYAML and voluptuous) and implements the same
schema and hash as the integration, so a file the tool accepts is one the
integration lists and loads.

## Submitting

See [Submitting](../README.md#submitting) in the README. In short: one
product per file under `vendors/<vendor>/`, run
`tools/build_index.sh . --validate` before opening the pull request,
then run `tools/build_index.sh .` and commit the regenerated
`index.json` together with the YAML (the same by hand on GitLab); CI
never regenerates it, it only checks that the committed index is
current (`--check`).
