"""3 in Three: recompiler checks and scripted runs of the real game."""
import hashlib
import os
import unittest

from centris.testing import Harness, M68kRecompilerChecks, crop, pixel_counts

H = Harness(__file__)


class RecompilerTest(M68kRecompilerChecks, unittest.TestCase):
    H = H


class GameTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        H.build()

    def test_starts_and_draws(self):
        shot = H.out("smoke.bmp")
        if os.path.exists(shot):
            os.remove(shot)
        r = H.run_game(os.path.join(H.scripts, "smoke.txt"))
        self.assertEqual(r.returncode, 0, r.stderr[-3000:])
        self.assertGreater(len(pixel_counts(shot)), 1, "the screen is blank")

    def test_does_not_stop_at_colour_depth_alert(self):
        shot = H.out("depth.bmp")
        if os.path.exists(shot):
            os.remove(shot)
        r = H.run_script("depth.txt", ["wait 300", "screenshot build/depth.bmp", "quit"])
        self.assertEqual(r.returncode, 0, r.stderr[-3000:])
        alert_text = hashlib.sha256(crop(shot, 135, 212, 495, 225)).hexdigest()
        self.assertNotEqual(alert_text, "e77b37b933ebabbf1c11d3ab63e8ec90a8fb3209bcc654ae642abc1d4ef2bb5c",
                            "the game stopped at its colour-depth requirement alert")

    def test_does_not_stop_at_file_not_found_dialog(self):
        shot = H.out("files.bmp")
        if os.path.exists(shot):
            os.remove(shot)
        r = H.run_script("files.txt", ["wait 800", "screenshot build/files.bmp", "quit"])
        self.assertEqual(r.returncode, 0, r.stderr[-3000:])
        dialog_text = hashlib.sha256(crop(shot, 260, 205, 380, 225)).hexdigest()
        self.assertNotEqual(dialog_text, "6b47a24a77b184573a64890704341e6d925084e01a47ae05661adff069d7c0f1",
                            "the game stopped at its file-not-found dialog")

    def test_title_screen_draws_coloured_text(self):
        shot = H.out("title.bmp")
        if os.path.exists(shot):
            os.remove(shot)
        r = H.run_script("title.txt", ["wait 1000", "screenshot build/title.bmp", "quit"])
        self.assertEqual(r.returncode, 0, r.stderr[-3000:])
        colours = pixel_counts(shot, 0, 20, 640, 480)
        self.assertTrue(any((c >> 16) != (c & 0xFF) or (c >> 16) != ((c >> 8) & 0xFF) for c in colours),
                        f"the title screen has no colour: {sorted(colours)}")

    def test_does_not_report_a_missing_game_font(self):
        shot = H.out("font.bmp")
        if os.path.exists(shot):
            os.remove(shot)
        r = H.run_script("font.txt", ["wait 800", "screenshot build/font.bmp", "quit"])
        self.assertEqual(r.returncode, 0, r.stderr[-3000:])
        message = hashlib.sha256(crop(shot, 210, 302, 425, 318)).hexdigest()
        self.assertNotEqual(message, "ab9466f305a75744a52e8260aa9dcf9f37de5444ac8031c40f40d973d2fa46ef",
                            "the game reported that font 0 is missing")


if __name__ == "__main__":
    unittest.main()
