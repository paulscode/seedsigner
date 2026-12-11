# SeedSigner Plus, with BLAKE2b replay protection

<p align="center">
  <img src="docs/img/SeedSigner_Plus_Main_Photo.jpg" width="440" alt="A SeedSigner Plus showing the home screen on its 320x240 display">
</p>

Firmware for the **SeedSigner Plus**, an air-gapped Bitcoin signing device built on a Raspberry Pi
Zero with a 320x240 screen and a camera. It keeps your keys off any internet-connected computer:
seeds live in memory only while the device is powered, and it exchanges data with wallet software
only by scanning and displaying QR codes.

> **This is an unofficial fork of [SeedSigner](https://github.com/SeedSigner/seedsigner).** It is
> not produced, endorsed or supported by the SeedSigner project.

It is SeedSigner with two additions:

1. **It works on Plus hardware the moment it boots.** The Plus has a larger screen than the
   standard SeedSigner and a camera mounted the other way up. Official SeedSigner supports both,
   but you have to select them in Settings on every boot. Here they are the defaults.
2. **It can sign with replay protection.** Bitcoin's mainnet split in August 2026, and a
   signature made the ordinary way is valid on both chains, so a transaction signed for one can
   be replayed on the other. This firmware can sign with the *unified opt-in signature hash*
   (hash type bit `0x20`, [Bitcoin Knots PR #357](https://github.com/bitcoinknots/bitcoin/pull/357)),
   which a pre-fork node rejects.

## Hardware

| Part | Supported |
| --- | --- |
| Board | Raspberry Pi Zero v1.3 (no WiFi or Bluetooth; recommended), Zero W, Zero 2 W, or Pi 3 |
| Screen | 320x240 ST7789 |
| Camera | Pi Zero-compatible camera |

This repository is the software only. If you have a standard SeedSigner with the 240x240 screen,
use the [official SeedSigner release](https://github.com/SeedSigner/seedsigner/releases) instead:
this firmware boots to the wrong screen geometry on it.

## What it does

Everything official SeedSigner does, on the larger screen:

* **Stateless and air-gapped.** Seeds are held in memory only and are gone when power is removed.
  Data comes in only through the camera and goes out only through the screen.
* **Create seeds** from dice rolls, camera entropy, or by picking words, with the final checksum
  word calculated for you. BIP39 passphrases and BIP85 child seeds are supported.
* **Back up and reload seeds** as hand-transcribed [SeedQR](docs/seed_qr/README.md) codes.
* **Sign transactions** (PSBTs) for single sig and multisig wallets after reviewing amounts,
  fees and change on the device. Taproot, native segwit, nested segwit and legacy scripts.
* **Verify addresses**, export xpubs, and sign messages.
* **Works with** Sparrow, Nunchuk, Keeper, BlueWallet, Specter Desktop, and other wallets that
  exchange PSBTs by QR code.

General usage is the same as official SeedSigner, so its guides at
[seedsigner.com](https://seedsigner.com) apply, apart from downloads and verification, which are
described below. Questions about this firmware in particular are answered, with screenshots, in
the [questions and answers](docs/seedsigner_plus_faq.md).

## Download and verify

Images are on the [Releases page](https://github.com/paulscode/seedsigner/releases). Pick the one
for your board:

| Image | Board |
| --- | --- |
| `seedsigner_os.<version>.pi0.img` | Pi Zero, Pi Zero W |
| `seedsigner_os.<version>.pi02w.img` | Pi Zero 2 W, Pi 3 |

Download the image, `SHA256SUMS` and `SHA256SUMS.asc` into one folder, then:

```
gpg --verify SHA256SUMS.asc SHA256SUMS
sha256sum --ignore-missing -c SHA256SUMS
```

The signature must be good and made by key `FF76 D484 3EBD 7FA0 6D92  DC0C B8AB 7B8E 7E28 0E1A`.
This is the fork maintainer's key, not the SeedSigner project's. If either
command fails, do not use the image.

Run the verification before opening or mounting the `.img` file; some operating systems modify
it on mount, which makes the check fail.

## Install

Write the verified image to a MicroSD card with
[Raspberry Pi Imager](https://www.raspberrypi.com/software/) ("Use custom" image) or
[balenaEtcher](https://etcher.balena.io/). The image is about 50 MB and writes in seconds. It
overwrites everything on the card, and the card does not need formatting first.

Put the card in the device and connect power. The SeedSigner logo appears after about 45 seconds,
followed by the home screen shown above, filling the display and the right way up. Once it has
booted you can remove the card; by default nothing is written to it.

## Using replay protection

The device does not choose the signature hash itself. It opts in only when the PSBT asks for
`SIGHASH_ALL` with the opt-in bit (`0x21`), signs the ordinary way if the PSBT does not ask, and
refuses any other hash type. The approval screen says which it is about to do: "Unified sighash
(0x21)" or "Standard sighash (0x01)". So you need a wallet that builds
PSBTs requesting the opt-in, such as
[Sparrow (BLAKE2b)](https://github.com/paulscode/sparrow/releases): tick the **Replay protection**
option on each keystore, in the wallet's **Settings** tab.

The questions and answers show
[both approval screens](docs/seedsigner_plus_faq.md#what-is-the-grey-line-on-the-approval-screen)
and explain
[what to do if the screen says "Standard" when you expected "Unified"](docs/seedsigner_plus_faq.md#i-asked-for-replay-protection-but-the-screen-says-standard).

## Questions and answers

[docs/seedsigner_plus_faq.md](docs/seedsigner_plus_faq.md) answers the questions that come up most,
with the screens the device shows. Some of them:

* [How do I tell which firmware my device is running?](docs/seedsigner_plus_faq.md#how-do-i-tell-which-firmware-my-device-is-running)
* [Do I need to update?](docs/seedsigner_plus_faq.md#do-i-need-to-update)
* [Are the 0.8.8 advisories (H1, M1 to M5) fixed here?](docs/seedsigner_plus_faq.md#are-the-088-advisories-h1-m1-to-m5-fixed-here)
* [I compare the change address in my wallet and on the device. Is that enough?](docs/seedsigner_plus_faq.md#i-compare-the-change-address-in-my-wallet-and-on-the-device-is-that-enough)
* [How do I make a multisig descriptor I can trust?](docs/seedsigner_plus_faq.md#how-do-i-make-a-descriptor-i-can-trust)
* [Why does the device say "Cannot Sign"?](docs/seedsigner_plus_faq.md#why-does-the-device-say-cannot-sign)

## What is changed from upstream SeedSigner

| Change | Where |
| --- | --- |
| Default display `st7789_240x240` → `st7789_320x240` | `src/seedsigner/models/settings_definition.py` |
| Default camera rotation `180` → `0` | `src/seedsigner/models/settings_definition.py` |
| Sign with the unified opt-in hash type when the PSBT declares it, show the hash type on the approval screen, and refuse hash types that do not cover the whole transaction | `src/seedsigner/models/psbt_parser.py`, `src/seedsigner/views/psbt_views.py`, `src/seedsigner/gui/screens/psbt_screens.py` |
| `embit` taken from [paulscode/embit](https://github.com/paulscode/embit/tree/unified-sighash-v0.8.0), which implements the unified sighash | `requirements.txt`, and the OS build |

The fork also carries one small fix waiting to be merged upstream, a limit on the number of parts
an animated QR code can claim. Everything else is tests, version numbers and documentation. Both
hardware settings remain in the Settings menu, with every upstream option, and settings
persistence is untouched.

Fork versions are `<upstream version>-plus.<n>`, for example `0.8.8-plus.1`. The device shows this
version, so a fork image is easy to tell apart from an official one.

## For developers

* The default branch, `plus`, is where fork development happens. `dev` is an untouched mirror of
  upstream.
* [docs/seedsigner_plus_fork.md](docs/seedsigner_plus_fork.md) explains the changes in detail,
  the branches, how to run the tests, how to build and publish an image, and how to pull in a new
  upstream release.
* [AGENTS.md](AGENTS.md) is the short version of the same, for coding agents.
* [docs/seedsigner_plus_faq.md](docs/seedsigner_plus_faq.md) is the user-facing questions and
  answers. Add to it when a question comes up more than once.

## Credits and licence

SeedSigner is created and maintained by the [SeedSigner project](https://github.com/SeedSigner/seedsigner)
and its contributors; this fork is a small set of changes on top of their work. The unified
opt-in signature hash was ported from [privkeyio/embit](https://github.com/privkeyio/embit) and
[privkeyio/seedsigner](https://github.com/privkeyio/seedsigner).

MIT licensed; see [LICENSE.md](LICENSE.md). Please report problems with this firmware
[here](https://github.com/paulscode/seedsigner/issues), not to the SeedSigner project.
