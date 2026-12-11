from base import FlowTest, FlowStep

from seedsigner.controller import Controller
from seedsigner.views.view import MainMenuView
from seedsigner.views import scan_views, seed_views, psbt_views
from seedsigner.models.settings import SettingsConstants
from seedsigner.models.psbt_parser import PSBTParser

from binascii import a2b_base64, b2a_base64

import pytest
from embit import bip32, bip39
from embit.psbt import PSBT
from embit.transaction import SIGHASH


# A two-input native segwit PSBT whose inputs both declare hash type 0x21
# (SIGHASH_ALL with the unified opt-in bit), and the SeedQR of the seed that signs it.
UNIFIED_PSBT_BASE64 = "cHNidP8BANgCAAAAAsTXZs3fz/dmGb6M80+jjvJZdYya+cw5bT/dGuhZFdSlAAAAAAD9////qo6xg/UZAvUkcbse1F+C9zbP/FeZNjThx7SCIn6eMCgBAAAAAP3///8EQOIBAAAAAAAWABSkZPM7kLcTRE2En1t33/0RCHgMjQXYnnYAAAAAFgAUKMaPRKXdY4m8iKrE9j+rycskJU1A4gEAAAAAABYAFPYc9wiHRrYKAZYLLztREAwpPBIwipVcAwAAAAAWABSiFuiJIa4NrxLUBVQNS0NIun6DDtoRAABPAQQ1h88DBcQGZIAAAAA+0J+jlNL3dpWwlnBi8Dx+Ipg4e6uvB3HdjzFPX7r9CAOOlAIxgII+/xCcj+XoEenKH7wj5s5wlu7Q7CCZWFLGLhA5Su0UVAAAgAEAAIAAAACAAAEA7QIAAAAEE6njX/fnvn7hbkKIRcxzNYFOSfbCdNeWnd7Fe/1UcQ0BAAAAAP3///8TqeNf9+e+fuFuQohFzHM1gU5J9sJ015ad3sV7/VRxDQMAAAAA/f///xOp41/3575+4W5CiEXMczWBTkn2wnTXlp3exXv9VHENBAAAAAD9////E6njX/fnvn7hbkKIRcxzNYFOSfbCdNeWnd7Fe/1UcQ0GAAAAAP3///8CUnheAwAAAAAWABRCfygPJ+Fjsx4BknYvvm3A3qKn2xJ/XQcAAAAAF6kU1I4TAst5nAj15ey7vwe5cM3OFq+HlhEAAAEBH1J4XgMAAAAAFgAUQn8oDyfhY7MeAZJ2L75twN6ip9sBAwQhAAAAIgYCo7sfm78RQY3B5n0ac/QF8VtMAzFnci+h5D1MtpgRY7oYOUrtFFQAAIABAACAAAAAgAEAAAAGAAAAAAEAcQIAAAABxY7wh0nsfJQfzWrD/9rN9BYsM+iOmPaO6I0ANFgO/PcAAAAAAP3///8CptiUAAAAAAAWABRIm4HhQY/TzOjeWSPRrbuJo9MlW826oHYAAAAAFgAU0z+0L2QSLGtyQTn8FhbCpcI7jbliAQAAAQEfzbqgdgAAAAAWABTTP7QvZBIsa3JBOfwWFsKlwjuNuQEDBCEAAAAiBgITHmebEANk81CraV4xZIpqkNjjw0tIvezl1Ism1NRH3Rg5Su0UVAAAgAEAAIAAAACAAQAAAAAAAAAAIgICuTT7WnuiUTpObjWnZFHzIeEvW9PTB+1LLVFNQJVFeIIYOUrtFFQAAIABAACAAAAAgAEAAAAHAAAAACICAk8f3hpc5C35chgSg+Pe2zZ9IhHREd4aKW2+yAMRIFeqGDlK7RRUAACAAQAAgAAAAIABAAAACQAAAAAAIgIDjt1CjvrnMMnjbmTNKUAYoKEDRbmKjNjbq+6Ppqj3bqQYOUrtFFQAAIABAACAAAAAgAEAAAAIAAAAAA=="
SEED_QR_DIGITS = "080115060387063104071857067618681125136207731354"


def psbt_declaring(sighash_types) -> PSBT:
    """The test PSBT with each input's declared hash type replaced."""
    psbt = PSBT.parse(a2b_base64(UNIFIED_PSBT_BASE64))
    assert len(psbt.inputs) == len(sighash_types)
    for inp, sighash_type in zip(psbt.inputs, sighash_types):
        inp.sighash_type = sighash_type
    return psbt


def seed_root() -> bip32.HDKey:
    mnemonic = " ".join(bip39.WORDLIST[int(SEED_QR_DIGITS[i:i + 4])] for i in range(0, len(SEED_QR_DIGITS), 4))
    return bip32.HDKey.from_seed(bip39.mnemonic_to_seed(mnemonic))


