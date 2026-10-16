# ESP-Weaver profile repository

The product profile repository for [ESP-Weaver](https://github.com/espressif/esp_weaver),
the Home Assistant integration for ESP RainMaker devices: one directory per
vendor, one YAML file per product, reviewed and merged by Espressif. When
adding a device in Home Assistant, the user picks "vendor › product" from
here (and from the built-in, local and downloaded copies on the machine).

The integration reads the repository as raw files from

- `https://raw.githubusercontent.com/espressif/esp-weaver-profiles/master/`

(`PROFILE_SOURCES` in the integration's `profiles/mirror.py`): `index.json`
at the root, then each product's file at the path the index gives.

## Layout

```
index.json                       generated; the only file the integration fetches to show the published list
docs/profile_format.md           the profile file format, canonical (docs/profile_format_zh.md in Chinese)
vendors/
  <vendor>/
    <product>.yaml               one file per product
tools/build_profile_index.py     self-contained profile validator and index generator
tools/profilelib/                version 1 schema, hash, product category, and index logic
tools/build_index.sh             runs the local index tool: --validate, --check, or write index.json
tools/ci/                        GitHub PR-index publishing and GitLab-to-GitHub mirroring
.github/workflows/               ci.yml (validate a pull request and check its index; check the index on master), profile_index.yml (a pull request's own index)
.gitlab-ci.yml                   the source repository's pipeline: check the index, lint, mirror to GitHub
requirements.txt                 what the tool and the linters need
```

Espressif's own products are here too, under `vendors/espressif/`, and this
is where they are edited. The integration also ships a copy of that directory
as `custom_components/esp_weaver/device_profiles/espressif/`, so that they
are listed on a Home Assistant that has never reached the repository. The
copy is kept byte-identical by hand: after a change is merged here, a
maintainer runs `tools/check_shipped_profiles.py --repository <path> --sync`
from the integration checkout and commits the result there. No CI performs
the sync or compares the copies across the two repositories - they merge
independently, and maintainers run the integration's
`tools/check_shipped_profiles.py` and `tools/check_profile_code_sync.py`
by hand against local checkouts when a change touches both. In the list the two copies are one line while they
are identical; once a change has been merged here and the integration not
yet released with it, that product shows two lines, marked `built-in` and
`repository`, and the user picks.

The file format — fields, id and language rules, the content hash and the
index — is specified in [`docs/profile_format.md`](docs/profile_format.md)
([中文](docs/profile_format_zh.md)). How the files under
`vendors/espressif/` are written, and the rules the integration applies
when reading any profile, are in
[`vendors/espressif/CONVENTIONS.md`](vendors/espressif/CONVENTIONS.md).

The `vendor` / `product` keys in the file must match the path
(`vendors/acme/light_p1.yaml` holds `vendor: acme`, `product: light_p1`); CI
checks.

The list shows each product as `product_label` and `model` joined by a dash (`Acme
smart light-P1`), and that line is all the user has to tell a vendor's products apart. So
within one vendor no two files may show the same line, and neither `product_label` nor
`model` may start or end with whitespace (a `model` of `"P1 "` fits no device,
since the firmware's model is compared byte for byte). CI checks both.

## A product YAML

```yaml
version: 1
vendor: acme                     # required; the vendor id: lowercase letters, digits, '_', '-' and '.',
                                 # starting with a letter or digit, and equal to the folder the file
                                 # sits in. Devices bind to this id, so never change it once
                                 # published; the display name goes in vendor_label instead.
vendor_label: "Acme"             # optional; the vendor name shown in the list (any language,
                                 # can change freely)
vendor_labels:                   # optional; localized vendor names, by Home Assistant language code
  zh-Hans: "Acme"
product: light_p1                # required; the product id: same rules, equal to the file name
                                 # without .yaml, and likewise never changed once published.
product_label: "Acme smart light" # optional; the name shown in the list; the model follows it
product_labels:                  # optional; localized product names, by language code
  zh-Hans: "Acme 智能灯"
model: "P1"                      # required: the model the devices report, byte for byte
devices:
  - type: esp.device.lightbulb
    entities:
      - platform: light
        name: "Light"
        key: light
        attributes:
          state:
            param: "Power"
            data_type: bool
            properties: [read, write]
services: []                     # optional; a service type declared here replaces the built-in
                                 # service layer for that type only
```

`model` is required and is compared byte for byte against what the
device reports; the field rules, including the `"*"` reference model, are
specified in [`docs/profile_format.md`](docs/profile_format.md), which
also specifies the top-level fields. The `devices` /
`services` blocks in detail (platforms and attribute fields) are in
esp_weaver's `docs/device_profiles_in_detail.md`. The 10 standard `esp.service.*`
come from the integration's built-in service layer and need not be
repeated in a product YAML.

## Submitting

1. Add or change a product YAML under `vendors/<vendor>/`. One product per
   file; do not touch another vendor's directory. Do not edit `index.json`.
2. Check the file as CI will: `tools/build_index.sh . --validate` (needs
   `python3` with `pip install -r requirements.txt`; all profile logic is
   included in this repository). Then run `tools/build_index.sh .` and
   commit the regenerated `index.json` together with your YAML - CI checks
   that the committed index is current. It fails on a schema error, `vendor`/`product`
   not matching the path, whitespace at an end of `product_label` or `model`, or two
   of your files showing the same name in the list. How to write the
   `devices` / `services` blocks is in the integration's
   `docs/device_profiles_in_detail.md`.
3. Open a pull request on GitHub. CI runs the same check on it, and
   publishes the pull request's own index for the integration to read (next
   section).
4. Espressif's review covers format compliance, no executable content, and no
   changes outside your own directory. Whether the mapping is right is the
   vendor's responsibility.
5. The maintainer brings the pull request into a branch of the source
   repository on GitLab, regenerates `index.json` there by hand with
   `tools/build_index.sh .`, commits it on the same branch, and merges
   after CI passes. The mirror carries the result to `master` on GitHub.
   The product is in the integration's list from then on: the list
   refreshes its index each time it opens.

### How the index is kept current

Whoever changes a profile - a vendor on a GitHub pull request, a
maintainer on GitLab - runs `tools/build_index.sh .` and commits the
resulting `index.json` together with the change. CI never regenerates
it; both pipelines run `tools/build_index.sh . --check`, and a stale or
missing index fails the pipeline and prevents the GitLab mirror from
updating GitHub.

This repository is self-contained: `tools/profilelib/` is a byte-for-byte
copy of the integration's version 1 profile logic (`schema`, `product`,
`index`) and needs only PyYAML and voluptuous, so validation and the
content hash are computed here, without Home Assistant or an ESP-Weaver
checkout. No CI compares the two copies across repositories; a change to
the profile logic must land in both, in either order, and maintainers
verify the copies are identical by hand with the integration's
`tools/check_profile_code_sync.py` before merging it. What the hash
covers and what the index contains are specified in
[`docs/profile_format.md`](docs/profile_format.md#content-hash-and-the-index);
any change to them must regenerate `index.json` when its bytes change.

### Trying it before it is merged

A pull request's products are prepared for the integration to list instead
of the published index, so that - once the integration's pull-request field
is enabled (below) - a vendor can adjust the YAML and try it on real devices
in the same loop, with nothing to do beyond pushing. On each push the pull request's CI
(`.github/workflows/profile_index.yml`) builds `index.json` for the pull
request's files with this same tool and publishes it on the `ci-indexes`
branch of `espressif/esp-weaver-profiles` as `pr-<number>/index.json`,
naming the fork and the commit it was built from. Nothing there is merged
anywhere; the directory is removed when the pull request closes.

The mechanism for reading that index is in the integration, but the field
for it - the pull request number (`123`, `#123` or its GitHub URL) on the
first step of **Add device** - is not shown in the current release
(`REPOSITORY_SOURCE_FIELD_ENABLED` is off in the integration), so a vendor
cannot yet pick a pull request from the user interface. When the field is
enabled, Home Assistant reads that `index.json`, lists its products, and
downloads a product's file - by the commit the index names, from the fork -
when the product is picked, exactly as it does with the published
repository. A file CI refused is refused on the form with CI's words. What
is typed is kept in `.storage/esp_weaver.repository` and shown in the field
next time; the list says at the top which pull request, at which commit, it
is read from, and each start, `esp_weaver.reload` and each opening of the
list read the index again, so a push shows up once its checks finish.
Clearing the field returns to the published index. The index is read
through GitHub's API, which allows an anonymous client 60 calls an hour,
one per read; past that it is read as a raw file, which may lag a few
minutes.
