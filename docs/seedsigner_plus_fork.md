# SeedSigner Plus fork

This document describes what this fork of
[SeedSigner](https://github.com/SeedSigner/seedsigner) changes, how images are built from
it, and how it is kept in sync with upstream.

This is an **unofficial** fork. Upstream SeedSigner remains authoritative.

---

## What this fork changes

Exactly one behavioural change: **the default display configuration**.

Upstream defaults the `display_config` setting to the 240x240 ST7789 display hat.
SeedSigner Plus hardware uses a 320x240 ST7789 panel. Upstream has supported that panel
since v0.8.6, but you have to select it manually — which, without persistent settings
enabled, has to be redone on every boot.

This fork changes the `default_value` of that one `SettingsEntry`:

```
src/seedsigner/models/settings_definition.py

-  default_value=SettingsConstants.DISPLAY_CONFIGURATION__ST7789__240x240
+  default_value=SettingsConstants.DISPLAY_CONFIGURATION__ST7789__320x240
```

That is the whole functional change. Everything else in the fork is tests, version
identification, and documentation.

### What it deliberately does *not* do

* It does not enable persistent settings by default.
* It does not create or write a `settings.json` at image-build time or at startup.
* It does not bypass or special-case the settings system.
* It does not hard-code 320x240 anywhere in the rendering code.
* It does not add, copy, or modify any display driver.
* It does not remove support for the 240x240 display.

### Why changing the default is sufficient

`Settings.get_instance()` seeds its state from `SettingsDefinition.get_defaults()` and only
*then* overlays a persisted `settings.json`, if one exists:

```
src/seedsigner/models/settings.py

settings._data = SettingsDefinition.get_defaults()
if os.path.exists(Settings.SETTINGS_FILENAME):
    ...
```

So on a clean boot with no settings file — which is the normal, stateless SeedSigner case,
since persistent settings default to disabled — the default value *is* the effective value.

From there:

1. `Renderer.initialize_display()` reads `display_config` and parses the string
   `"st7789_320x240"` into display type `st7789`, width `320`, height `240`.
2. `DisplayDriverFactory.instantiate_display_driver("st7789", 320, 240)` selects the
   `st7789_mpy` driver and constructs it with the panel's native portrait dimensions
   (240x320).
3. The driver applies its 90° rotation, presenting a 320x240 landscape surface.
4. The renderer sizes its canvas to `disp.width` x `disp.height`, and the GUI components
   lay themselves out against `renderer.canvas_width` / `canvas_height`.

Steps 1-4 are all upstream code, unchanged.

The setting remains visible and editable at **Settings > Advanced > Hardware > Display
type**, so an advanced user can still switch displays at runtime. With persistence
disabled, a reboot returns to this fork's 320x240 default.

---

## Version identification

Fork releases are versioned `<upstream version>-plus.<n>`, e.g. `0.8.7-plus.1`.

| Location | Value | Why |
| --- | --- | --- |
| `Controller.VERSION` | `0.8.7-plus.1` | The version the device displays (screensaver). |
| `pyproject.toml` | `0.8.7+plus.1` | Must be a valid PEP 440 version, because the OS build runs `pip install -e .`. `0.8.7-plus.1` is not; `0.8.7+plus.1` is the equivalent local-version form. |
| git tag | `0.8.7-plus.1` | Also determines the built image's filename (see below). |

No other version handling is touched, so reproducible builds and the upstream CI workflow
continue to work unmodified.

---

## Building an image

This fork uses the upstream [seedsigner-os](https://github.com/SeedSigner/seedsigner-os)
reproducible build process unmodified. The only difference from the upstream instructions
is that `--app-repo` points at this fork.

```bash
git clone --recursive https://github.com/SeedSigner/seedsigner-os.git
cd seedsigner-os

# Match the seedsigner-os release to the upstream SeedSigner version this fork is based on
git checkout v0.8.7
git submodule update --init --recursive

export DOCKER_DEFAULT_PLATFORM=linux/amd64
export BOARD_TYPE=pi0
export FORK_TAG=0.8.7-plus.1

SS_ARGS="--$BOARD_TYPE --app-repo=https://github.com/paulscode/seedsigner.git --app-branch=$FORK_TAG" \
  docker compose up --force-recreate --build
```

`build.sh` names the output after the app branch/tag it was given, so this produces:

```
images/seedsigner_os.0.8.7-plus.1.pi0.img
```

and prints its SHA-256 on completion. Builds take roughly 25 minutes to 2.5 hours and need
20-30 GB of free disk.

The exact source commit, build command, output filename, and SHA-256 for each published
image are recorded in that image's
[GitHub Release](https://github.com/paulscode/seedsigner/releases).

`pi0` is the correct target for SeedSigner Plus (Raspberry Pi Zero v1.3). Other board
targets from the upstream table work the same way, but are not what this fork is for.

---

## Keeping the fork up to date

The goal is to keep the customization small enough that it never meaningfully conflicts.

**Structure:**

* `upstream` = `https://github.com/SeedSigner/seedsigner.git` (authoritative)
* `origin` = `https://github.com/paulscode/seedsigner.git` (this fork)
* One branch per upstream release: `plus-default-display-v<version>`
* One tag per fork release: `<upstream version>-plus.<n>`

**When upstream publishes a new release:**

```bash
git fetch upstream --tags

# Branch from the new upstream tag
git checkout -b plus-default-display-v<new-version> <new-version>

# Replay this fork's commits onto it
git cherry-pick <default-display-commit> <tests-commit> <version-commit> <docs-commit>
```

Only the first commit touches shared code, and it touches a single line in
`src/seedsigner/models/settings_definition.py`. It will conflict only if upstream edits
that same `SettingsEntry` — most likely because upstream changed its own default or
renamed the constants. In either case the resolution is obvious: keep
`DISPLAY_CONFIGURATION__ST7789__320x240` as the `default_value`.

Then:

1. Bump `Controller.VERSION` to `<new-version>-plus.1` and `pyproject.toml` to
   `<new-version>+plus.1`.
2. Run the test suite. `tests/test_display_default.py` is the guard — it asserts the
   default value, that the other display options survive, that the setting is still
   reachable in the UI, and that the default actually resolves to an ST7789 at 320x240.
   If upstream restructures display handling, that file is where it will show up.
3. Push the branch, tag `<new-version>-plus.1`, build the `pi0` image, and publish a
   release with the image and its SHA-256.

If upstream ever ships a first-class way to select a hardware profile at build time, or
makes the Plus display the default itself, this fork should be retired rather than carried
forward.

### Running the tests

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt -r tests/requirements.txt setuptools
pip install -e .

git submodule update --init --recursive
python setup.py compile_catalog   # required, or the l10n tests fail

pytest
```
