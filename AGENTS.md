# Notes for coding agents

This repo is **paulscode/seedsigner**, an unofficial fork of
[SeedSigner](https://github.com/SeedSigner/seedsigner), the air-gapped Bitcoin signing
device built on a Raspberry Pi Zero. The fork adds two things to upstream:

1. Defaults for **SeedSigner Plus** hardware: 320x240 ST7789 display, camera rotation 0.
2. **Replay-protected signing** with the unified opt-in signature hash (hash type bit
   `0x20`), for use after Bitcoin's August 2026 chain split.

[docs/seedsigner_plus_fork.md](docs/seedsigner_plus_fork.md) is the full reference: what
changed and why, tests, image builds, releases, and merging upstream. Read it before
building, releasing or syncing. This file is the summary.

## Branches

* `plus` is the fork and the default branch. Base new work on it, in a `feature/<name>`
  branch.
* `dev` mirrors upstream's `dev`. Never commit to it. It does not contain the fork's
  changes.
* `main` and the version-named branches (`0.8.7`, `0.5.0`, ...) are inherited from
  upstream and unused.
* Releases are tags named `<upstream version>-plus.<n>`, e.g. `0.8.8-plus.1`. Plain
  version tags such as `0.8.8` are upstream's releases.

See exactly what the fork changes with `git diff 0.8.8..plus -- src requirements.txt pyproject.toml`
(replace `0.8.8` with the upstream version the fork is currently based on).

## Keep the diff against upstream small

Every line that differs from upstream is a possible conflict at the next upstream merge.

* Do not reformat, rename or tidy upstream code.
* `README.md` is the exception: it is entirely the fork's, written for SeedSigner Plus
  users, and does not follow upstream's README. Keep it about the Plus.
* `docs/seedsigner_plus_faq.md` is the fork's user-facing FAQ, with real screenshots in
  `docs/img/plus_faq/`. Add user questions there, written for someone who does not read
  code. "The questions and answers" in `docs/seedsigner_plus_fork.md` says how to retake
  the screenshots at 320x240.
* Put fork tests in their own files (`tests/test_plus_defaults.py`, `tests/unified/`,
  `tests/test_flows_unified.py`, `tests/test_psbt_parser_unified.py`) instead of adding to upstream test files.
* Do not hard-code screen dimensions or camera rotation; the fork only changes defaults
  in `src/seedsigner/models/settings_definition.py`.

## Tests

```bash
python3 -m venv .venv && source .venv/bin/activate
# hash-locked files: nothing unhashed can share this invocation
pip install -r requirements.txt -r tests/requirements.txt -r l10n/requirements-l10n.txt
pip install -e .
git submodule update --init src/seedsigner/resources/seedsigner-translations
python setup.py compile_catalog   # required, or the l10n tests fail
pytest
```

The suite takes a few seconds. `tests/unified/` also holds scripts that need a Bitcoin
Knots regtest node; they are not collected by `pytest` and are described in
[tests/unified/README.md](tests/unified/README.md).

## Things that are easy to get wrong

* **Three repos make one image.** The app is this repo. The OS builder is
  [paulscode/seedsigner-os](https://github.com/paulscode/seedsigner-os), branch
  `unified-sighash`. The signing library is
  [paulscode/embit](https://github.com/paulscode/embit), branch `unified-sighash-v0.8.0`.
* **`requirements.txt` does not control the embit on the device.** The OS build discards
  it and installs embit from `opt/external-packages/python-embit/python-embit.mk` in
  seedsigner-os. A new embit commit must be pinned in both places, plus the checksum in
  `python-embit.hash`.
* **The embit fork is based on embit v0.8.0, not embit master.** Master rejects this
  repo's PSBT test fixtures.
* **The device's version is the git tag the image was built from.** There is no version
  string in the source since upstream 0.8.8; the OS build freezes the tag into
  `version.json`. Build releases from the tag, not from `plus`, and put no other tag on that commit. `version` in
  `pyproject.toml` is still set by hand, as `0.8.8+plus.1`, because it must be valid
  PEP 440.
* **`requirements.txt` is hash-locked.** embit is pinned there as a commit archive URL
  with its sha256, not a `git+` URL.
* **Do not release from `.github/workflows/build.yml`.** It is upstream's workflow and
  builds against upstream seedsigner-os, so the result has no replay protection.
* **The device only opts in to the unified sighash when the PSBT asks.** Do not make it
  the default: a PSBT that does not declare a hash type must sign exactly as upstream
  does.
* **The opt-in must not widen which hash types are signed.** `PSBTParser.sighash_type()`
  names only the types on `SIGNABLE_SIGHASH_TYPES` (undeclared, `DEFAULT`, `ALL`,
  `0x21`) and never returns `None`. Do not forward `NONE`, `SINGLE` or `ANYONECANPAY`
  from the PSBT to embit.
* **The sighash code follows privkeyio.** `psbt_parser.py`, `psbt_views.py` and
  `psbt_screens.py` match
  [privkeyio/seedsigner](https://github.com/privkeyio/seedsigner/tree/unified-sighash),
  and paulscode/embit is privkeyio/embit plus one parsing bounds check. Take sighash changes from there instead
  of writing a variant here.

## Building and releasing

The commands are in `docs/seedsigner_plus_fork.md` under "Building an image" and
"Publishing a release". In outline: bump the version in `pyproject.toml` on `plus`, run the tests,
tag, build `pi0` and `pi02w` images with seedsigner-os (about an hour each, 20-30 GB of
disk, Docker), write `SHA256SUMS`, sign it, and create the GitHub release.

Tagging, pushing, signing and publishing are the maintainer's calls. Signing needs the
maintainer's GPG key. Ask before doing any of them.
