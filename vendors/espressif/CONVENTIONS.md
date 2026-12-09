# Conventions for the Espressif product profiles

The files in `classic/` and `neo/` beside this one are the reference profiles
ESP-Weaver ships: one product profile per useful RainMaker device type, 35 in
each directory. `classic/` is for firmware built on ESP RainMaker, `neo/` for
firmware built on ESP RainMaker Neo; [section 14](#14-the-classic-and-neo-directories)
lists where the two differ. Sections 1 to 13 describe the `classic/` files and
hold for the `neo/` files except where section 14 states otherwise. The standard
types `esp.device.other` and `esp.device.thread-br` are omitted because
neither has an entity mapping; offering either as a product would let a user
bind a device without creating a primary entity. This file records how the
profiles are written, where their contents were taken from, and which rules
the integration applies when it reads them. The individual profile files hold
only what is specific to their own type.

The complete field reference, with the validation rules of every key, is in
the integration's `docs/device_profiles_in_detail.md`. This file does not repeat it; it
explains the decisions behind the shipped files.

The ten services (`esp.service.*`) are not in this directory. They are shared
by every product and are maintained in the integration, in
`custom_components/esp_weaver/device_profiles/service_layer.yaml`. The
comment above each service in that file keeps the service-side decisions, and
the file refers back to this document when a rule is common to both.

Contents

1. [What the directory holds](#1-what-the-directory-holds)
2. [Matching rules](#2-matching-rules)
3. [Sources of authority](#3-sources-of-authority)
4. [The agreement rule](#4-the-agreement-rule)
5. [Structure and keys](#5-structure-and-keys)
6. [Value conventions](#6-value-conventions)
7. [device_class, state_class and unit](#7-device_class-state_class-and-unit)
8. [Platform values](#8-platform-values)
9. [Formatting conventions](#9-formatting-conventions)
10. [Extended types](#10-extended-types)
11. [Parameter and input platforms](#11-parameter-and-input-platforms)
12. [Name avoidance](#12-name-avoidance)
13. [Maintenance](#13-maintenance)
14. [The classic and neo directories](#14-the-classic-and-neo-directories)

## 1. What the directory holds

| Group | Files | Device types | Authority |
|-------|-------|--------------|-----------|
| RainMaker standard model | 19 | the applicable `ESP_RMAKER_DEVICE_*` macros of `esp_rmaker_standard_types.h` | SDK headers, then the official documentation; see [section 3](#3-sources-of-authority) |
| Extended types, group A | 9 | `humidifier`, `valve`, `siren`, `vacuum`, `lawn-mower`, `event`, `remote-control`, `water-heater-control`, `alarm-panel` | Home Assistant's platform model; see [section 10](#10-extended-types) |
| Extended types, group B | 7 | `sensor`, `humidity-sensor`, `binary-sensor`, `imu-gesture`, `interactive-input`, `battery-energy`, `low-power-sleep` | Espressif's ESP-Weaver example firmware; see [section 10](#10-extended-types) |

Every file declares exactly one device type, names the product after it
(`product: humidifier` for `esp.device.humidifier`) and carries `model: "*"`,
the literal model string the reference profiles answer to. The two type sets
do not overlap, and no file declares a type that another file declares.

What is deliberately not here:

- The nine device types the official documentation lists but the header does
  not define: `dimmer`, `contact-sensor`, `motion-sensor`, `doorbell`,
  `security-panel`, `water-heater`, `set-top`, `remote`, `refrigerator`.
  Firmware using them declares the string literally in a custom profile.
- Vendor products. They go to `vendors/<vendor>/classic/<product>.yaml` or
  `vendors/<vendor>/neo/<product>.yaml` in this repository, or stay in the
  Home Assistant configuration folder as `esp_weaver/<vendor>/<product>.yaml`.
- `esp.param.name`, the device name parameter RainMaker manages itself. It
  produces no entity and is omitted from every device block.

## 2. Matching rules

Matching is a lookup only. Nothing is inferred from a type string, a parameter
type or a name.

Product level, done by the integration when a device is added. A profile fits
a device when both hold:

1. The profile is for the SDK the device's firmware is built on. A file under
   `classic/` or `neo/` is for that SDK's devices alone, and a file under
   neither is for either; the integration knows the SDK from the mDNS service
   the device is found under
   ([section 14](#14-the-classic-and-neo-directories)).
2. The `model` string equals the one the device reports, byte for byte. The
   reference profiles name `"*"`: a firmware opts into them by calling
   `esp_rmaker_node_add_model(node, "*")`. Without that call RainMaker
   reports the project name, and a product that reports `A3` needs a profile
   that names `A3`. `"*"` is a literal, not a wildcard.

Device types take no part at this level. They are resolved when the entities
are created: a device type the device reports and the profile does not declare
has no entities, and one the profile declares and the device lacks creates
no entity.

Firmware whose mDNS TXT record carries no `model` is held only to the first
rule; the second is skipped because that firmware's model is its project
name, which does not identify the product.

Within the profile, when the entities are created:

- `type` is matched exactly against the type the firmware reports,
  `esp.device.*` for devices and `esp.service.*` for services. Users may
  rename a device, so a block is never found by name alone.
- `name` is optional. Added only when one node has several devices of the
  same type that must be distinguished; matched exactly and case-sensitively
  against the firmware's device name. A block with a name takes precedence over a block
  without one for that device.
- `param` under an attribute locates the parameter by its name, exactly. The
  parameter's `type` takes no part in matching; it is metadata for
  declaration and validation (see [section 4](#4-the-agreement-rule)).
- A parameter the block does not declare is skipped: no entity is created and nothing is inferred. A
  declared parameter the device does not report leaves its entity out, unless
  the attribute is marked `optional: true`.

## 3. Sources of authority

There are two levels of authority, each with its own scope.

### 1. The set of device and service types comes from the SDK headers only

Every `esp.device.*`, `esp.service.*` and `esp.ui.*` string in the standard
model files is found verbatim in three SDK files:

| File | Contents |
|------|----------|
| `esp_rmaker_standard_types.h` | `ESP_RMAKER_DEVICE_*` (21), `ESP_RMAKER_SERVICE_*` (10), `ESP_RMAKER_PARAM_*` (36), `ESP_RMAKER_UI_*` (10) |
| `esp_rmaker_standard_params.h` | the default parameter names `ESP_RMAKER_DEF_*` (28) |
| `esp_rmaker_standard_params.c` | the default `ui_type`, `properties` and `bounds` |

A device type absent from the headers is never included in the standard
model. Device types follow the headers strictly because they take part in
matching: inventing or misusing an `esp.device.*` decides whether an entity is
created at all, and a clash gives one string two meanings.

### 1b. Parameter types do not take part in matching

Parameter types are metadata. The value written is what the firmware
reports: the dedicated type the official documentation defines, not the
generic type from the headers. The generic type would validate, but it would
not agree with real firmware and would suggest RainMaker never defined the
semantics.

The standard model uses 13 parameter types that exist only in the
documentation and have no header macro. They are not marked in the files;
this list is the record:

`esp.param.lockstate`, `setpoint-temperature`, `volume`, `mute`,
`media-activity-state`, `media-activity-control`, `app-selector`,
`input-selector`, `channel`, `channel-relative`, `running-state`,
`paused-state`, `run-cycle`.

Firmware using these types has no macro to reference and no
parameter-creation helper; it calls `esp_rmaker_param_create()` with the type
string written literally and sets `ui_type`, `properties` and `bounds` itself.
Types with a header macro can use `ESP_RMAKER_PARAM_*` and the matching
`esp_rmaker_*_param_create()`.

### 2. Which parameters a device carries follows the official documentation

The headers do not fix which parameters a device has, nor each parameter's
name, data type and value meaning. `esp_rmaker_standard_devices.c` has
helpers for only four devices (`switch`, `lightbulb` and `fan` create Name and
Power; `temperature-sensor` creates Name and Temperature); the other 17 have
none. That part follows the
[standard types documentation](https://docs.rainmaker.espressif.com/docs/dev/firmware/fw_usage_guides/custom-types-standard-types/).

Where documentation and headers disagree, the headers take precedence, because the macro
value is what the firmware compiles in. Five known conflicts:

| Subject | Documentation | Header | Used here |
|---------|---------------|--------|-----------|
| Schedule service type | `esp.service.schedules` | `esp.service.schedule` | header |
| OTA parameter names | OTA URL, OTA Status, OTA Info | URL, Status, Info | header |
| Time service parameters | TZ, TZ-POSIX only | also Timestamp | header |
| Colour temperature name | device table gives Color Temperature, parameter table gives CCT | `ESP_RMAKER_DEF_CCT_NAME` = CCT | CCT |
| Hue `ui_type` | `esp.ui.slider` | `esp_rmaker_hue_param_create()` sets `ESP_RMAKER_UI_HUE_SLIDER` | `esp.ui.hue-slider` |

Apart from these, parameter names, `data_type`, `ui_type`, `bounds` and
value meanings follow the documentation, so real firmware agrees.

Parts with no authoritative values, which the documentation leaves to the
device: the air conditioner's Mode strings and the meaning of its Fan Speed
levels, the Media State and Media Control strings. The `map` and `options`
given for them are what the ESP RainMaker Apps commonly use. The washer's Mode
has no `map` or `options`: the firmware's `valid_strs` fill the list. A vendor whose firmware uses other strings changes them in a
custom profile; the reference file is not edited for one vendor.

### When to use the generic parameter types

The headers have three generic types, used only when the documentation gives
no dedicated type either:

| Shape | Type |
|-------|------|
| bool, a switch or two-state status | `esp.param.toggle` |
| number, a range or level | `esp.param.range` |
| string, an enum or mode | `esp.param.mode` |

In the standard model only the washer's Mode uses one of them
(`esp.param.mode`; the documentation puts it under Mode Controller with no
dedicated type). Wherever a standard parameter "looks generic", the
documentation gave it a dedicated type. The extended types use all three
heavily, because RainMaker does not define those devices.

## 4. The agreement rule

The attribute fields `type`, `data_type`, `ui_type`, `properties`, `bounds`
and `options` describe the parameter as the firmware reports it. The
integration holds them to the report:

1. A field the profile leaves out is taken from the device. The reference
   files still write them, because they document what a conforming firmware
   reports and because the comparison catches typos.
2. A field the profile states must equal what the device reports; a field the
   device does not report is not compared. `bounds`
   is compared as a whole block; `options` as a set, in any order;
   `properties` as the set of flags, less the storage flags: `time_series`,
   `simple_ts` and `persist` affect cloud storage and persistence across
   power loss, not the Home Assistant mapping, so they are not written and
   not compared. Every other flag is: `read`, `write`, and ESP RainMaker
   Neo's `indexed` (see [section 14](#14-the-classic-and-neo-directories)).
3. A field that differs leaves the entity out. The log names the field and
   both values once, as an error, and the device is otherwise set up. Nothing is silently taken from either side.
4. The `unit` of an entity is held to the report the same way. ESP RainMaker
   Neo firmware reports a `unit` on a parameter (the classic SDK reports
   none), and the unit an entity shows is the profile's, so a reading in
   another unit would be shown under the wrong one. Where the device reports
   a unit for the parameter behind a `sensor`'s `state`, a `number`'s
   `value`, or a `climate`'s or `water_heater`'s `current_temperature` and
   `target_temperature`, it must be the entity's `unit`; a `climate` or
   `water_heater` that writes none is in °C. The names compared are the ones
   Neo's SDK defines:

   | Device reports | `unit` | Device reports | `unit` |
   |----------------|--------|----------------|--------|
   | `celsius` | `°C` | `kpa` | `kPa` |
   | `fahrenheit` | `°F` | `degrees` | `°` |
   | `kelvin` | `K` | `seconds` | `s` |
   | `lux` | `lx` | `minutes` | `min` |
   | `percent` | `%` | `cubic_meters_per_hour` | `m³/h` |

   A device that reports no unit, or a name outside this table, is not
   compared; neither is an entity that writes no `unit`, nor an extra
   attribute.

The rule is deliberately strict. Firmware and profile normally share an author,
so a mismatch is almost always a typo, and an entity built from the wrong
range or access would behave incorrectly without any error. The way to accept a firmware that
differs is a custom profile that states what it reports, or that leaves the
field out.

Writable attributes need `write` in the report, readable ones `read`. A
`button` is the exception on the Home Assistant side: it has only the press
action, so even when the parameter is `[read, write]`, as the SDK's Reboot,
Factory-Reset and Wi-Fi-Reset all are, Home Assistant only writes.

## 5. Structure and keys

```text
devices[] / services[]        mirror the two top-level arrays of a RainMaker config
└─ entities[]                 the Home Assistant entities this block produces
   platform                   see section 8
   key                        the entity's identity; never changed once published
   name                       source of the entity id and the fallback display name
   icon, device_class, state_class, unit, display_precision, entity_category
                              see section 7
   attributes                 attribute name -> the parameter behind it
   extra_attributes           read-only overflow; see "Fallback rule" below
   auto_reset, alert, threshold, state_when
                              see the integration's docs/device_profiles_in_detail.md
```

Fields of an `attributes` or `extra_attributes` value, in the order they are
written:

| Field | Meaning |
|-------|---------|
| `param` | the parameter name in the firmware, the RainMaker param's `name` field (its `id` on ESP RainMaker Neo, 15 bytes at most: see [section 14](#14-the-classic-and-neo-directories)) |
| `type` | the RainMaker parameter type, `esp.param.*` |
| `data_type` | `bool`, `int`, `float`, `string`, `array`, `object`, and on ESP RainMaker Neo `int64` |
| `ui_type` | `esp.ui.*`; left out where the SDK sets none |
| `properties` | `[read]`, `[write]` or `[read, write]` |
| `optional` | `true` when the entity is built even if the parameter is not reported |
| `bounds` | `{ min, max, step }`, the firmware's range and precision |
| `map` | firmware value to Home Assistant value |
| `options` | the legal values; `map` and `options` are alternatives, never both |
| `scale` | `{ to: [low, high] }`, the firmware range mapped linearly onto Home Assistant's |
| `invert` | `true` negates a bool whose `true` means off |

`display_precision` is an entity key, not an attribute key. It is display
only, with no effect on reads, writes or statistics, and it is not derived
from `bounds.step`; that would be inference, and most parameters have no
step. Write the number of decimals wanted.

### Fallback rule

A parameter the main entity has no attribute for goes under the main entity's
`extra_attributes`, shown as read-only text, rather than becoming a guessed
`number` or `select` of its own. Extra attributes are always display-only in
Home Assistant regardless of their `properties`; a `[read, write]` parameter
there (Intensity, App Selector, Channel) still has its access recorded, for
the agreement rule. A writable entity is added only when the parameter must
be controlled from Home Assistant.

Exception: a device with no single main entity whose parameters each stand
alone (the washer, the environment sensor) puts them on `switch`, `number`,
`select` or `sensor` by natural meaning.

`extra_attributes` differs from `platform: none`: the former has a value
worth showing that the main entity has no place for; the latter has no value
to show (OTA URL, the schedules array) and produces no entity.

## 6. Value conventions

### bounds versus scale

`bounds` describes the firmware side: range and precision. `scale` declares
only the Home Assistant side target range. `scale` has no source range of its
own; the source is always the `bounds` in effect for that parameter, declared
or reported, so the two cannot contradict and a firmware range change needs no
`scale` change. A parameter with `scale` must therefore have `bounds` from one
side or the other; otherwise the integration logs a warning and leaves the
value unconverted.

`scale` is written only where Home Assistant's unit or range differs from
RainMaker's. The reference files need it in three places: light brightness to
0-255, media volume to 0-1, fan level to percentage 0-100. Colour temperature
in kelvin, hue 0-360, saturation 0-100, cover and valve position 0-100, target
temperature and humidity agree on both sides and carry none.

A parameter mapped to a string attribute uses `map`, not `scale`
(`fan.direction`, `lock.state`, `climate.hvac_mode`).

### Aligning Home Assistant's fixed enumerations

Some attributes accept only specified strings; a firmware value that differs
is rejected or leaves the entity unknown:

| Attribute | Accepted values |
|-----------|-----------------|
| `climate.hvac_mode` | `off`, `heat`, `cool`, `heat_cool`, `auto`, `dry`, `fan_only` |
| `media_player.media_state` | `off`, `idle`, `playing`, `paused`, `standby`, `buffering` |
| `light.color_mode` | `onoff`, `brightness`, `color_temp`, `hs`, `unknown` |
| `lock.state` | `locked`, `unlocked`, `jammed` |
| `fan.direction` | `forward`, `reverse` |

In the standard model the firmware values are the vendor's, so `map`
translates them. A value the `map` does not list is passed through as
reported; Home Assistant then shows it, or refuses it where the attribute is
one of the fixed enumerations above. The extended types fix the values
themselves and use `options` instead.

Note on YAML: unquoted `off`, `on`, `yes`, `no`, `y`, `n` parse as booleans,
on both the key and the value side of a `map`. Quote them:
`map: { 0: "off", 1: low }`, `map: { "Off": "off", Cool: cool }`.

### List attributes

Some attributes need a candidate list before the entity can be controlled:
`select.options`, `climate.hvac_modes`, `climate.fan_modes`,
`media_player.source_list`, `humidifier.available_modes`,
`vacuum.fan_speed_list`, and the `options` of a sensor with
`device_class: enum`. The list comes from, in order of preference:

1. the value set of the attribute's `map`;
2. `options` on the attribute;
3. the `valid_strs` the device reports for the parameter.

When none of the three is present the list is empty: the entity still exists,
reads work, and Home Assistant offers nothing to choose. Where the values are
vendor-defined, as with the washer's Mode, the reference file leaves `options`
out so that the firmware's `valid_strs` fill the list.

### What `state` means per platform

| Platform | Meaning of the attribute named `state` |
|----------|----------------------------------------|
| `switch`, `binary_sensor`, `sensor`, `select`, `lock`, `light`, `fan` | the entity state itself, read and written directly; `light` and `fan` map it to the Power parameter. A fan asked to turn off writes Power only; Speed is not rewritten to 0 |
| `cover`, `valve` | not declared. Home Assistant derives open, opening, closed and closing from `position` |
| `climate`, `media_player`, `water_heater`, `remote` | always the Power parameter. Power off shows `off`; Power on shows the `hvac_mode`, `media_state`, `operation_mode` or `activity` value. Turning off writes Power, never `off` into the mode attribute |

Write-only attributes are the target of service calls, not Home Assistant
attributes: `media_player.media_control` receives `media_play`, `media_pause`,
`media_stop`, `media_next_track` and `media_previous_track`. Its `map` runs
the other way, Home Assistant action to firmware command, and is annotated inline.

Composed attributes: a light's `hue` and `saturation` are declared separately
and the integration composes `hs_color = (Hue, Saturation)`, splitting it
again on write. With only one of the two reported, `hs_color` cannot be built
and the light falls back to colour temperature or brightness mode.

Lock writes: `lock.lock` and `lock.unlock` write Lock State 1 and 0 (see the
`map`). `jammed` (2) is reported by the firmware and never written.

## 7. device_class, state_class and unit

These keys do not affect reads or writes. They affect icons, state text, unit
validation and long-term statistics. Under the "no inference" rule they are
always written explicitly and never derived from `esp.param.*`.

`state_class` is for `sensor` only: `measurement`, `total`,
`total_increasing`. A numeric sensor needs it to enter long-term statistics;
without it Home Assistant keeps only the current value.

The following constraints are mandatory. Violating them makes Home Assistant reject the entity, not
warn:

1. `device_class` and `unit` must agree: `temperature` accepts only °C, °F
   and K; `humidity` only %.
2. A string-state sensor uses `device_class: enum` and lists its values in
   `options` on the `state` attribute. That entity cannot also carry
   `state_class` or `unit`. Where the firmware decides the values, `options`
   may be left out and the reported `valid_strs` fill it.

`device_class` decided by a reported parameter. A few device types leave
"which kind exactly" to the firmware rather than the type. The extended
`esp.device.binary-sensor` is the case: door contact, motion, vibration and
touch share one type, and a parameter named `device_class` reports the
subclass. Rule, defined here once:

> An attribute named `device_class` under `attributes` overrides the
> entity-level `device_class` of the same entity. The entity-level value is
> the default when the device does not report the parameter.

This is not a dynamic change: the parameter arrives in the same configuration
as the others and is resolved before the entity is built, so the class never
changes afterwards. A more general form, any entity key referencing a
parameter, is not introduced until a second case appears.

## 8. Platform values

`platform` takes one of 25 implemented values, or `none`:

`alarm_control_panel`, `binary_sensor`, `button`, `climate`, `cover`, `date`,
`datetime`, `event`, `fan`, `humidifier`, `lawn_mower`, `light`, `lock`,
`media_player`, `number`, `remote`, `select`, `sensor`, `siren`, `switch`,
`text`, `time`, `vacuum`, `valve`, `water_heater`.

`none` marks a parameter that has no Home Assistant counterpart by design,
recorded only to keep the model complete. It is a permanent decision, distinct
from a platform the integration does not implement yet, and the diagnostics
preview keeps them apart: `no_ha_equivalent` for the former,
`platform_not_implemented` for the latter. Neither is logged as "skipped"
when a device is added; a conflict or a missing parameter is. A `none` entry
carries no entity metadata and may omit `attributes` entirely.

Two standard device types are deliberately absent from this directory.
`esp.device.other` has no standard parameters: a real product using it needs
its own profile for the parameters it adds. `esp.device.thread-br` has no
device entities; its runtime state belongs to the private
`esp.service.thread-br`, which ESP-Weaver does not map. Neither empty mapping
is a product a user can usefully select.

Among the services, OTA, schedules, scenes, local control, user auth, groups
and the controller are all `none`. OTA in particular: Home Assistant's
`update` platform needs a version to offer and a release to install, which
the OTA service's URL, Status and Info parameters do not provide, so the
integration creates no update entity. See the comment above the OTA service
in `service_layer.yaml`.

## 9. Formatting conventions

- `attributes` in expanded form, one field per line, for field-by-field
  review and diff.
- `extra_attributes` in single-line flow form; they have few fields: `param`, `type`,
  `properties`, and where needed `data_type`, `bounds` or `options`.
- Field order as in [section 5](#5-structure-and-keys); absent fields are
  skipped without changing the relative order.
- Type names copied from the SDK macros as they are, including the SDK's
  underscore names (`esp.device.zigbee_gateway`,
  `esp.service.local_control`), with no tidying.
- Every file starts with `version`, followed by `vendor`, `vendor_label`,
  `vendor_labels`, `product`, `product_label`, optional `product_labels`,
  `model`, and `devices`. Titles and common rules stay in this document
  instead of being repeated in every profile. `vendor` is the lowercase
  stable ID used for matching and repository paths.
  `vendor_label` is the canonical vendor display name, and `vendor_labels`
  maps locale tags to localized vendor display names. `product_label` is the
  canonical product display name; `product_labels` optionally maps locale
  tags to localized product display names, for example `zh-Hans: "灯"`. All
  four label fields are display-only metadata and do not enter the profile
  content hash.
- The keys of `vendor_labels` / `product_labels` must be language codes Home
  Assistant reports (such as `en`, `zh-Hans` or `zh-Hant`); schema validation
  rejects any other key. A code Home Assistant never reports, such as
  `en-Hans`, would match no user and fail silently, so it is rejected where
  it is written instead.
- Every `key` is the parameter's role in lowercase snake case (`power`,
  `target_temperature`, `co2_max_threshold`). Keys are identities: renaming
  one orphans the entity in every installation that uses the file.

## 10. Extended types

The 16 types outside the standard model. Syntax, field meanings, matching
rules, the agreement rule and the use of `bounds`, `scale`, `map` and
`options` are identical to the standard model and are not repeated.

Namespace note. The types keep the `esp.` prefix, consistent with the
standard types, so vendor firmware can use them directly. They are ESP-Weaver
conventions, not official Espressif definitions: neither the SDK headers nor
the official standard types documentation has these names. Firmware adopts
them by writing the string literally with `esp_rmaker_device_create()` and
`esp_rmaker_param_create()`; there is no macro.

### Group A: Home Assistant platforms RainMaker has no device for

`humidifier`, `valve`, `siren`, `vacuum`, `lawn-mower`, `event`,
`remote-control`, `water-heater-control`, `alarm-panel`. Each exists because
Home Assistant has the platform and RainMaker has no standard device type for
it. The parameter set is what the platform minimally needs, named after the
platform's attributes.

Parameter types: `esp.param.power` and `esp.param.temperature` where they
fit, otherwise the three generic types of
[section 3](#when-to-use-the-generic-parameter-types) by data type.
Values follow Home Assistant's fixed enumerations directly
(`alarm_control_panel` states, `vacuum` activities, `lawn_mower` activities),
declared as `options` rather than translated by `map`, since there is no
vendor value set to translate from.

### Group B: the ESP-Weaver example firmware

`sensor`, `humidity-sensor`, `binary-sensor`, `imu-gesture`,
`interactive-input`, `battery-energy`, `low-power-sleep`. Each matches a
device in Espressif's ESP-Weaver example firmware.

#### Authority for the parameter table

Parameter names, types, `data_type`, `ui_type` and `bounds` follow the
firmware as measured on the examples, not any earlier integration code and
not any document. Where the firmware is inconsistent, the inconsistency is
recorded as-is and not unified:

- Readings are Title Case with spaces: "Ambient Temperature", "Illuminance",
  "CO2", "PM25", "Battery Level", "Gesture Type", "Last Event", "Sleep State".
- Writable configuration parameters are lowercase snake case:
  "temp_min_threshold", "update_interval", "threshold_alarm_enabled",
  "device_class", "debounce_time", "report_interval".
- "PM25" has no decimal point in the firmware; only the Home Assistant entity
  name reads PM2.5. Temperature thresholds use the `temp_` prefix, not
  `temperature_`.
- "threshold_alarm_enabled" has a `d` in the parameter name but not in the
  type string, `esp.param.config.threshold_alarm_enable`.
- Separators in the custom types are mixed: gestures and orientation use
  hyphens (`esp.param.gesture-clap-single`, `esp.param.orientation-x`), the
  rest underscores (`esp.param.input_type`, `esp.param.wake_count`).

#### All the others are esp_weaver custom types

Of the `esp.param.*` strings group B uses, only two come from the SDK
headers: `esp.param.power` (the gesture device's switch) and
`esp.param.temperature` (ambient and battery temperature). Every other one is
an ESP-Weaver custom type absent from the headers: `esp.param.humidity`,
`pressure`, `co2`, `voc`, `pm25`, `custom.illuminance`, `state`,
`device_class`, `debounce_time`, `report_interval`, `sensitivity`,
`gesture-*`, `orientation-*`, `input_*`, `last_event`, `battery_level`,
`voltage`, `charging_status`, `alert_level`, `sleep_state`,
`sleep_duration`, `wake_*`, `config.*`. Being the majority, they are not
marked `# non-SDK type` line by line.

#### The config prefix

`esp.param.config.*` parameters are declared explicitly, one by one. The
profile format matches parameters by name and has no wildcard on a type
prefix, for three reasons:

1. A wildcard would be inference. A type prefix does not determine the
   entity's unit, device class, icon or bounds; declaring each parameter lets
   the 14 threshold numbers of the environment sensor carry all four.
2. A wildcard would be wrong for some parameters: `threshold_alarm_enabled`
   is a bool and belongs on `switch`, not `number`.
3. The cost is acceptable: a vendor's own configuration parameters on one of
   these types need a custom profile, and a vendor defining its own device
   type writes a custom profile in any case.

#### Two schema keys group B relies on

- `display_precision` on an entity: the readings are floats and Home
  Assistant would otherwise show `23.400000000000002`. Temperature, humidity
  and pressure show one decimal; illuminance, CO2, VOC and PM2.5 none.
- `state_when` on an attribute: the gesture device's state is composed from
  Power and Gesture Type rather than read from one parameter. See
  `imu_gesture.yaml`.

#### Firmware note recorded for the maintainers

The ESP-Weaver example firmware calls
`esp_rmaker_node_add_model()` with `"*"` (`NODE_MODEL` in each example's
`app_priv.h`), so flashed as they are they match the reference profiles. A
product built from one of them sets a model of its own, and then needs a
profile that names that model.

## 11. Parameter and input platforms

Some Home Assistant platforms are "one parameter with a `ui_type` on some
device" and need no device type of their own. Add a parameter of the
following shape to any device:

| Platform | Parameter type | `data_type` | `ui_type` | Notes |
|----------|----------------|-------------|-----------|-------|
| `number` | `esp.param.range` | `int`, `float` | `esp.ui.slider` | needs `bounds { min, max, step }` |
| `text` | `esp.param.mode` | `string` | `esp.ui.text` | free text |
| `select` | `esp.param.mode` | `string` | `esp.ui.dropdown` | needs `options` or reported `valid_strs` |
| `button` | `esp.param.toggle` | `bool` | `esp.ui.push-btn-big` | writing `true` triggers the action once |
| `date` | `esp.param.mode` | `string` `YYYY-MM-DD` | `esp.ui.text` | date setpoint |
| `time` | `esp.param.mode` | `string` `HH:MM:SS` | `esp.ui.text` | time setpoint |
| `datetime` | `esp.param.mode` | `string` ISO 8601, or `int`/`int64`/`float` epoch seconds | `esp.ui.text` | text is parsed as UTC when it carries no zone |

Readability and writability follow the `properties` the parameter reports,
under the agreement rule; `button` only writes, as noted in
[section 4](#4-the-agreement-rule).

### Home Assistant domains with no entities

The domains below are not driven by firmware parameters. The integration
creates no entities for them and RainMaker need not report anything. They are
listed to show they were considered and excluded, not forgotten:

- Content or state provided by Home Assistant or other integrations:
  `update`, `scene`, `camera`, `image`, `weather`, `air_quality`,
  `device_tracker`, `person`, `sun`, `calendar`, `todo`, `geo_location`,
  `tag`.
- Voice and AI, which need an audio stream or a model rather than parameter
  reads and writes: `conversation`, `assist_satellite`, `stt`, `tts`,
  `wake_word`, `notify`, `image_processing`, `ai_task`.

Where one of these is required, use an automation or another integration
on the Home Assistant side rather than the RainMaker model. With the 25
implemented platforms and these 21 exclusions every Home Assistant entity
domain has an explicit decision. Home Assistant releases add domains, and new
ones are not covered automatically; extend this list when they appear.

## 12. Name avoidance

Mandatory rule: an extended type's `type` must not equal any of the names below. A
clash gives one type string two incompatible interpretations, and the
ambiguity is removed at naming time, never left to runtime.

1. The 21 `ESP_RMAKER_DEVICE_*` macros of `esp_rmaker_standard_types.h`. A
   clash means the type is officially defined and belongs in the standard
   model, copied from the official definition.
2. The nine device types the official documentation lists but the header does
   not define yet: `esp.device.dimmer`, `contact-sensor`, `motion-sensor`,
   `doorbell`, `security-panel`, `water-heater`, `set-top`, `remote`,
   `refrigerator`. A clash means the official side may add the type to the
   header at any time, and the extended definition would then be wrong.

Three types were renamed under this rule:

`esp.device.alarm-panel`, avoiding the official `esp.device.security-panel`.
Officially, Arm State is `esp.param.arm-state`, a bool with only disarmed and
armed. Here it is a five-state string (`disarmed`, `armed_home`,
`armed_away`, `armed_night`, `triggered`) to match `alarm_control_panel`.
The two are incompatible; under the same name, firmware written to the
official definition would be rejected by the agreement rule on `data_type` and
have no entity, and firmware written to this one would be unreachable from a
profile written to the official one. With different names they do not
interfere: a `security-panel` goes through a custom profile, an `alarm-panel`
through this file. The other four alarm parameters (Fire, Water, CO and
Burglary Alarm State) agree on both sides, read-only bools, and are reused.

`esp.device.water-heater-control`, avoiding the official
`esp.device.water-heater`. Officially the device has only Name and
Temperature, the current water temperature, read-only, which cannot support
`water_heater`; that needs a switch, a target temperature and an operation
mode. Here Power, Setpoint Temperature and Mode are added. This is a superset rather
than a conflict, but the type is renamed nevertheless: when the official side later adds
parameters to `water-heater`, their names may not match these.

`esp.device.remote-control`, avoiding the official `esp.device.remote`.
Officially Power, Media State, Media Control, App Selector, Input Selector,
Volume and Mute, an AV remote. Here Power and Activity, the `remote`
platform's activity remote. The parameter sets barely overlap.

Firmware implemented to the official documentation, reporting
`security-panel`, `water-heater` or `remote`, has no entities from these
files and needs a custom profile. A security panel's arm parameter converts
to Home Assistant values with `map: { false: disarmed, true: armed_away }`.

Two similar names that do not conflict, recorded so they are not re-checked:
`esp.device.sensor` (the official side has only
`esp.device.temperature-sensor` and no general sensor) and
`esp.device.binary-sensor` (the documentation has `contact-sensor` and
`motion-sensor`, neither in the header; the general type with the
`device_class` parameter covers both).

## 13. Maintenance

- The integration ships a byte-identical copy of the profile files in this
  directory as its built-in profiles, under `custom_components/esp_weaver/device_profiles/espressif/`.
  Maintainers copy changes across manually; the integration's
  `tools/check_shipped_profiles.py --repository <path>` reports any
  difference and `--sync` copies the repository's files over the shipped
  ones. Neither repository's CI performs the sync.
- Comments, including this file, and the display-only `vendor_label`,
  `vendor_labels`, `product_label` and `product_labels` fields do not enter a
  profile's content hash. Changes to any label field still change the display metadata
  in `index.json`; changes to `devices`, `services` or `model` change its
  content hash as well. Regenerate `index.json` after either kind of change
  with the repository's `tools/build_index.sh`, and commit the result on the
  same branch. CI checks that the committed index is current.
- Service-side decisions are recorded in the comment above each service in
  `service_layer.yaml`. When a rule applies to both sides, it is written here
  and referenced from there.
- When adding an extended type: check [section 12](#12-name-avoidance), use
  `model: "*"`, declare the type in exactly one file, and keep the file header
  layout consistent with the others.

## 14. The classic and neo directories

The reference profiles come in two sets, one per RainMaker SDK:

| Directory | For firmware built on | Measured against |
|-----------|-----------------------|------------------|
| `classic/` | ESP RainMaker (`esp-rainmaker`) | sections 1 to 13 |
| `neo/` | ESP RainMaker Neo | `esp-rainmaker-neo-firmware` at `bdc30927` (SDK 0.8.0): `esp_rmaker_standard_params.c` and the `light`, `fan`, `switch`, `temp_sensor` and `multi_device` examples |

Both hold the same 35 device types. The agreement rule of
[section 4](#4-the-agreement-rule) is the same for both sets, each against
its own firmware, which is why one file cannot serve both: a Neo light
reports `Light Mode` as 1-2, a classic one as 0-2.

### Names

The two files for one device type are one product. They have the same file
name, the same `vendor`, `product`, `model` and labels, and so the same ID;
they differ only in their directory:

| | `classic/` | `neo/` |
|---|---|---|
| File | `classic/fan.yaml` | `neo/fan.yaml` |
| `product` | `fan` | `fan` |
| `product_label` | `Fan` | `Fan` |
| `product_labels.zh-Hans` | `风扇` | `风扇` |
| `vendor`, `model` | `espressif`, `"*"` | the same |

The integration lists the product once (`Fan-*`) and, when it is selected,
downloads both files. It then scans for devices of both SDKs. The device
list does not show which SDK a device is built on; the integration determines it from
the mDNS service under which the device is discovered (`_esp_local_ctrl._tcp` for
classic, `_esp_rmaker_ctrl._tcp` for Neo) and checks the selected device
against the file in that SDK's directory: `neo/fan.yaml` for a Neo device,
`classic/fan.yaml` for a classic one.

Every vendor's files follow the same layout: a product file is in `classic/`
or `neo/`, and the repository accepts none directly under
`vendors/<vendor>/`. A product with a file in one directory only is for that
SDK's devices only.

### Where the two sets differ

A file in `neo/` starts as a copy of the `classic/` file for the same type;
only what Neo firmware reports differently is changed.

| Type | `classic/` | `neo/` | What Neo firmware reports |
|------|------------|--------|---------------------------|
| lightbulb, light | `Light Mode`: `bounds` 0-2, `map` with `0: unknown` | `bounds` 1-2, `map` of 1 and 2 only | `esp_rmaker_light_mode_param_create()` reports 1-2 (1 is HSV, 2 is CCT) |
| fan | `Speed`: `bounds` 0-5 | `bounds` 1-5 | the `fan` and `multi_device` examples report `Speed` as 1-5 |

Ten more files name some parameters by a shorter ID, as listed under
[Parameter IDs](#parameter-ids) below, and are otherwise the `classic/`
files. The remaining 22 are the same in both directories. Neo's SDK has
standard creation helpers for the switch, lightbulb, fan and temperature
sensor only; the other device types exist there as type names, so their
`neo/` files state what the `classic/` files do, under IDs Neo firmware can
have, until Neo firmware for them can be measured.

Two values a `neo/` file states are one of two that Neo's own helpers can
report. Firmware that reports the other one is not the reference product's
and has a profile of its own:

- `Light Mode` is written `ui_type: esp.ui.dropdown`, which the `light`
  example reports. `esp_rmaker_light_mode_param_create()` reports
  `esp.ui.hidden` instead when called with `ui_hidden` set.
- `Speed` is written `bounds` 1-5, which the `fan` and `multi_device`
  examples report after narrowing the range with
  `esp_rmaker_param_add_bounds()`. `esp_rmaker_speed_param_create()` alone
  reports 0-5.

### Parameter IDs

Neo's SDK creates a device, a service or a parameter only under an ID of 15
bytes at most and without a `.`: the ID is the NVS key the value is kept
under, and `.` separates IDs in a path. `esp_rmaker_param_create()` returns
`NULL` for any other ID. The classic SDK has no such limit, and the classic
reference firmware uses longer names, so a `neo/` file that kept them would
describe entities no Neo firmware can have. The `neo/` files name these
parameters by a shorter ID; the parameter `type`, the entity and its `key`
are the classic ones, so only the firmware's ID differs.

| File | `classic/` name | `neo/` ID |
|------|-----------------|-----------|
| air_conditioner, thermostat, water_heater_control | `Setpoint Temperature` | `Setpoint Temp` |
| alarm_panel | `Fire Alarm State`, `Water Alarm State`, `CO Alarm State`, `Burglary Alarm State` | `Fire Alarm`, `Water Alarm`, `CO Alarm`, `Burglary Alarm` |
| imu_gesture | `Gesture Confidence`, `Orientation Change` | `Confidence`, `Orient Change` |
| imu_gesture | `Clap Single Event`, `Clap Double Event`, `Clap Triple Event` | `Single Clap`, `Double Clap`, `Triple Clap` |
| low_power_sleep | `Wake Window Status` | `Wake Window` |
| sensor | `Ambient Temperature`, `Ambient Humidity` | `Ambient Temp`, `Ambient Humid` |
| sensor, humidity_sensor | `<reading>_min_threshold`, `<reading>_max_threshold` | `<reading>_min`, `<reading>_max` |
| sensor | `threshold_alarm_enabled` | `alarm_enabled` |
| tv | `Channel Relative` | `Channel Step` |
| zigbee_gateway | `Add_zigbee_device` | `Add_zigbee_dev` |

`<reading>` is `temp`, `humidity`, `illuminance`, `pressure`, `co2`, `voc`
or `pm25`. `CO Alarm State` fits the limit and is shortened with the three
zone alarms beside it, so that the four are named alike.

The repository's CI refuses a file under `neo/` that names a parameter, or
narrows a block to a device `name`, by an ID Neo firmware cannot have.

### The `indexed` flag

Neo has a property flag the classic SDK does not, `indexed`
(`PROP_FLAG_INDEXED`). It is compared like `read` and `write`
([section 4](#4-the-agreement-rule)): a profile for firmware that sets it on
a parameter writes `properties: [read, write, indexed]`, and a profile that
does not write it is not the profile of firmware that reports it.

No `neo/` file writes it, because no standard parameter helper and none of
the examples above sets it; they report `read`, `write` and storage flags.
The flag is set by a product's own code, so it belongs in that product's
own profile.

### The `int64` data type

Neo has a data type the classic SDK does not, `int64`. It is compared like
the others ([section 4](#4-the-agreement-rule)): a profile for firmware that
reports a parameter as `int64` writes `data_type: int64`, and one that writes
`int` is not the profile of that firmware. A `datetime` reads an `int64` as
epoch seconds, as it does an `int`.

No `neo/` file writes it. The one standard parameter of that type is the Time
service's `Timestamp` (`esp_rmaker_timestamp_param_create()`, present with
`CONFIG_ESP_RMAKER_NEO_TIME_CURRENT_TIME_PARAM`), which has no entity on
either SDK.

### What the reference files leave out

- `Dim` on a switch. `esp_rmaker_switch_device_create()` and the `switch`
  example give a switch `Power` only; `esp_rmaker_dim_param_create()` is
  used by the `matter_switch` example. `neo/switch.yaml` therefore maps
  `Power`, and firmware with a dimmer has a profile of its own.
- `Swing` on a fan. The `fan` and `multi_device` examples create it, as a
  boolean of type `esp.param.direction`. Neither `fan.yaml` declares it, so
  the fan is created without it.
- `esp.param.identify`, a write-only number of seconds, since a `button`
  writes `true`.
- A temperature in another unit. `esp_rmaker_temperature_param_create()`
  reports `unit: celsius`, and both `temperature_sensor.yaml` files state
  `°C`. Neo firmware that reports `unit: fahrenheit` is refused by the
  agreement rule on `unit` ([section 4](#4-the-agreement-rule)) rather than
  shown as °C, and has a profile stating `°F`.

A change that applies to both SDKs is made in both directories.
