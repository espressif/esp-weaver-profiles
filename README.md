# ESP-Weaver profile repository

The product profile repository for [ESP-Weaver](https://github.com/espressif/esp_weaver),
the Home Assistant integration for ESP RainMaker devices: one directory per
vendor, one YAML file per product, reviewed and merged by Espressif. When
adding a device in Home Assistant, the user selects the vendor and then the product from
this repository (and from the built-in, local and downloaded copies on the machine).

The integration reads the repository as raw files from

- `https://raw.githubusercontent.com/espressif/esp-weaver-profiles/main/`

(`PROFILE_SOURCES` in the integration's `profiles/mirror.py`): `index.json`
at the root, then each product's file at the path the index gives.

## Layout

```
index.json                       generated; the only file the integration fetches to show the published list
docs/profile_format.md           the profile file format, canonical (docs/profile_format_zh.md in Chinese)
vendors/
  <vendor>/
    classic/<product>.yaml       a product's file for ESP RainMaker devices
    neo/<product>.yaml           the same product's file for ESP RainMaker Neo devices
tools/build_index.sh             runs aioespweaver's profile validator and index tool (--validate, --check, or write index.json)
tools/ci/                        GitLab-to-GitHub mirroring, doc-example, package, and changelog checks
.github/workflows/               ci.yml (validate a pull request and check its index; check the index on main; build the package), release.yml (publish new versions on main to PyPI and create the GitHub tag and Release)
.gitlab-ci.yml                   the source repository's pipeline: check the index, lint, mirror the default branch to GitHub main
requirements.txt                 validation tool (aioespweaver) and linter dependencies
pyproject.toml                   name and version of the Python package the repository is released as
CHANGELOG.md                     release notes per version (read by release.yml)
esp_weaver_profiles/             that package's module: the paths of the files, no logic
```

Espressif's own products are also in this repository, under `vendors/espressif/`,
which is where they are edited. They reach the integration through the
`esp-weaver-profiles` PyPI package, so they are listed on a Home Assistant
instance that has never accessed the repository. In the list the built-in copy
and the online repository are shown as one line while they are identical; once a
change has been merged here and the integration has not yet bumped its
`esp-weaver-profiles` pin, that product is shown as two lines, marked `built-in`
and `online`, and the user selects one.

The file format - fields, ID and language rules, the content hash and the
index - is specified in [`docs/profile_format.md`](docs/profile_format.md)
([中文](docs/profile_format_zh.md)). How the files under
`vendors/espressif/` are written, and the rules the integration applies
when reading any profile, are in
[`vendors/espressif/CONVENTIONS.md`](vendors/espressif/CONVENTIONS.md).

The `vendor` / `product` keys in the file must match the path
(`vendors/acme/classic/light_p1.yaml` contains `vendor: acme`,
`product: light_p1`); CI checks this.

Every product file is placed in one of two directories inside its vendor's
directory, according to the SDK its firmware is built on: `classic/` for ESP
RainMaker devices, `neo/` for ESP RainMaker Neo devices. A YAML file directly
under the vendor directory (`vendors/acme/light_p1.yaml`) is not accepted, and
neither is any other directory; CI rejects both.

A product with firmware on both SDKs has one file in each directory, as
`vendors/espressif/` does: `classic/fan.yaml` and `neo/fan.yaml`, with the
same `product` (`fan`) and the same label. Where the firmware reports the same
on both SDKs, the two files have the same content. The directory is not part
of the ID; it indicates which SDK's devices a file is for. The integration
lists the two as one product, downloads both when the product is selected,
discovers devices of both SDKs, and checks the selected device against the
file in its SDK's directory. A product with a file in one directory only is
available for that SDK's devices only.

The list shows each product as `product_label` and `model` joined by a hyphen (`Acme
smart light-P1`), and that line is the only information by which the user distinguishes a vendor's products. Therefore,
within one vendor no two files may show the same line, and neither `product_label` nor
`model` may start or end with whitespace (a `model` of `"P1 "` matches no device,
since the firmware's model is compared byte for byte). CI checks both.

## A product YAML

```yaml
version: 1
vendor: acme                     # required; the vendor ID: lowercase letters, digits, '_', '-' and '.',
                                 # starting with a letter or digit, and equal to the name of the
                                 # vendor's directory. Devices bind to this ID, so do not change it
                                 # once published; the display name goes in vendor_label instead.
vendor_label: "Acme"             # optional; the vendor name shown in the list (any language,
                                 # may be changed at any time)
vendor_labels:                   # optional; localized vendor names, by Home Assistant language code
  zh-Hans: "Acme"
product: light_p1                # required; the product ID: same rules, equal to the file name
                                 # without .yaml; likewise, do not change it once published.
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

1. Add or change a product YAML under `vendors/<vendor>/classic/` or
   `vendors/<vendor>/neo/`. One product per file; do not modify another
   vendor's directory. Do not edit `index.json` manually.
2. Validate the file as CI does: `tools/build_index.sh . --validate` (requires
   Python 3.14+ with `pip install -r requirements.txt`, which installs
   [`aioespweaver`](https://github.com/espressif/aioespweaver)). Then run
   `tools/build_index.sh .` and commit the regenerated `index.json` together
   with your YAML - CI checks that the committed index is current. It fails on
   a schema error, a file outside `classic/` and `neo/`, `vendor`/`product` not
   matching the path, whitespace at an end of `product_label` or `model`, or
   two of your files showing the same name in the list. How to write the
   `devices` / `services` blocks is described in the integration's
   `docs/device_profiles_in_detail.md`.
3. Open a pull request on GitHub. CI runs the same validation and index checks.
4. Espressif's review covers format compliance, no executable content, and no
   changes outside your own directory other than the regenerated `index.json`. The correctness of the mapping is the
   vendor's responsibility.
5. The maintainer imports the pull request into a branch of the source
   repository on GitLab, regenerates `index.json` there manually with
   `tools/build_index.sh .`, commits it on the same branch, and merges
   after CI passes. The mirror publishes the result to `main` on GitHub.
   The product is in the integration's list from then on: the list
   refreshes its index each time it opens.

### How the index is kept current

Whoever changes a profile - a vendor in a GitHub pull request, or a
maintainer on GitLab - runs `tools/build_index.sh .` and commits the
resulting `index.json` together with the change. CI never regenerates
it; both pipelines run `tools/build_index.sh . --check`, and a stale or
missing index fails the pipeline and prevents the GitLab mirror from
updating GitHub.

Validation, content hashing, and index generation come directly from
[`aioespweaver`](https://github.com/espressif/aioespweaver) (pinned in
`requirements.txt`), the same library ESP-Weaver runs at runtime, without
needing Home Assistant. The `esp-weaver-profiles` PyPI package itself remains
data-only (`dependencies = []`). What the hash covers and what the index
contains are specified in
[`docs/profile_format.md`](docs/profile_format.md#content-hash-and-the-index);
any change to them must regenerate `index.json` when its bytes change.

## Releases

Merging a new version in `pyproject.toml` to the default branch publishes the
repository to PyPI as the `esp-weaver-profiles` package and creates the matching
`v<version>` GitHub tag and Release: `index.json` and the product files under
`vendors/` as they are at that commit, and no code beyond the paths to them:

```python
from esp_weaver_profiles import INDEX_FILE, ROOT, VENDORS_DIR
```

A product's file is `ROOT / path`, with `path` as the index gives it.

A maintainer makes a release in one merge request:

1. Bump `version` in `pyproject.toml` and add the matching `## <version> - <date>`
   section to `CHANGELOG.md`.
2. Merge the change to GitLab's default branch. The mirror pushes it to `main`
   on GitHub, where `.github/workflows/release.yml` checks that the version is
   not yet on PyPI, verifies `CHANGELOG.md`, `index.json` and the built wheel,
   publishes the source distribution and the wheel to PyPI, and creates the
   `v<version>` tag and GitHub Release from `CHANGELOG.md`. Pushes that do not
   bump `pyproject.toml` are skipped automatically.

A release does not change what the integration reads from `main`. To build
and check the package locally:

```sh
python -m build
python -m venv /tmp/wheel-venv
/tmp/wheel-venv/bin/pip install dist/*.whl
/tmp/wheel-venv/bin/python tools/ci/check_package.py
```