def hash_type_bytes(psbt: PSBT) -> list:
    """The hash type byte of each input's signature, or None where it is unsigned."""
    result = []
    for inp in psbt.inputs:
        sigs = list(inp.partial_sigs.values())
        assert len(sigs) <= 1
        result.append(sigs[0][-1] if sigs else None)
    return result


class TestUnifiedSighashFlow(FlowTest):
    """The full SeedSigner UI flow, driven with a PSBT that asks for the
    unified opt-in sighash. Same screens as test_flows_psbt, but the signature
    produced must carry hash type 0x21."""

    def test_scan_unified_psbt_and_sign(self):
        def load_psbt_into_decoder(view: scan_views.ScanView):
            view.decoder.add_data(UNIFIED_PSBT_BASE64)

        captured = {}

        def capture_signed(view):
            """The controller clears its PSBT on returning to the main menu, so
            grab the signed one while the signed-QR screen still holds it."""
            captured["psbt"] = Controller.get_instance().psbt

        def load_seed_into_decoder(view: scan_views.ScanView):
            view.decoder.add_data(SEED_QR_DIGITS)

        self.run_sequence([
            FlowStep(MainMenuView, button_data_selection=MainMenuView.SCAN),
            FlowStep(scan_views.ScanView, before_run=load_psbt_into_decoder),  # simulate read PSBT; ret val is ignored
            FlowStep(psbt_views.PSBTSelectSeedView, button_data_selection=psbt_views.PSBTSelectSeedView.SCAN_SEED),
            FlowStep(scan_views.ScanSeedQRView, before_run=load_seed_into_decoder),
            FlowStep(seed_views.SeedFinalizeView, button_data_selection=seed_views.SeedFinalizeView.FINALIZE),
            FlowStep(seed_views.SeedOptionsView, is_redirect=True),
            FlowStep(psbt_views.PSBTOverviewView),
            FlowStep(psbt_views.PSBTMathView),
            FlowStep(psbt_views.PSBTAddressDetailsView, button_data_selection=0),
            FlowStep(psbt_views.PSBTChangeDetailsView, button_data_selection=psbt_views.PSBTChangeDetailsView.NEXT),
            FlowStep(psbt_views.PSBTChangeDetailsView, button_data_selection=psbt_views.PSBTChangeDetailsView.NEXT),
            FlowStep(psbt_views.PSBTChangeDetailsView, button_data_selection=psbt_views.PSBTChangeDetailsView.NEXT),
            FlowStep(psbt_views.PSBTFinalizeView, button_data_selection=psbt_views.PSBTFinalizeView.APPROVE_PSBT),
            FlowStep(psbt_views.PSBTSignedQRDisplayView, before_run=capture_signed),
            FlowStep(MainMenuView)
        ])

        # the flow reached PSBTFinalizeView and signed; check what it produced
        psbt = captured.get("psbt")
        assert psbt is not None, "the signed-QR screen was never reached"
        sigs = [s for inp in psbt.inputs for s in inp.partial_sigs.values()]
        assert sigs, "the flow produced no signatures"
        for s in sigs:
            assert s[-1] == (SIGHASH.ALL | SIGHASH.UNIFIED), \
                f"hash type byte is {hex(s[-1])}, expected 0x21"
        print(f"\n  flow signed {len(sigs)} input(s), every hash type byte 0x21")



ALL = SIGHASH.ALL
UNIFIED_ALL = SIGHASH.ALL | SIGHASH.UNIFIED
ANYONECANPAY = SIGHASH.ANYONECANPAY


