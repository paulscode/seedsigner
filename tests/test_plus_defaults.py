"""
SeedSigner Plus fork: tests for the settings defaults this fork changes.

Everything here exists so that SeedSigner Plus hardware works correctly on a clean boot:
no settings.json on disk, persistent settings left disabled, and no SettingsQR scanned.

Two `SettingsEntry.default_value`s differ from upstream:

* `display_config`   240x240 ST7789 -> 320x240 ST7789 (the Plus panel)
* `camera_rotation`  180 -> 0 (the Plus camera is mounted 180° from upstream's assumption)
"""
import importlib
import sys

from contextlib import contextmanager
from unittest.mock import MagicMock, patch

from base import BaseTest

from seedsigner.hardware.displays.display_driver import DISPLAY_TYPE__ST7789, DisplayDriverFactory
from seedsigner.models.settings import Settings
from seedsigner.models.settings_definition import SettingsConstants, SettingsDefinition


# The values this fork expects as defaults; spelled out literally so that a rename of the
# constants can't silently change what we default to.
EXPECTED_DEFAULT = "st7789_320x240"
EXPECTED_CAMERA_ROTATION = 0

# `Camera` renders each frame with `.rotate(90 + camera_rotation)`.
CAMERA_ROTATION_OFFSET = 90

ST7789_MPY_MODULE = "seedsigner.hardware.displays.st7789_mpy"


@contextmanager
def real_renderer_module():
    """
    `tests/base.py` installs a MagicMock over `seedsigner.gui.renderer` for the whole test
    session. The module itself has no Raspi-only imports (the concrete display drivers are
    imported lazily, inside `DisplayDriverFactory`), so we can safely restore the real one
    for the duration of a test.
    """
    saved = sys.modules.pop("seedsigner.gui.renderer", None)
    try:
        yield importlib.import_module("seedsigner.gui.renderer")
    finally:
        if saved is None:
            sys.modules.pop("seedsigner.gui.renderer", None)
        else:
            sys.modules["seedsigner.gui.renderer"] = saved


@contextmanager
def mocked_raspi_hardware():
    """
    Stub out the Raspi-only modules that the ST7789 drivers import at module scope so the
    real driver code can be exercised on a dev machine.
    """
    stub_names = ("spidev", "RPi", "RPi.GPIO")

    # Also drop any cached copy of the driver so it re-imports against our stubs.
    saved = {name: sys.modules.get(name) for name in stub_names + (ST7789_MPY_MODULE,)}
    for name in stub_names:
        sys.modules[name] = MagicMock()
    sys.modules.pop(ST7789_MPY_MODULE, None)
    try:
        yield
    finally:
        for name, module in saved.items():
            if module is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = module



class TestDefaultDisplayConfiguration(BaseTest):
    """ The fork's reason for existing: a clean boot must land on the Plus display. """

    def test_settings_definition_default_is_st7789_320x240(self):
        """ The canonical SettingsEntry default is the 320x240 ST7789 config. """
        entry = SettingsDefinition.get_settings_entry(SettingsConstants.SETTING__DISPLAY_CONFIGURATION)

        assert entry.default_value == SettingsConstants.DISPLAY_CONFIGURATION__ST7789__320x240
        assert entry.default_value == EXPECTED_DEFAULT
        assert SettingsDefinition.get_defaults()[SettingsConstants.SETTING__DISPLAY_CONFIGURATION] == EXPECTED_DEFAULT


    def test_fresh_settings_return_st7789_320x240(self):
        """
        A freshly-initialized `Settings` (BaseTest guarantees no settings.json on disk)
        reports the Plus display without any user interaction.
        """
        settings = Settings.get_instance()

        assert settings.get_value(SettingsConstants.SETTING__PERSISTENT_SETTINGS) == SettingsConstants.OPTION__DISABLED
        assert settings.get_value(SettingsConstants.SETTING__DISPLAY_CONFIGURATION) == EXPECTED_DEFAULT


    def test_240x240_display_is_still_selectable(self):
        """ The fork changes the default only; it must not drop support for other displays. """
        entry = SettingsDefinition.get_settings_entry(SettingsConstants.SETTING__DISPLAY_CONFIGURATION)
        option_values = [value for value, _display_name in entry.selection_options]

        assert SettingsConstants.DISPLAY_CONFIGURATION__ST7789__240x240 in option_values
        assert SettingsConstants.DISPLAY_CONFIGURATION__ST7789__320x240 in option_values

        # ...and the setting stays reachable in the UI (Settings > Advanced > Hardware) so
        # it can still be changed on the fly.
        assert entry.visibility == SettingsConstants.VISIBILITY__HARDWARE



