"""Exercise PiNT's update controls without creating a window or using the network."""

from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from gui.updates import UpdateControl
from updater import UpdateError


class UpdateControlTests(unittest.TestCase):
    def setUp(self):
        self.root = Mock()
        self.settings = SimpleNamespace(check_updates_on_startup=False)

    def control(self):
        with patch("gui.updates.widgets.primary_button"), patch("gui.updates.ctk.CTkLabel"), \
                patch("gui.updates.theme.font"):
            control = UpdateControl(Mock(), self.root, self.settings)
        control._show_release = Mock()
        return control

    def test_no_automatic_check_unless_enabled_and_still_enabled(self):
        self.control()
        self.root.after.assert_not_called()
        self.settings.check_updates_on_startup = True
        control = self.control()
        callback = self.root.after.call_args.args[1]
        self.settings.check_updates_on_startup = False
        with patch.object(control, "check") as check:
            callback()
            check.assert_not_called()

    @patch("gui.updates.threading.Thread")
    def test_background_failure_is_quiet_and_manual_check_reports_it(self, thread):
        self.settings.check_updates_on_startup = True
        control = self.control()
        with patch("gui.updates.updater.check_for_update", side_effect=UpdateError("Offline")):
            self.root.after.call_args.args[1]()
            control.check()
            thread.assert_called_once()
            for automatic in (True, False):
                if not automatic:
                    control.check()
                # Run the worker explicitly. The UI only changes on the next Tk poll.
                control._status.configure.reset_mock()
                task = thread.call_args.kwargs
                task["target"](*task["args"])
                control._status.configure.assert_not_called()
                self.root.after.call_args.args[1]()
                self.assertFalse(control._busy)
                if automatic:
                    control._status.configure.assert_not_called()
                else:
                    self.assertEqual(control._status.configure.call_args.kwargs["text"], "Offline")
        control._show_release.assert_not_called()

    @patch("gui.updates.threading.Thread")
    def test_manual_check_replaces_pending_startup_check(self, thread):
        self.settings.check_updates_on_startup = True
        control = self.control()
        control.check()
        self.root.after_cancel.assert_called_once_with(self.root.after.return_value)
        thread.assert_called_once()

    def test_equal_version_only_reports_on_manual_check(self):
        control = self.control()
        control._checked(True, None)
        control._status.configure.assert_not_called()
        control._checked(False, None)
        self.assertIn("up to date", control._status.configure.call_args.kwargs["text"])

    @patch("gui.updates.filedialog.askdirectory", return_value="")
    @patch("gui.updates.updater.download_update")
    def test_offer_and_dismissal_do_not_download(self, download, choose):
        control = self.control()
        control._checked(False, SimpleNamespace(version="2.0.0"))
        control._show_release.assert_called_once()
        control._dialog = Mock()
        control._choose_folder()
        choose.assert_called_once()
        control._close()
        download.assert_not_called()
        self.assertIsNone(control._dialog)

    @patch("gui.updates.filedialog.askdirectory", return_value="location")
    @patch("gui.updates.threading.Thread")
    def test_progress_and_cancellation_reach_worker(self, thread, choose):
        control = self.control()
        control._release = SimpleNamespace(size=100)
        control._dialog, control._bar, control._notes = Mock(), Mock(), Mock()
        control._download, control._later, control._info = Mock(), Mock(), Mock()
        control._choose_folder()
        task, events = thread.call_args.kwargs["args"]
        self.assertEqual(task.args[1], Path("location"))
        events.put(10)
        events.put(65)
        self.root.after.call_args.args[1]()
        control._bar.set.assert_called_with(0.65)
        control._close()
        self.assertTrue(task.args[2].is_set())
        events.put(UpdateError("Download cancelled."))
        self.root.after.call_args.args[1]()
        self.assertFalse(control._busy)
        self.assertEqual(control._download.configure.call_args.kwargs["state"], "normal")