class TestSighashTypeSelection:
    """Opting in to the unified sighash must not widen which hash types the device
    signs. Only a type that covers every input and every output may be honoured; the
    screens the user approves describe the whole transaction, so a signature that
    leaves outputs or other inputs uncommitted would let them be changed afterwards.
    """

    @pytest.mark.parametrize("declared, named, expected_bytes", [
        # A psbt that declares nothing signs as it does upstream
        ([None, None], SIGHASH.DEFAULT, [ALL, ALL]),
        ([ALL, ALL], ALL, [ALL, ALL]),

        # The opt-in is honoured where the psbt asks for it
        ([UNIFIED_ALL, UNIFIED_ALL], UNIFIED_ALL, [UNIFIED_ALL, UNIFIED_ALL]),
        ([ALL, UNIFIED_ALL], SIGHASH.DEFAULT, [ALL, UNIFIED_ALL]),
        ([None, UNIFIED_ALL], SIGHASH.DEFAULT, [ALL, UNIFIED_ALL]),

        # Hash types that leave outputs or inputs uncommitted are not signed
        ([SIGHASH.NONE, SIGHASH.NONE], SIGHASH.DEFAULT, [None, None]),
        ([SIGHASH.SINGLE, SIGHASH.SINGLE], SIGHASH.DEFAULT, [None, None]),
        ([ALL | ANYONECANPAY, ALL | ANYONECANPAY], SIGHASH.DEFAULT, [None, None]),
        ([SIGHASH.NONE | ANYONECANPAY, SIGHASH.NONE | ANYONECANPAY], SIGHASH.DEFAULT, [None, None]),

        # ...nor when the opt-in bit rides along with them
        ([SIGHASH.NONE | SIGHASH.UNIFIED, SIGHASH.NONE | SIGHASH.UNIFIED], SIGHASH.DEFAULT, [None, None]),
        ([UNIFIED_ALL | ANYONECANPAY, UNIFIED_ALL | ANYONECANPAY], SIGHASH.DEFAULT, [None, None]),

        # ...nor when only some inputs ask for them
        ([ALL, SIGHASH.NONE], SIGHASH.DEFAULT, [ALL, None]),
        ([None, SIGHASH.NONE | ANYONECANPAY], SIGHASH.DEFAULT, [ALL, None]),
        ([UNIFIED_ALL, SIGHASH.SINGLE], SIGHASH.DEFAULT, [UNIFIED_ALL, None]),
    ])
    def test_signs_only_types_covering_the_whole_tx(self, declared, named, expected_bytes):
        psbt = psbt_declaring(declared)
        assert PSBTParser.sighash_type(psbt) == named

        psbt.sign_with(seed_root(), sighash=PSBTParser.sighash_type(psbt))
        assert hash_type_bytes(psbt) == expected_bytes


    @pytest.mark.parametrize("declared", [
        [None, None],
        [ALL, ALL],
        [UNIFIED_ALL, UNIFIED_ALL],
        [ALL, UNIFIED_ALL],
        [SIGHASH.NONE, SIGHASH.NONE],
        [SIGHASH.SINGLE, SIGHASH.SINGLE],
        [SIGHASH.NONE | ANYONECANPAY, SIGHASH.NONE | ANYONECANPAY],
        [ALL, SIGHASH.NONE],
        [None, SIGHASH.SINGLE | ANYONECANPAY],
    ])
    def test_matches_signing_without_naming_a_type(self, declared):
        """Naming the hash type must sign exactly what upstream's bare
        `sign_with(root)` call signs with the same embit."""
        named, bare = psbt_declaring(declared), psbt_declaring(declared)
        named.sign_with(seed_root(), sighash=PSBTParser.sighash_type(named))
        bare.sign_with(seed_root())
        assert hash_type_bytes(named) == hash_type_bytes(bare)


    def test_never_defers_to_the_psbt(self):
        """None tells embit to sign each input with whatever it declares."""
        for declared in ([None, None], [ALL, SIGHASH.NONE], [SIGHASH.NONE, SIGHASH.NONE]):
            assert PSBTParser.sighash_type(psbt_declaring(declared)) is not None



class TestUncommittedSighashFlow(FlowTest):
    """The full UI flow with a PSBT that asks for SIGHASH_NONE | ANYONECANPAY on every
    input. The user approves the outputs shown, but nothing may be signed."""

    def test_scan_sighash_none_psbt_is_not_signed(self):
        psbt = psbt_declaring([SIGHASH.NONE | ANYONECANPAY] * 2)
        psbt_base64 = b2a_base64(psbt.serialize()).decode().strip()

        def load_psbt_into_decoder(view: scan_views.ScanView):
            view.decoder.add_data(psbt_base64)

        def load_seed_into_decoder(view: scan_views.ScanView):
            view.decoder.add_data(SEED_QR_DIGITS)

        self.run_sequence([
            FlowStep(MainMenuView, button_data_selection=MainMenuView.SCAN),
            FlowStep(scan_views.ScanView, before_run=load_psbt_into_decoder),  # simulate read PSBT; ret val is ignored
            FlowStep(psbt_views.PSBTSelectSeedView, button_data_selection=psbt_views.PSBTSelectSeedView.SCAN_SEED),
            FlowStep(scan_views.ScanSeedQRView, before_run=load_seed_into_decoder),
            FlowStep(seed_views.SeedFinalizeView, button_data_selection=seed_views.SeedFinalizeView.FINALIZE),
            FlowStep(seed_views.SeedOptionsView, is_redirect=True),
            FlowStep(psbt_views.PSBTOverviewView),
            FlowStep(psbt_views.PSBTMathView),
            FlowStep(psbt_views.PSBTAddressDetailsView, button_data_selection=0),
            FlowStep(psbt_views.PSBTChangeDetailsView, button_data_selection=psbt_views.PSBTChangeDetailsView.NEXT),
            FlowStep(psbt_views.PSBTChangeDetailsView, button_data_selection=psbt_views.PSBTChangeDetailsView.NEXT),
            FlowStep(psbt_views.PSBTChangeDetailsView, button_data_selection=psbt_views.PSBTChangeDetailsView.NEXT),
            FlowStep(psbt_views.PSBTFinalizeView, button_data_selection=psbt_views.PSBTFinalizeView.APPROVE_PSBT),
            FlowStep(psbt_views.PSBTSigningErrorView),
        ])
