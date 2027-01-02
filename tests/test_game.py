"""3 in Three: recompiler checks and scripted runs of the real game."""
import hashlib
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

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


PLAYFIELD = (64, 88, 576, 410)
FILL, AMBIENT, WHOLE_SCREEN = range(3)
SYSTEM_7 = 1
CANCEL = 3
CLICK_CANCEL_IN_ORIGINAL_BOX = "click 390 241"


@unittest.skipUnless(sys.platform == "win32" or os.environ.get("DISPLAY"), "needs a display, for example xvfb-run")
class DisplayTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        H.build()

    def setUp(self):
        self.data = tempfile.mkdtemp(prefix="display-", dir=H.out(""))
        self.addCleanup(shutil.rmtree, self.data, True)
        silent = mock.patch.dict(os.environ, SDL_AUDIODRIVER="dummy")
        silent.start()
        self.addCleanup(silent.stop)

    def play(self, size, lines):
        """Run a script on a stage of the given size and return the state after each `look` line."""
        looks, script = [], []
        for line in lines:
            if line == "look":
                looks.append(os.path.join(self.data, f"look{len(looks)}.txt"))
                line = f"dumpwindows {looks[-1]}"
            script.append(line)
        r = H.run_script("display.txt", [*script, "quit"], headless=False, data_dir=self.data, extra_args=("--stage", size))
        self.assertEqual(r.returncode, 0, r.stderr[-3000:])
        states = []
        for path in looks:
            with open(path, encoding="utf-8") as f:
                states.append(dict(part.partition("=")[::2] for part in f.readline().rstrip("\n").split("|")))
        return states

    @staticmethod
    def rect(state, key):
        return tuple(int(v) for v in state[key].split(","))

    def test_playfield_fills_every_shape_of_screen(self):
        for size in ("1920x1080", "1920x1200", "2560x1080"):
            with self.subTest(size=size):
                windowed, full = self.play(size, ["wait 60", "look", "hostkey F11", "wait 60", "look"])
                width, height = self.rect(windowed, "stage")
                self.assertEqual(self.rect(windowed, "shown"), PLAYFIELD)
                x, y, w, h = self.rect(windowed, "picture")
                self.assertEqual(windowed["menubar"], "shown")
                self.assertGreater(y, 0, "the menu bar covers the picture")
                self.assertTrue(abs(y + h - height) <= 1 or abs(w - width) <= 1, (x, y, w, h))
                self.assertEqual(full["menubar"], "hidden")
                width, height = self.rect(full, "stage")
                x, y, w, h = self.rect(full, "picture")
                self.assertTrue(abs(h - height) <= 1 or abs(w - width) <= 1, (x, y, w, h))
                self.assertAlmostEqual(w / h, 512 / 322, delta=0.01)

    def test_pointer_reaches_the_same_pixel_in_every_framing(self):
        for framing in (FILL, AMBIENT, WHOLE_SCREEN):
            with self.subTest(framing=framing):
                set_up = [f"setting video.framing {framing}", "wait 20"]
                state, = self.play("1600x900", [*set_up, "look"])
                x, y, w, h = self.rect(state, "picture")
                left, top, right, bottom = self.rect(state, "shown")
                targets = [(left, top), (right - 1, bottom - 1), (200, 300), (411, 177)]
                lines = []
                for mac_x, mac_y in targets:
                    px = x + (mac_x - left + 0.5) * w / (right - left)
                    py = y + (mac_y - top + 0.5) * h / (bottom - top)
                    lines += [f"hostmove {int(px)} {int(py)}", "wait 5", "look"]
                states = self.play("1600x900", set_up + lines)
                self.assertEqual([self.rect(s, "mouse") for s in states], targets)

    def test_prompt_question_and_save_notice_appear_in_the_interface(self):
        """One run, because the game plays in real time here."""
        before, chapter, asked, answered, system_7, *saving = self.play("1280x800", [
            "wait 1000", "look", "menu 3 2", "wait 900", "look",
            "menu 2 7", "wait 30", "look", f"answer {CANCEL}", "wait 60", "look",
            f"setting video.look {SYSTEM_7}", "menu 2 7", "wait 60", "look",
            CLICK_CANCEL_IN_ORIGINAL_BOX, "wait 60",
            "menu 2 4", *["wait 60", "look"] * 14])
        self.assertEqual(before["prompt"], "")
        self.assertEqual(chapter["prompt"].lower(), "click to continue")
        self.assertEqual((asked["asking"], answered["asking"]), ("1", "0"))
        self.assertIn("1", [s["toasts"] for s in saving], "nothing said that the game was saved")
        self.assertTrue(os.path.exists(os.path.join(self.data, "3 in Three.save")))
        self.assertEqual(system_7["asking"], "0", "the System 7 look must keep the game's own message box")

    @unittest.skipIf(sys.platform == "win32", "needs a limit on the size of files")
    def test_a_save_that_does_not_fit_is_reported(self):
        import resource

        def let_no_file_grow():
            signal.signal(signal.SIGXFSZ, signal.SIG_IGN)
            resource.setrlimit(resource.RLIMIT_FSIZE, (0, 0))

        script = H.out("full_disk.txt")
        looks = ["wait 60", "dumpwindows /dev/stderr"] * 14
        with open(script, "w") as f:
            f.write("\n".join(["wait 1000", "menu 3 2", "wait 900", "menu 2 4", *looks, "quit"]) + "\n")
        H.run_script("prepare.txt", ["quit"], data_dir=self.data)
        r = subprocess.run([H.exe, "--stage", "1280x800", "--script", script, "--data-dir", self.data], cwd=H.root,
                           capture_output=True, text=True, timeout=90, preexec_fn=let_no_file_grow)
        self.assertEqual(r.returncode, 0, r.stderr[-3000:])
        self.assertIn("|asking=1|", r.stderr, "the player was not told")
        self.assertNotIn("|toasts=1", r.stderr, "the game claimed to be saved")


if __name__ == "__main__":
    unittest.main()