class TestDefaultDisplayConfigurationDrivesRenderer(BaseTest):
    """ Trace the default value through to the display driver it actually selects. """

    def test_renderer_initializes_display_at_320x240(self):
        """
        With default settings, `Renderer.initialize_display()` asks the factory for an
        ST7789 at 320x240 and sizes its canvas to match.
        """
        with real_renderer_module() as renderer_module:
            with patch.object(renderer_module, "DisplayDriverFactory") as mock_factory:
                mock_display = mock_factory.instantiate_display_driver.return_value
                mock_display.width = 320
                mock_display.height = 240

                renderer = renderer_module.Renderer.__new__(renderer_module.Renderer)
                renderer.disp = None
                renderer.initialize_display()

        assert renderer.display_type == DISPLAY_TYPE__ST7789
        mock_factory.instantiate_display_driver.assert_called_once_with(
            DISPLAY_TYPE__ST7789, width=320, height=240
        )

        assert renderer.canvas_width == 320
        assert renderer.canvas_height == 240
        assert renderer.canvas.size == (320, 240)


    def test_factory_returns_st7789_driver_rotated_to_320x240(self):
        """
        The 320x240 config selects the mpy ST7789 driver. The panel is natively portrait
        (240x320), so the driver is constructed with swapped dimensions and its own 90°
        rotation brings it back to a 320x240 landscape surface.
        """
        with mocked_raspi_hardware():
            display = DisplayDriverFactory.instantiate_display_driver(
                DISPLAY_TYPE__ST7789, width=320, height=240
            )

            from seedsigner.hardware.displays.st7789_mpy import ST7789 as mpy_ST7789
            assert isinstance(display, mpy_ST7789)

            # Constructed against the panel's native portrait dimensions...
            assert display.physical_width == 240
            assert display.physical_height == 320

            # ...and rotated into the landscape orientation the GUI renders against.
            assert display.width == 320
            assert display.height == 240



class TestDefaultCameraRotation(BaseTest):
    """
    The Plus camera is mounted 180° from the orientation upstream assumes, so upstream's
    default produces an upside-down preview.
    """

    def test_settings_definition_default_camera_rotation_is_0(self):
        entry = SettingsDefinition.get_settings_entry(SettingsConstants.SETTING__CAMERA_ROTATION)

        assert entry.default_value == SettingsConstants.CAMERA_ROTATION__0
        assert entry.default_value == EXPECTED_CAMERA_ROTATION
        assert SettingsDefinition.get_defaults()[SettingsConstants.SETTING__CAMERA_ROTATION] == EXPECTED_CAMERA_ROTATION


    def test_fresh_settings_return_camera_rotation_0(self):
        """ A freshly-initialized `Settings` reports the Plus camera rotation. """
        assert Settings.get_instance().get_value(SettingsConstants.SETTING__CAMERA_ROTATION) == EXPECTED_CAMERA_ROTATION


    def test_effective_rotation_is_180_degrees_from_upstream(self):
        """
        The point of the change: the rendered frame ends up exactly 180° from what
        upstream's default produces. This is what turns the preview right side up.
        """
        upstream_effective = (CAMERA_ROTATION_OFFSET + SettingsConstants.CAMERA_ROTATION__180) % 360
        fork_effective = (CAMERA_ROTATION_OFFSET + EXPECTED_CAMERA_ROTATION) % 360

        assert upstream_effective == 270
        assert fork_effective == 90
        assert (fork_effective - upstream_effective) % 360 == 180


    def test_camera_applies_the_default_rotation_to_captured_frames(self):
        """
        `Camera` reads the setting and hands `90 + rotation` to PIL. Verified against the
        real `Camera` class with the picamera-dependent bits mocked out.
        """
        from seedsigner.hardware.camera import Camera

        Camera._instance = None
        camera = Camera.get_instance()
        assert camera._camera_rotation == EXPECTED_CAMERA_ROTATION

        captured = MagicMock()
        with patch("seedsigner.hardware.camera.Image") as mock_image:
            mock_image.open.return_value = captured
            camera._picamera = MagicMock()
            camera.capture_frame()

        captured.rotate.assert_called_once_with(90)
        Camera._instance = None


    def test_all_camera_rotations_are_still_selectable(self):
        """ The fork changes the default only; every rotation stays available. """
        entry = SettingsDefinition.get_settings_entry(SettingsConstants.SETTING__CAMERA_ROTATION)
        option_values = [value for value, _display_name in entry.selection_options]

        assert option_values == [
            SettingsConstants.CAMERA_ROTATION__0,
            SettingsConstants.CAMERA_ROTATION__90,
            SettingsConstants.CAMERA_ROTATION__180,
            SettingsConstants.CAMERA_ROTATION__270,
        ]
        assert entry.visibility == SettingsConstants.VISIBILITY__ADVANCED
