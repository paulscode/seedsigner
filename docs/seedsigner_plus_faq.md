# SeedSigner Plus: questions and answers

Questions that come up about this firmware, answered with the screens the device shows. The
screenshots are of `0.8.8-plus.1` at the Plus's 320x240 size. The amounts, addresses and
fingerprints in them are test data.

This is about the SeedSigner Plus fork. For general use of a SeedSigner, the guides at
[seedsigner.com](https://seedsigner.com) apply.

**This firmware**

* [Is this an official SeedSigner release?](#is-this-an-official-seedsigner-release)
* [How do I tell which firmware my device is running?](#how-do-i-tell-which-firmware-my-device-is-running)
* [Which image do I flash, and how do I check it?](#which-image-do-i-flash-and-how-do-i-check-it)
* [The picture is cut off, or the camera is upside down](#the-picture-is-cut-off-or-the-camera-is-upside-down)
* [Do I need to update?](#do-i-need-to-update)
* [Are the 0.8.8 advisories (H1, M1 to M5) fixed here?](#are-the-088-advisories-h1-m1-to-m5-fixed-here)

**Signing and replay protection**

* [What is the grey line on the approval screen?](#what-is-the-grey-line-on-the-approval-screen)
* [Does the device decide whether to use replay protection?](#does-the-device-decide-whether-to-use-replay-protection)
* [I asked for replay protection but the screen says "Standard"](#i-asked-for-replay-protection-but-the-screen-says-standard)
* [Why does the device say "Cannot Sign"?](#why-does-the-device-say-cannot-sign)

**Multisig change and the wallet descriptor**

* [I compare the change address in my wallet and on the device. Is that enough?](#i-compare-the-change-address-in-my-wallet-and-on-the-device-is-that-enough)
* [What are M1, M2 and M3 in plain language?](#what-are-m1-m2-and-m3-in-plain-language)
* [Why does the change screen say "Unverified Change"?](#why-does-the-change-screen-say-unverified-change)
* [How do I make a descriptor I can trust?](#how-do-i-make-a-descriptor-i-can-trust)
* [How do I sign a multisig transaction with the descriptor check?](#how-do-i-sign-a-multisig-transaction-with-the-descriptor-check)
* [What do "Wrong Descriptor" and "Suspicious Transaction" mean?](#what-do-wrong-descriptor-and-suspicious-transaction-mean)
* [Do I need a separate descriptor for each chain?](#do-i-need-a-separate-descriptor-for-each-chain)
* [Should I verify receive addresses too?](#should-i-verify-receive-addresses-too)
* [I use single sig. Do I need a descriptor?](#i-use-single-sig-do-i-need-a-descriptor)

---

## This firmware

### Is this an official SeedSigner release?

No. It is an unofficial fork of [SeedSigner](https://github.com/SeedSigner/seedsigner) for
SeedSigner Plus hardware. It is not produced, endorsed or supported by the SeedSigner project, so
please report problems [here](https://github.com/paulscode/seedsigner/issues) and not to them.

It differs from official SeedSigner in two ways: the 320x240 screen and the camera's orientation
are the defaults, and it can sign with replay protection. The [README](../README.md) has the
details.

### How do I tell which firmware my device is running?

The opening screen shows the version under the logo. A release of this fork ends in `-plus.<n>`.

**Settings → Version** also shows `fork: paulscode`. An official image does not.

<p>
  <img src="img/plus_faq/opening.png" width="320" alt="Opening screen with v0.8.8-plus.1 under the SeedSigner logo">
  <img src="img/plus_faq/version.png" width="320" alt="Version screen showing v0.8.8-plus.1, fork: paulscode and the commit">
</p>

### Which image do I flash, and how do I check it?

| Image | Board |
| --- | --- |
| `seedsigner_os.<version>.pi0.img` | Pi Zero, Pi Zero W |
| `seedsigner_os.<version>.pi02w.img` | Pi Zero 2 W, Pi 3 |

The two are not interchangeable. Check the download before you flash it, following
[Download and verify](../README.md#download-and-verify) in the README. The signature is made with
the fork maintainer's key, not the SeedSigner project's.

### The picture is cut off, or the camera is upside down

This firmware starts up set for a 320x240 screen with the camera the Plus way up. On a standard
SeedSigner with the 240x240 screen it boots to the wrong geometry, and the
[official release](https://github.com/SeedSigner/seedsigner/releases) is the right firmware for
that device.

On a Plus, these are the settings to look at, under **Settings → Advanced → Hardware**. The
defaults are the ones ticked here.

<p>
  <img src="img/plus_faq/display_setting.png" width="320" alt="Display type setting with st7789 320x240 selected">
  <img src="img/plus_faq/camera_setting.png" width="320" alt="Camera rotation setting with 0 degrees selected">
</p>

### Do I need to update?

If you are running `0.8.7-plus.3` or earlier, yes. `0.8.8-plus.1` is a security release:

* It contains the six advisories fixed in SeedSigner 0.8.8, [listed below](#are-the-088-advisories-h1-m1-to-m5-fixed-here).
* It fixes a fault of this fork's own. `0.8.7-plus.3` signed with whatever signature type the
  transaction asked for, including types that leave part of the transaction out of the signature.
  `0.8.7-plus.1` and `0.8.7-plus.2` did not have that fault.

Updating is flashing the new image to the card. Nothing is stored on the device, so there is
nothing to migrate.

### Are the 0.8.8 advisories (H1, M1 to M5) fixed here?

Yes. Every release from `0.8.8-plus.1` contains all of SeedSigner 0.8.8. The labels H1 and M1 to
M5 come from the summary table that was shared when 0.8.8 was announced. Each one let a malicious
or compromised wallet application make the device misreport where part of a transaction's funds
were going.

| | What could happen | Advisory |
| --- | --- | --- |
| H1 | Single sig change sent to your key at a path your wallet never looks at | [Change at a derivation path the wallet doesn't use](security_advisories/0.8.8/change_derivation_path.md) |
| M1 | Multisig change sent to someone else's multisig | [Multisig change paying someone else's script](security_advisories/0.8.8/multisig_change_foreign_script.md) |
| M2 | Multisig change sent to your key plus the attacker's keys, with a forged descriptor to vouch for it | [A forged multisig descriptor](security_advisories/0.8.8/forged_multisig_descriptor.md) |
| M3 | Multisig change sent to your keys, at a path or in a key order your wallet never uses | [Derivation path](security_advisories/0.8.8/change_derivation_path.md), [key order](security_advisories/0.8.8/multisig_change_key_order.md) |
| M4 | An input lies about its amount, hiding the real fee | [A legacy input could understate its amount](security_advisories/0.8.8/legacy_input_amount.md) |
| M5 | An `OP_RETURN` output burns sats that no screen showed | [Sats burned by an OP_RETURN output](security_advisories/0.8.8/op_return_burn.md) |

Every one needed malicious software on the computer and your approval on the device. The SeedSigner
project has received no report of any of them being used.

---

## Signing and replay protection

### What is the grey line on the approval screen?

It names how the device is about to sign.

<p>
  <img src="img/plus_faq/sign_standard.png" width="320" alt="Sign Transaction screen with the line Standard sighash (0x01)">
  <img src="img/plus_faq/sign_unified.png" width="320" alt="Sign Transaction screen with the line Unified sighash (0x21)">
</p>

| Line | Meaning |
| --- | --- |
| Standard sighash (0x01) | The ordinary signature. Where the same coins exist on both chains, it is valid on both, so the transaction can be replayed on the other chain |
| Unified sighash (0x21) | Replay protected. The signature cannot be reused on the other chain |

The device signs in one of these two ways and no other. After signing it checks every signature it
made against the line it showed you, before it displays the signed QR code.

### Does the device decide whether to use replay protection?

No. It signs the way the transaction asks. A transaction that asks for nothing is signed exactly as
official SeedSigner would sign it.

So replay protection needs a wallet application that asks for it.
[Sparrow (BLAKE2b)](https://github.com/paulscode/sparrow/releases) does, once you tick the
**Replay protection** option on the keystore, in the wallet's **Settings** tab. In a multisig
wallet, tick it for every keystore whose signing device supports it.

### I asked for replay protection but the screen says "Standard"

Do not approve. The transaction the device received does not ask for replay protection, whatever
the wallet application was set to. Go back to the wallet application, check the **Replay
protection** option on each keystore, and build the transaction again.

### Why does the device say "Cannot Sign"?

The transaction asks for a kind of signature this device will not make.

<p>
  <img src="img/plus_faq/cannot_sign_partial.png" width="320" alt="Transaction Error, Cannot Sign: the transaction asks for a signature type this device does not sign">
  <img src="img/plus_faq/cannot_sign_mixed.png" width="320" alt="Transaction Error, Cannot Sign: the inputs ask to be signed in different ways">
</p>

* **A signature type this device does not sign.** Some signature types cover only part of a
  transaction, which would let someone change the rest after you signed. The device refuses them.
* **Inputs that ask to be signed in different ways.** The device could not put one honest line on
  the approval screen, so it does not offer one.

An ordinary wallet application does not build either kind of transaction by accident. Treat this
screen as a reason to look at the computer, not as something to work around.

---

## Multisig change and the wallet descriptor

### I compare the change address in my wallet and on the device. Is that enough?

No. It shows that the copies agree, and all of the copies came from the wallet application.

If the computer is compromised, it writes the same wrong address into the transaction, onto its own
screen, and into anything you copy from it. Everything matches and nothing is proved.

The wallet **descriptor** on paper is a second source that the computer cannot change. It is the
full definition of a multisig wallet: how many signatures are needed, and the public key of every
signer. From it the device can work out every address the wallet will ever use, and compare.

| | Comparing addresses by eye | The device with your paper descriptor |
| --- | --- | --- |
| Where the address comes from | The wallet application, every time | The device works it out itself |
| What it catches | An address that changes between signatures, or a mis-scan | The wallet application choosing an address that is not your wallet's |

### What are M1, M2 and M3 in plain language?

All three are about multisig change, the part of a payment that comes back to you. In each, a
compromised computer sends the change somewhere else and labels it as yours.

| | What a compromised computer could do | Result | From 0.8.8 |
| --- | --- | --- | --- |
| M1 | Send the change to someone else's multisig | Theft | Refused. The device checks that its own key really is in the change address |
| M2 | Send the change to a multisig of your key plus the attacker's keys, and offer a forged descriptor that vouches for it | Theft | A forged descriptor is rejected as "Wrong Descriptor". Your real one exposes the change as "Suspicious Transaction" |
| M3 | Send the change to your own keys, at a path or in a key order your wallet never looks at | The coins are yours, but your wallet cannot see them | Refused |

Before 0.8.8, the descriptor check caught all three as long as the descriptor was your own
known-good copy, and skipping it left nothing on the device to catch them. From 0.8.8 the device
stops M1 and M3 by itself. **M2 still needs your descriptor**, because only the descriptor says who
the other signers are supposed to be.

### Why does the change screen say "Unverified Change"?

The change screen has two forms, depending on what the wallet application put in the transaction.

<p>
  <img src="img/plus_faq/change_your_change.png" width="320" alt="Your Change screen with Verify multisig change and Skip verification buttons">
  <img src="img/plus_faq/change_unverified.png" width="320" alt="Unverified Change screen with the change address greyed and marked with a question mark">
</p>

* **Your Change.** The transaction carried every signer's public key, and the device matched them
  to the coins being spent and to the change. The device has already done the check, and offers the
  descriptor check as good practice. Sparrow builds transactions this way.
* **Unverified Change.** The device knows its own key is in the change address, but not who the
  other signers are. Only your descriptor can settle it. If you press "Skip verification" here, a
  Caution screen makes you confirm before you can go on.

<p>
  <img src="img/plus_faq/change_skip_caution.png" width="320" alt="Caution, Unverified Change: this address can't be verified as yours unless you scan your descriptor">
</p>

In both forms the safe routine is the same: press **Verify multisig change** and scan your paper
descriptor.

### How do I make a descriptor I can trust?

The descriptor holds only public keys. Nobody can spend with it, but anyone who has it can see
every address and balance in the wallet, so keep it as private as a bank statement. It is also part
of your backup: a multisig wallet cannot be restored from the seeds alone.

**Print it.** In Sparrow, open the wallet's **Settings** tab and press the QR button beside the
**Descriptor** field, then **Save PDF...**. Print one copy for each seed and keep it with that
seed. If you still have the PDF that Sparrow offered when the wallet was first created, use that
instead; it is the best original there is.

**Check it, once.** A sheet just printed from the wallet application is still the wallet
application's word. These checks make it yours.

1. **Does it look like your wallet?** Choose **Scan** on the device and scan the sheet. "Descriptor
   Loaded" shows the policy and the fingerprint of every signing key. This check is needed but is
   not enough, because a forged descriptor shows the same fingerprints.
2. **Does it lead to your coins?** Go to **Tools → Address explorer → Scan wallet descriptor**,
   scan the sheet, and open the receive addresses. Compare the first few with a record of where
   your coins went that did not come from the wallet application today, such as the withdrawal
   history at an exchange that paid you. A forged descriptor produces different addresses.
3. **Does it match the coins you spend?** This one is automatic. Whenever you scan a descriptor
   while signing, the device checks it against the coins in that transaction.

<p>
  <img src="img/plus_faq/descriptor_loaded.png" width="320" alt="Descriptor Loaded screen showing the policy and the signing keys' fingerprints">
  <img src="img/plus_faq/address_explorer.png" width="320" alt="Receive Addrs list, numbered from 0">
</p>

No seed needs to be loaded for checks 1 and 2. Once checked, the sheet is your known-good
descriptor: scan from the paper, and not from a descriptor shown on the computer screen.

### How do I sign a multisig transaction with the descriptor check?

Do this with each seed that signs.

1. Build the transaction in the wallet application and show its QR code.
2. Scan it with the device, choose the seed, and review the amount, the recipients and the fee.
3. On the change screen, press **Verify multisig change**.
4. Press **Scan descriptor** and scan your paper sheet.
5. "Descriptor Loaded" shows the policy and the signing keys. Press **Return to transaction**.
6. The change screen now says **Address verified!**. Press **Next**.
7. On "Sign Transaction", read [the grey line](#what-is-the-grey-line-on-the-approval-screen), then
   approve.
8. Show the signed QR code to the wallet application.

<p>
  <img src="img/plus_faq/scan_descriptor.png" width="320" alt="Multisig Verification screen with a Scan descriptor button">
  <img src="img/plus_faq/change_verified.png" width="320" alt="Your Change screen with a green tick and Address verified!">
</p>

A payment that sends everything and leaves no change has no change screen, so there is nothing to
verify.

### What do "Wrong Descriptor" and "Suspicious Transaction" mean?

<p>
  <img src="img/plus_faq/wrong_descriptor.png" width="320" alt="Wrong Descriptor, Descriptor Mismatch: this descriptor is not for the wallet this transaction spends from">
  <img src="img/plus_faq/suspicious_transaction.png" width="320" alt="Suspicious Transaction, Address Verification Failed: the descriptor matches the inputs but not the change address">
</p>

* **Wrong Descriptor.** The descriptor you scanned is not for the wallet these coins are in.
  Usually that is the wrong sheet of paper. Press back and scan the right one. A forged descriptor
  ends here too.
* **Suspicious Transaction.** The descriptor is the right one for the coins being spent, but the
  change is going somewhere else. This is the M2 attack being caught. Discard the transaction, do
  not sign, and treat the computer as compromised.

There is also **Unsupported Descriptor**. The device verifies addresses only for wallets that sort
their keys, written `sortedmulti` in the descriptor. Every common wallet application creates these.

<p>
  <img src="img/plus_faq/unsupported_descriptor.png" width="320" alt="Caution, Unsupported Descriptor: this device can't verify addresses with this descriptor">
</p>

### Do I need a separate descriptor for each chain?

Only if the wallets are made of different keys.

* A wallet that existed before the August 2026 split, and that you now use on both chains, has the
  same keys on both. Its descriptor is identical, and one checked sheet serves both.
* A wallet you created separately for one chain has its own descriptor and needs its own sheet.

If you are unsure, the device will tell you without any risk: a sheet for a different wallet gives
"Wrong Descriptor".

The descriptor check is the same on both chains. What differs between them is
[the grey line on the approval screen](#what-is-the-grey-line-on-the-approval-screen).

### Should I verify receive addresses too?

Yes, before a large deposit. A receive address copied out of the wallet application is the wallet
application's word, exactly as the change address is.

Scan the address QR code with the device, choose **Multisig** if it asks, and scan your paper
descriptor. The device searches the wallet's addresses and tells you which one it is.

<p>
  <img src="img/plus_faq/address_verified.png" width="320" alt="Success, Address Verified: receive address index 5">
</p>

### I use single sig. Do I need a descriptor?

No. With one key, the device can prove from the seed alone that change comes back to you, and it
marks the change "Address verified!" without anything more from you. From 0.8.8 it also checks that
the change is at a path your wallet uses (H1 above).

To check a single sig receive address, scan its QR code and choose the seed.
