"""PiNT's About control and non-modal update window."""

from functools import partial
from pathlib import Path
from queue import Empty, SimpleQueue
import threading
from tkinter import filedialog

import customtkinter as ctk

from gui import theme, widgets
import updater


def _worker(task, events):
    """Workers only handle data. All Tk access stays on the main thread."""
    try:
        events.put(task())
    except updater.UpdateError as exc:
        events.put(exc)
    except Exception:
        events.put(updater.UpdateError("The update could not be completed. Please try again."))


class UpdateControl:
    def __init__(self, parent, root, settings):
        self._root = root
        self._settings = settings
        self._busy = False
        self._dialog = None
        self._startup = None
        self._button = widgets.primary_button(parent, "Check for updates", self.check, width=164)
        self._button.pack(pady=(10, 2))
        self._status = ctk.CTkLabel(parent, text="", text_color=theme.FG_DIM,
                                    font=theme.font(12), height=20, wraplength=440)
        self._status.pack()
        if settings.check_updates_on_startup:
            self._startup = root.after(1000, self._check_on_launch)

    def _check_on_launch(self):
        self._startup = None
        if self._settings.check_updates_on_startup:
            self.check(automatic=True)

    def check(self, automatic=False):
        if self._startup is not None:
            self._root.after_cancel(self._startup)
            self._startup = None
        if self._busy:
            return
        if self._dialog is not None:
            if not automatic:
                self._dialog.lift()
            return
        self._button.configure(state="disabled", text="Checking…")
        self._status.configure(text="")
        self._start(updater.check_for_update, partial(self._checked, automatic))

    def _start(self, task, done, *, events=None):
        self._busy = True
        downloading = events is not None
        if events is None:
            events = SimpleQueue()

        def poll():
            latest = None
            try:
                while True:
                    result = events.get_nowait()
                    if not isinstance(result, int):
                        self._busy = False
                        done(result)
                        return
                    latest = result
            except Empty:
                # Redraw once per frame even when many chunks arrived together.
                if latest is not None:
                    self._bar.set(latest / self._release.size)
                self._root.after(80, poll)

        # Let the download worker clean up its temporary directory on exit.
        threading.Thread(target=_worker, args=(task, events), daemon=not downloading).start()
        self._root.after(80, poll)

    def _checked(self, automatic, result):
        self._button.configure(state="normal", text="Check for updates")
        if isinstance(result, updater.UpdateError):
            if not automatic:
                self._status.configure(text=str(result), text_color=theme.WARNING)
        elif result is None:
            if not automatic:
                self._status.configure(text="PiNT is up to date.", text_color=theme.SUCCESS)
        elif not automatic or self._settings.check_updates_on_startup:
            self._release = result
            self._status.configure(text=f"Version {result.version} is available.", text_color=theme.ACCENT)
            self._show_release()

    def _show_release(self):
        release = self._release
        window = self._dialog = ctk.CTkToplevel(self._root, fg_color=theme.BG)
        window.title("PiNT update")
        window.transient(self._root)
        window.protocol("WM_DELETE_WINDOW", self._close)
        window.bind("<Escape>", lambda event: self._close())
        window.bind("<Destroy>", self._on_destroy, add="+")
        window.geometry("520x430")
        window.minsize(440, 360)

        self._heading = ctk.CTkLabel(window, text=f"PiNT {release.version} is available",
                                     text_color=theme.FG, font=theme.font(21, "bold"))
        self._heading.pack(anchor="w", padx=22, pady=(18, 2))
        ctk.CTkLabel(window, text=f"Installed version {updater.APP_VERSION}     •     "
                     f"{release.filename}     •     {release.size / 1_000_000:.1f} MB",
                     font=theme.font(12), text_color=theme.FG_DIM).pack(anchor="w", padx=22)

        actions = ctk.CTkFrame(window, fg_color="transparent")
        actions.pack(side="bottom", fill="x", padx=22, pady=(8, 18))
        self._download = widgets.primary_button(actions, "Download update…", self._choose_folder, width=162)
        self._download.pack(side="right")
        self._later = widgets.secondary_button(actions, "Not now", self._close, width=132)
        self._later.pack(side="right", padx=(0, 10))
        self._info = ctk.CTkLabel(window, font=theme.font(12), text_color=theme.FG_DIM,
                                  text="Choose a folder to save the update. Installation is manual.",
                                  wraplength=390, justify="left", anchor="w", height=38)
        self._info.pack(side="bottom", fill="x", padx=22, pady=(6, 0))
        self._bar = ctk.CTkProgressBar(window, progress_color=theme.ACCENT,
                                       fg_color=theme.DIVIDER, height=5)
        self._notes = ctk.CTkTextbox(window, fg_color=theme.PANEL, text_color=theme.FG,
                                     font=theme.font(13), wrap="word", padx=12, pady=10)
        self._notes.pack(fill="both", expand=True, padx=22, pady=(10, 8))
        self._set_notes(release.notes or "No release notes were provided.")
        window.lift()

    def _set_notes(self, text):
        self._notes.configure(state="normal")
        self._notes.delete("1.0", "end")
        self._notes.insert("1.0", text)
        self._notes.configure(state="disabled")

    def _choose_folder(self):
        if self._busy:
            return
        downloads = Path.home() / "Downloads"
        folder = filedialog.askdirectory(parent=self._dialog, mustexist=True,
                                         title="Save PiNT update in this folder",
                                         initialdir=str(downloads if downloads.is_dir() else Path.home()))
        if not folder or self._dialog is None:
            return
        self._download.configure(state="disabled", text="Downloading…")
        self._later.configure(text="Cancel download")
        self._info.configure(text="Downloading from GitHub and checking SHA-256…", text_color=theme.FG_DIM)
        self._bar.set(0)
        self._bar.pack(side="bottom", fill="x", padx=22, before=self._notes)
        self._cancel = threading.Event()
        events = SimpleQueue()
        task = partial(updater.download_update, self._release, Path(folder), self._cancel, events.put)
        self._start(task, self._downloaded, events=events)

    def _on_destroy(self, event):
        if event.widget is self._dialog and self._busy:
            self._cancel.set()

    def _close(self):
        if self._busy:
            self._cancel.set()
            self._later.configure(text="Cancelling…", state="disabled")
            return
        self._dialog.destroy()
        self._dialog = None

    def _downloaded(self, result):
        self._bar.pack_forget()
        self._later.configure(text="Close", state="normal")
        if isinstance(result, updater.UpdateError):
            self._info.configure(text=str(result), text_color=theme.WARNING)
            self._download.configure(text="Try again…", state="normal")
            return
        self._heading.configure(text="Download complete")
        self._download.pack_forget()
        self._info.configure(text="The file size and SHA-256 match the GitHub release.",
                             text_color=theme.SUCCESS)
        install = ("Extract the ZIP and replace your copy of PiNT.app." if result.suffix == ".zip"
                   else "Use the downloaded EXE in place of your previous copy of PiNT.")
        self._set_notes(f"Saved to\n{result}\n\nExport any scan results you want to keep, "
                        f"then quit PiNT. {install}\n\nYour saved settings will be kept.")
        self._status.configure(text=f"Version {self._release.version} downloaded.", text_color=theme.SUCCESS)
