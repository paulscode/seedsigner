# SeedSigner Plus fork

This document describes what this fork of
[SeedSigner](https://github.com/SeedSigner/seedsigner) changes and why, how its branches
are organised, how to test it, how images are built and released, and how it is kept in
sync with upstream.

This is an **unofficial** fork. Upstream SeedSigner remains authoritative.

This document is for people who work on the fork. Questions from people who use the device are
answered in [seedsigner_plus_faq.md](seedsigner_plus_faq.md).

---

## What this fork changes

| Change | Files |
| --- | --- |
| Default display is the 320x240 ST7789 panel | `src/seedsigner/models/settings_definition.py` |
| Default camera rotation is 0 | `src/seedsigner/models/settings_definition.py` |
| Signing names the hash type the PSBT declares when it is `SIGHASH_ALL` with or without the unified opt-in bit, shows that type on the approval screen, and checks every signature against it before the signed QR is shown | `src/seedsigner/models/psbt_parser.py`, `src/seedsigner/views/psbt_views.py`, `src/seedsigner/gui/screens/psbt_screens.py`, `l10n/messages.pot` |
| `embit` comes from a fork that implements that signature hash | `requirements.txt`, and separately the OS build (see [Building an image](#building-an-image)) |
| UR2 animated QR decoding rejects parts claiming more than 10,000 fragments. Carried from upstream PR [#970](https://github.com/SeedSigner/seedsigner/pull/970); drop it once upstream merges that | `src/seedsigner/helpers/ur2/fountain_decoder.py`, `tests/test_ur2_decoder.py` |

Everything else in the fork is tests, version identification, and documentation. To see
the whole delta against the upstream release the fork is based on:

```bash
git diff 0.8.8..plus -- src requirements.txt pyproject.toml
```

## Hardware defaults

Two `SettingsEntry.default_value`s:

```
- default_value=SettingsConstants.DISPLAY_CONFIGURATION__ST7789__240x240
+ default_value=SettingsConstants.DISPLAY_CONFIGURATION__ST7789__320x240

- default_value=SettingsConstants.CAMERA_ROTATION__180
+ default_value=SettingsConstants.CAMERA_ROTATION__0
```

### `display_config`: 240x240 -> 320x240

Upstream defaults to the 240x240 ST7789 display hat. SeedSigner Plus uses a 320x240 ST7789
panel. Upstream has supported that panel since v0.8.6, but you have to select it manually —
which, without persistent settings enabled, has to be redone on every boot.

### `camera_rotation`: 180 -> 0

The Plus camera is mounted 180° from the orientation upstream assumes, so upstream's
default renders the preview upside down.

Note that this setting is a **rotation**, not a flip — there is no mirror/vertical-flip
option in SeedSigner. `Camera` renders each frame with:

```python
# src/seedsigner/hardware/camera.py
Image.open(stream).rotate(90 + self._camera_rotation)
```

so upstream's `180` produces an effective 270° and this fork's `0` produces an effective
90° — exactly 180° apart, which is what turns the image right side up.

### What the hardware defaults deliberately do *not* do

* It does not enable persistent settings by default.
* It does not create or write a `settings.json` at image-build time or at startup.
* It does not bypass or special-case the settings system.
* It does not hard-code 320x240 anywhere in the rendering code, or a rotation anywhere in
  the camera code.
* It does not add, copy, or modify any display driver or camera handling.
* It does not remove support for the 240x240 display, or for any camera rotation.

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

Both settings remain visible and editable — at **Settings > Advanced > Hardware > Display
type** and **Settings > Advanced > Camera rotation** — so an advanced user can still change
either at runtime. With persistence disabled, a reboot returns to this fork's defaults.

That also makes it easy to confirm the right values on real hardware without rebuilding an
image: change the setting in the menu, check the result, and reboot to discard it.

---

## Replay protection: the unified opt-in signature hash

Bitcoin's mainnet split in August 2026. A signature made the ordinary way is valid under
both sets of rules, so a transaction signed for one chain can be replayed on the other.
The unified opt-in signature hash (hash type bit `0x20`,
[Bitcoin Knots PR #357](https://github.com/bitcoinknots/bitcoin/pull/357)) commits to a
message a pre-fork node cannot reconstruct, so a signature that opts in is invalid there.

The work is split between two repositories:

* **[paulscode/embit](https://github.com/paulscode/embit/tree/unified-sighash-v0.8.0)**,
  branch `unified-sighash-v0.8.0`, computes the signature hash. It is embit v0.8.0 plus
  the algorithm for bare/P2SH, segwit v0, taproot key path and tapscript inputs.
* **This repo** asks for it. `PSBTParser.sighash_type()` reads the hash type the PSBT's
  inputs declare, and `PSBTFinalizeView` passes it to `psbt.sign_with(...)`.

The device does not decide to opt in. If the PSBT declares no hash type, or its inputs
disagree, `sighash_type()` returns `SIGHASH.DEFAULT` and embit signs with its default,
exactly as upstream does. A wallet has to build the PSBT asking for the opt-in;
[Sparrow (BLAKE2b)](https://github.com/paulscode/sparrow/releases) does.

Opting in must not widen which hash types get signed. `sighash_type()` only ever names
a type on `PSBTParser.SIGNABLE_SIGHASH_TYPES`: undeclared, taproot's `DEFAULT`,
`SIGHASH_ALL`, and `ALL` with the opt-in bit (`0x21`). `NONE`, `SINGLE`, `ANYONECANPAY`
and a bare `0x20` are never signed: the screens the user approves describe every input
and output, and those hash types leave some of them out of the signature.
`sighash_type()` must never return `None`, which embit reads as "sign each input with
whatever it declares". Release `0.8.7-plus.3` did forward the declared type and signed
such PSBTs; `plus.1` and `plus.2` predate the sighash work and were not affected.

Around that, `PSBTFinalizeView` does four more things:

* **Refuses what it cannot describe.** If an input this seed holds declares a type the
  device will not sign, or the inputs would be signed with different types,
  `PSBTUnsignableSighashView` says so and nothing is signed. Upstream would sign the
  inputs it can and skip the rest.
* **Names the hash type on the approval screen**: "Unified sighash (0x21)" or "Standard
  sighash (0x01)". A host that strips the opt-in from a PSBT therefore produces a
  visibly different screen.
* **Signs a copy and reads the result back.** Every signature the call added must carry
  the hash type byte that was shown, or `PSBTUnsignableTransactionView` is shown and no
  QR is produced.
* **Keeps the declared hash type through `trim()`** on inputs that are not finalized, so
  a multisig co-signer reading this device's output signs the same message.

This hardening, and the embit changes it relies on, come from
[privkeyio/seedsigner](https://github.com/privkeyio/seedsigner/tree/unified-sighash) and
[privkeyio/embit](https://github.com/privkeyio/embit/tree/unified-sighash-v0.8.0), where
the unified sighash work for both projects is developed. The three source files above
match privkeyio's branch at `3a517ca3`. paulscode/embit's branch is privkeyio's tag
`v0.8.0-unified-sighash.4` plus one commit of its own, which is not sighash work: it
checks the leaf hash count of a taproot derivation field against the field's length,
where stock embit builds a list of whatever size a short PSBT claims and runs the device
out of memory. Check both when updating, and drop that commit if embit fixes it.
`tests/test_flows_unified.py` and `tests/test_psbt_parser_unified.py` hold all of this
in place.

How this is verified, including the scripts that need a Bitcoin Knots regtest node, is in
[tests/unified/README.md](../tests/unified/README.md).

---

## Version identification

Fork releases are versioned `<upstream version>-plus.<n>`, e.g. `0.8.8-plus.1`. Both of
these must agree for a release:

| Location | Value | Why |
| --- | --- | --- |
| git tag | `0.8.8-plus.1` | The version the device displays, and the built image's filename (see below). |
| `version` in `pyproject.toml` | `0.8.8+plus.1` | Must be a valid PEP 440 version, or setuptools refuses to run, and the OS build runs `python3 setup.py compile_catalog`. `0.8.8-plus.1` is not valid; `0.8.8+plus.1` is the equivalent local-version form. |

Since upstream 0.8.8 there is no version string in the source. `Controller.VERSION` is
gone; `src/seedsigner/helpers/version.py` reads the version from git, and the OS build
runs `tools/write_versionfile.py` to freeze it into `src/seedsigner/version.json`, the
only thing the device reads. Two consequences:

* **Build release images from the tag**, with `--app-branch=<tag>` as shown under
  [Building an image](#building-an-image). The version name is the branch name if there
  is one, so an image built from the `plus` branch calls itself `plus`. Built from the
  tag, it shows `v0.8.8-plus.1` on the opening screen.
* **Put exactly one tag on the release commit.** The version is read with
  `git tag --points-at`, and a second tag on the same commit (a release candidate, say)
  ends up in the version name too.
* **The OS builder must be based on seedsigner-os 0.8.8 or later.** An older builder
  never writes `version.json`, and the app raises at startup without it.

Settings → Version also shows the repo owner (`paulscode`) and the commit, because the
image is not an upstream release. That is upstream's behaviour and is left alone.

---

## Branches

| Branch | Role |
| --- | --- |
| `plus` | The fork. Default branch. Always the latest released fork code plus whatever is merged for the next release. |
| `dev` | Untouched mirror of upstream's `dev`. Never commit to it. |
| `feature/<name>` | Short-lived, cut from `plus`, merged back and deleted. |
| `main`, `0.8.7`, `0.5.0`, ... | Inherited from upstream. Not used by the fork. |

Versions live in tags (`0.8.8-plus.1`), not in branch names. Upstream's own release tags
(`0.8.8`) are in this repo too.

---

## Running the tests

```bash
sudo apt-get install libzbar0

python3 -m venv .venv && source .venv/bin/activate
# These three files are hash-locked. Nothing unhashed can share their pip invocation.
pip install -r requirements.txt -r tests/requirements.txt -r l10n/requirements-l10n.txt
pip install -e .

git submodule update --init src/seedsigner/resources/seedsigner-translations
python setup.py compile_catalog   # required, or the l10n tests fail

pytest
```

The same suite runs on GitHub for every push and pull request
(`.github/workflows/tests.yml`).

Two test files guard the fork's own changes:

* `tests/test_plus_defaults.py` asserts both default values, that the other display and
  rotation options survive, that both settings are still reachable in the UI, that the
  display default resolves to an ST7789 at 320x240, and that the camera default lands 180°
  from upstream's. If upstream restructures display or camera handling, this is where it
  shows up.
* `tests/unified/test_vectors.py` and `tests/test_flows_unified.py` check the installed
  embit against 166 cross-implementation vectors and drive the whole signing flow with a
  PSBT that requests the opt-in. `tests/test_flows_unified.py` and
  `tests/test_psbt_parser_unified.py` also check that no hash type other than
  `SIGHASH_ALL`, with or without the opt-in bit, gets signed, and that the approval
  screen names what is signed. If these fail, first check which embit is installed.

---

## Building an image

An image is built from three repositories:

| Repo | Ref | What it supplies |
| --- | --- | --- |
| [paulscode/seedsigner](https://github.com/paulscode/seedsigner) (this one) | a release tag, e.g. `0.8.8-plus.1` | The application |
| [paulscode/seedsigner-os](https://github.com/paulscode/seedsigner-os) | branch `unified-sighash` | The OS builder: upstream seedsigner-os `0.8.8` with the embit package repointed |
| [paulscode/embit](https://github.com/paulscode/embit) | a commit pinned by the OS builder | The signing library |

> **`requirements.txt` in this repo does not decide which embit is on the device.** The OS
> build deletes it and installs embit as a system package, from
> `opt/external-packages/python-embit/python-embit.mk` in seedsigner-os.
> `requirements.txt` only governs tests and local development. The two pins must name the
> same embit commit.

Build one board at a time:

```bash
git clone --recursive https://github.com/paulscode/seedsigner-os.git
cd seedsigner-os
git checkout unified-sighash
git submodule update --init --recursive

export DOCKER_DEFAULT_PLATFORM=linux/amd64
export FORK_TAG=0.8.8-plus.1
export BOARD_TYPE=pi0        # then again with pi02w

SS_ARGS="--$BOARD_TYPE --app-repo=https://github.com/paulscode/seedsigner.git --app-branch=$FORK_TAG" \
  docker compose up --force-recreate --build
```

`build.sh` names the output after the app branch/tag it was given and prints its SHA-256:

```
images/seedsigner_os.0.8.8-plus.1.pi0.img
```

A build takes roughly an hour per board and needs 20-30 GB of free disk.

| Board target | Hardware |
| --- | --- |
| `pi0` | Pi Zero, Pi Zero W. SeedSigner Plus on a Pi Zero v1.3 uses this. |
| `pi02w` | Pi Zero 2 W, Pi 3 |

These are different architectures (ARMv6 and ARMv8); the images are not interchangeable.

The "Build" GitHub workflow in this repo (`.github/workflows/build.yml`) is upstream's. It
builds against upstream seedsigner-os, so its images contain stock embit and no replay
protection. Do not use it for releases.

---

## Publishing a release

1. On `plus`, set the new version in `pyproject.toml`
   (see [Version identification](#version-identification)). Commit.
2. Run the tests.
3. Tag and push:
   ```bash
   git tag -a 0.8.8-plus.2      # annotated, like the earlier release tags
   git push origin plus 0.8.8-plus.2
   ```
4. Tag the OS builder with the same name, so the release notes can cite a ref that
   later rebases of `unified-sighash` do not move:
   ```bash
   git -C ../seedsigner-os tag -a 0.8.8-plus.2 unified-sighash
   git -C ../seedsigner-os push origin 0.8.8-plus.2
   ```
   Then build the `pi0` and `pi02w` images from the app tag, as above.
5. Write and sign the checksums. Signing needs the maintainer's GPG key
   (`FF76 D484 3EBD 7FA0 6D92  DC0C B8AB 7B8E 7E28 0E1A`):
   ```bash
   cd images
   sha256sum seedsigner_os.0.8.8-plus.2.*.img > SHA256SUMS
   gpg --detach-sign --armor --output SHA256SUMS.asc SHA256SUMS
   ```
6. Create the GitHub release from the tag, with both images, `SHA256SUMS` and
   `SHA256SUMS.asc` attached:
   ```bash
   gh release create 0.8.8-plus.2 --repo paulscode/seedsigner --verify-tag \
     --title "0.8.8-plus.2 — SeedSigner Plus (unofficial fork)" --notes-file notes.md \
     seedsigner_os.0.8.8-plus.2.*.img SHA256SUMS SHA256SUMS.asc
   ```
   Follow the previous release's notes for the format: the unofficial-fork warning first,
   then what changed, which image is for which board, how to verify, and the exact app
   tag, embit commit and seedsigner-os ref the images were built from.

---

## The questions and answers

[seedsigner_plus_faq.md](seedsigner_plus_faq.md) is the fork's user-facing FAQ, linked from the
README. Like the README it is entirely the fork's, so it never conflicts with upstream. Add a
question when one comes up more than once, under the section it belongs to, and add it to the list
at the top of the file. Write for someone who uses the device and does not read code. Link to a
question by its heading anchor; the README does, so if you reword a heading,
search for its old anchor.

Its screenshots are in `docs/img/plus_faq/`. They are the real screens, produced by upstream's
screenshot generator, which renders at 240x240 unless told otherwise. To render at the Plus's
size:

```bash
# Temporary: do not commit this change. Upstream owns the file.
sed -i 's/renderer.canvas_width = 240/renderer.canvas_width = 320/' tests/screenshot_generator/utils.py
pytest tests/screenshot_generator/generator.py --locale en
git checkout tests/screenshot_generator/utils.py
```

The images land in `seedsigner-screenshots/en/`, grouped by the module the View is in. Copy the
ones you need into `docs/img/plus_faq/` under a name that says what the screen is, then delete the
rest; `seedsigner-screenshots` is a submodule path, so restore it with
`git checkout -- seedsigner-screenshots` afterwards.

Three of the screens in the FAQ are not what the generator renders from a development checkout,
and need a temporary edit to `tests/screenshot_generator/generator.py` as well:

* The opening and Version screens show the checkout's branch. Change the values in
  `mock_version_to_most_recent_release` to the release's name, `paulscode`, and its commit.
* "Unified sighash (0x21)" needs a `PSBTFinalizeView` entry whose context manager patches
  `PSBTParser.screen_sighash_type` to return `(0x21, None)`.
* The second "Cannot Sign" screen needs a `PSBTUnsignableSighashView` entry with
  `dict(reason="mixed")`.

Retake a screenshot when its screen changes. After an upstream merge, the change, descriptor and
warning screens are the ones to compare.

## Changing embit

When the signing library needs to change:

1. Commit to [paulscode/embit](https://github.com/paulscode/embit) on
   `unified-sighash-v0.8.0`. That branch is based on embit **v0.8.0**, not embit master;
   master rejects this repo's test fixtures.
2. Put the new commit hash in this repo's `requirements.txt`, together with the sha256
   of that commit's archive (`curl -sL https://github.com/paulscode/embit/archive/<commit>.tar.gz | sha256sum`),
   and run the tests. The file is hash-locked, so embit is pinned as a source archive
   and not a `git+` URL, which pip cannot hash-check.
3. Put the same hash in seedsigner-os, in
   `opt/external-packages/python-embit/python-embit.mk` (`PYTHON_EMBIT_VERSION`), and
   regenerate the checksum in `python-embit.hash` with the command given in that file.

---

## Keeping the fork up to date

```bash
git remote add upstream https://github.com/SeedSigner/seedsigner.git   # once
git fetch upstream --tags

# Refresh the mirror of upstream's dev, and publish upstream's new release tag so that
# `git diff <new-version>..plus` works from a clone of this repo. Name the tag in full:
# upstream also has branches called 0.8.7 and so on.
git push origin upstream/dev:dev
git push origin refs/tags/<new-version>

# Bring a new upstream release into the fork
git checkout plus
git merge <new-version>          # the upstream release tag, e.g. 0.8.9
```

Where conflicts are likely, and how to resolve them:

* `src/seedsigner/models/settings_definition.py`: keep
  `DISPLAY_CONFIGURATION__ST7789__320x240` and `CAMERA_ROTATION__0` as the
  `default_value`s.
* `src/seedsigner/views/psbt_views.py`: keep the fork's `PSBTFinalizeView.run()`,
  which signs a copy with `sighash=PSBTParser.sighash_type(psbt)` and checks the result,
  and the two `PSBTUnsignable...View` classes after `PSBTSignedQRDisplayView`.
* `src/seedsigner/models/psbt_parser.py`: keep the block between `trim()` and
  `sig_count()`, the `sighash_type` line in `trim()`, and `_derivation_matches_seed`
  being what `has_matching_input_fingerprint` calls.
* `l10n/messages.pot`: regenerated by upstream at each release. Take upstream's and
  re-add the fork's strings (`git diff <old-version> plus -- l10n/messages.pot` lists
  them).
* `requirements.txt`: take upstream's file and replace its `embit==...` entry with the
  fork's hashed archive entry. If upstream moved to a newer embit
  release, the embit fork has to be rebased onto that release first, and seedsigner-os
  updated to match (see [Changing embit](#changing-embit)).
* `README.md`: keep the fork's version (`git checkout --ours README.md`). It is written
  for SeedSigner Plus users and does not follow upstream's README. Skim upstream's changes
  for anything worth carrying over, such as a new feature or supported wallet.
* `pyproject.toml`: set the version to `<new-version>+plus.1`.
* `src/seedsigner/resources/seedsigner-translations`: a submodule. Take upstream's
  commit and run `git submodule update --init` on it.

Then rebase paulscode/seedsigner-os's `unified-sighash` branch onto the seedsigner-os
release that matches the new upstream version, run the tests, and publish
`<new-version>-plus.1`.

If upstream ever ships the Plus hardware defaults or the unified signature hash itself,
drop the corresponding change from this fork rather than carrying it forward.
