"""Regression checks for Android game text input, Xbox button swapping and MHRise's 60 fps profile."""
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
JAVA = REPO / "android/app/src/main/java/dev/nxnative/android"
HOST = REPO / "dm/host/android"
GAMES = REPO / "dm/games"


class AndroidGameInput(unittest.TestCase):

    def test_text_input_requests_ime_after_dialog_is_shown(self):
        source = (JAVA / "TextInput.java").read_text(encoding="utf-8")
        shown = source.index("d.show();")
        listener = source.index("d.setOnShowListener(x -> {")
        soft_input = source.index("setSoftInputMode(WindowManager.LayoutParams.SOFT_INPUT_STATE_ALWAYS_VISIBLE)")
        listener_end = source.index("        });", listener)
        self.assertLess(listener, shown)
        self.assertLess(listener, soft_input)
        self.assertLess(soft_input, listener_end)
        self.assertIn("imm.showSoftInput(field, InputMethodManager.SHOW_IMPLICIT)", source)
        self.assertIn("d.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener", source)

    def test_xbox_swap_is_per_game_and_only_enabled_for_xbox_devices(self):
        prefs = (JAVA / "Prefs.java").read_text(encoding="utf-8")
        activity = (JAVA / "GameActivity.java").read_text(encoding="utf-8")
        settings = (JAVA / "GameSettings.java").read_text(encoding="utf-8")
        native = (HOST / "input_android.c").read_text(encoding="utf-8")
        mapping = (HOST / "input_map.c").read_text(encoding="utf-8")
        self.assertIn('gameKey("xbox_swap", titleId)', prefs)
        self.assertIn('Prefs.xboxSwap(this, id)', activity)
        self.assertIn('"Swap Xbox buttons"', settings)
        self.assertIn('getenv("DM_XBOX_SWAP")', native)
        self.assertIn("xbox_device(name)", native)
        self.assertIn("if (p->xbox_swap)", mapping)
        self.assertIn("DM_BTN_A) swapped |= DM_BTN_B", mapping)
        self.assertIn("DM_BTN_X) swapped |= DM_BTN_Y", mapping)

    def test_mhrise_1601_profile_enables_60_fps(self):
        profile = (GAMES / "0100B04011742000/game.tsv").read_text(encoding="utf-8")
        self.assertIn("version\\t16.0.1", profile)
        self.assertIn("fps_target\\t60", profile)
        self.assertIn("present_interval\\tdisplay", profile)


if __name__ == "__main__":
    unittest.main()
