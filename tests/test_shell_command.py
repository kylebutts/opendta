"""Installing the opendta command in PATH (Help > Install 'opendta' Command in PATH)."""

import os
import sys
from pathlib import Path, PureWindowsPath
from types import SimpleNamespace

import pytest

from opendta import shell_command


def _freeze(monkeypatch, exe: Path) -> None:
    exe.parent.mkdir(parents=True, exist_ok=True)
    exe.write_bytes(b"")
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", str(exe))


def test_install_macos_symlinks_the_bundle_executable(tmp_path, monkeypatch):
    exe = tmp_path / "OpenDTA.app/Contents/MacOS/OpenDTA"
    _freeze(monkeypatch, exe)
    bin_dir = tmp_path / "bin"
    monkeypatch.setenv("PATH", str(bin_dir) + os.pathsep + "/usr/bin")

    res = shell_command.install_macos(bin_dir)
    dest = bin_dir / "opendta"
    assert dest.is_symlink() and dest.resolve() == exe.resolve()
    assert res.command == dest and res.directory == bin_dir
    assert not res.already and res.on_path

    again = shell_command.install_macos(bin_dir)
    assert again.already and again.on_path


def test_install_macos_detects_missing_path(tmp_path, monkeypatch):
    exe = tmp_path / "OpenDTA.app/Contents/MacOS/OpenDTA"
    _freeze(monkeypatch, exe)
    bin_dir = tmp_path / "bin"
    monkeypatch.setenv("PATH", "/usr/bin:/bin")
    res = shell_command.install_macos(bin_dir)
    assert (bin_dir / "opendta").is_symlink()
    assert not res.on_path


def test_source_install_links_console_script(tmp_path, monkeypatch):
    python = tmp_path / "venv/bin/python"
    python.parent.mkdir(parents=True)
    python.write_bytes(b"")
    script = python.parent / "opendta"
    script.write_text("#!/bin/sh\n")
    monkeypatch.setattr(sys, "frozen", False, raising=False)
    monkeypatch.setattr(sys, "executable", str(python))
    res = shell_command.install_macos(tmp_path / "bin")
    dest = tmp_path / "bin/opendta"
    assert dest.is_symlink() and dest.resolve() == script.resolve()
    assert not res.already


def test_source_install_writes_wrapper_without_console_script(tmp_path, monkeypatch):
    python = tmp_path / "venv/bin/python"
    python.parent.mkdir(parents=True)
    python.write_bytes(b"")
    monkeypatch.setattr(sys, "frozen", False, raising=False)
    monkeypatch.setattr(sys, "executable", str(python))
    shell_command.install_macos(tmp_path / "bin")
    dest = tmp_path / "bin/opendta"
    text = dest.read_text(encoding="utf-8")
    assert text.startswith("#!/bin/sh\nexec ")
    assert "'-m'" not in text and "-m opendta \"$@\"" in text
    if os.name != "nt":          # Windows has no executable bit
        assert dest.stat().st_mode & 0o111


def test_console_script_already_in_the_folder_is_kept(tmp_path, monkeypatch):
    # Python in /usr/local/bin: pip put the console script exactly where the link would go
    (tmp_path / "python3").write_bytes(b"")
    script = tmp_path / "opendta"
    script.write_text("#!/usr/local/bin/python3\n")
    monkeypatch.setattr(sys, "frozen", False, raising=False)
    monkeypatch.setattr(sys, "executable", str(tmp_path / "python3"))
    res = shell_command.install_linux(system_bin=tmp_path, home=tmp_path / "home")
    assert res.already and res.command == script
    assert not script.is_symlink() and script.read_text() == "#!/usr/local/bin/python3\n"


@pytest.mark.parametrize("frozen", [True, False])
def test_a_file_that_is_not_ours_is_not_replaced(tmp_path, monkeypatch, frozen):
    _freeze(monkeypatch, tmp_path / "app/python")
    monkeypatch.setattr(sys, "frozen", frozen)
    monkeypatch.setattr(shell_command, "_run_osascript_admin", lambda cmd: pytest.fail(cmd))
    dest = tmp_path / "bin/opendta"
    dest.parent.mkdir()
    dest.write_bytes(b"someone else's program \xff\xfe")
    with pytest.raises(shell_command.ShellCommandError, match="not created by OpenDTA"):
        shell_command.install_macos(dest.parent)
    assert dest.read_bytes() == b"someone else's program \xff\xfe"


def test_an_older_link_or_wrapper_is_replaced(tmp_path, monkeypatch):
    dest = tmp_path / "bin/opendta"
    monkeypatch.setattr(sys, "frozen", False, raising=False)
    monkeypatch.setattr(sys, "executable", str(tmp_path / "venv/bin/python"))
    shell_command.install_macos(dest.parent)
    assert dest.is_file() and not dest.is_symlink()
    for exe in (tmp_path / "old/OpenDTA", tmp_path / "new/OpenDTA"):
        _freeze(monkeypatch, exe)
        assert not shell_command.install_macos(dest.parent).already
        assert dest.is_symlink() and dest.resolve() == exe.resolve()


def test_macos_asks_for_admin_when_not_writable(tmp_path, monkeypatch):
    exe = tmp_path / "OpenDTA.app/Contents/MacOS/OpenDTA"
    _freeze(monkeypatch, exe)
    bin_dir = tmp_path / "bin"
    calls = []

    def deny(dest, target, wrapper):
        raise PermissionError("denied")

    def fake_admin(shell_cmd):
        calls.append(shell_cmd)
        dest = bin_dir / "opendta"
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.symlink_to(exe)

    monkeypatch.setattr(shell_command, "_install_file", deny)
    monkeypatch.setattr(shell_command, "_run_osascript_admin", fake_admin)
    res = shell_command.install_macos(bin_dir)
    assert len(calls) == 1 and "mkdir -p" in calls[0] and "ln -s" in calls[0]
    assert (bin_dir / "opendta").is_symlink() and not res.already


def test_macos_does_not_link_to_a_disk_image(tmp_path, monkeypatch):
    bin_dir = tmp_path / "bin"
    # the temporary copy of App Translocation
    _freeze(monkeypatch, tmp_path / "AppTranslocation/1A2B/d/OpenDTA.app/Contents/MacOS/OpenDTA")
    with pytest.raises(shell_command.ShellCommandError, match="Applications folder"):
        shell_command.install_macos(bin_dir)
    # the mounted .dmg
    _freeze(monkeypatch, tmp_path / "OpenDTA.app/Contents/MacOS/OpenDTA")
    monkeypatch.setattr(sys, "platform", "darwin")
    monkeypatch.setattr(os, "ST_RDONLY", 1, raising=False)
    monkeypatch.setattr(os, "statvfs", lambda path: SimpleNamespace(f_flag=1), raising=False)
    with pytest.raises(shell_command.ShellCommandError, match="Applications folder"):
        shell_command.install_macos(bin_dir)
    assert not bin_dir.exists()


def test_cancelled_password_prompt_has_a_clear_message(monkeypatch):
    def run(args, **kwargs):
        assert args[0] == "osascript"
        return SimpleNamespace(returncode=1, stdout="",
                               stderr="0:119: execution error: User canceled. (-128)\n")
    monkeypatch.setattr(shell_command.subprocess, "run", run)
    with pytest.raises(shell_command.ShellCommandError) as err:
        shell_command._run_osascript_admin("true")
    assert str(err.value) == "The administrator password prompt was cancelled."


def test_admin_shell_command_wrapper_is_one_line(tmp_path):
    dest = tmp_path / "bin/opendta"
    cmd = shell_command._admin_shell_command(dest, None, "#!/bin/sh\nexec x \"$@\"\n")
    assert "\n" not in cmd and "printf" in cmd and "chmod 755" in cmd


def test_install_linux_prefers_writable_usr_local(tmp_path, monkeypatch):
    exe = tmp_path / "dist/OpenDTA/OpenDTA"
    _freeze(monkeypatch, exe)
    system_bin = tmp_path / "usrbin"
    system_bin.mkdir()
    monkeypatch.setenv("PATH", str(system_bin))
    res = shell_command.install_linux(system_bin=system_bin, home=tmp_path / "home")
    assert res.command == system_bin / "opendta"
    assert (system_bin / "opendta").resolve() == exe.resolve()
    assert not res.already and res.on_path


def test_install_linux_falls_back_to_local_bin(tmp_path, monkeypatch):
    exe = tmp_path / "dist/OpenDTA/OpenDTA"
    _freeze(monkeypatch, exe)
    home = tmp_path / "home"
    local = home / ".local/bin"
    monkeypatch.setenv("PATH", str(local))
    res = shell_command.install_linux(system_bin=tmp_path / "missing", home=home)
    assert res.command == local / "opendta"
    assert (local / "opendta").resolve() == exe.resolve()
    assert not res.already and res.on_path


def test_windows_wrapper_works_in_a_folder_with_accents(tmp_path, monkeypatch):
    folder = tmp_path / "João"
    folder.mkdir()
    monkeypatch.setattr(sys, "executable", r"C:\Users\João\Python312\python.exe")
    shell_command._windows_launcher(folder, frozen=False)
    text = (folder / "opendta.cmd").read_bytes().decode("ascii")
    assert text.splitlines() == ['@"%~dp0python.exe" -m opendta %*']


def test_install_windows_adds_folder_to_user_path():
    class Key:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    class FakeWinreg:
        HKEY_CURRENT_USER = object()
        KEY_READ = 1
        KEY_SET_VALUE = 2
        REG_SZ = 1
        REG_EXPAND_SZ = 2

        def __init__(self, value=None, value_type=None):
            self.value = value
            self.value_type = value_type
            self.sets = []

        def OpenKey(self, root, name, *args):
            assert root is self.HKEY_CURRENT_USER and name == "Environment"
            return Key()

        def QueryValueEx(self, key, name):
            assert name == "Path"
            if self.value is None:
                raise FileNotFoundError(name)
            return self.value, self.value_type

        def SetValueEx(self, key, name, reserved, value_type, value):
            self.sets.append((name, value_type, value))
            self.value, self.value_type = value, value_type

    exe = r"C:\Users\me\AppData\Local\Programs\OpenDTA\OpenDTA.exe"
    folder = r"C:\Users\me\AppData\Local\Programs\OpenDTA"
    reg = FakeWinreg(r"C:\Windows\System32;C:\Users\me\bin", FakeWinreg.REG_EXPAND_SZ)
    calls = []
    res = shell_command.install_windows(
        reg, executable=exe, frozen=True, broadcast=lambda: calls.append(1))
    assert res.command == PureWindowsPath(exe)
    assert res.directory == PureWindowsPath(folder)
    assert not res.already and res.on_path and calls == [1]
    assert reg.sets == [("Path", FakeWinreg.REG_EXPAND_SZ,
                         r"C:\Windows\System32;C:\Users\me\bin;" + folder)]

    # same folder with different case and a trailing backslash: already installed
    reg2 = FakeWinreg(r"C:\Apps\opendta\;C:\x", FakeWinreg.REG_SZ)
    calls2 = []
    res2 = shell_command.install_windows(
        reg2, executable=r"c:\apps\OpenDTA\OpenDTA.exe", frozen=True,
        broadcast=lambda: calls2.append(1))
    assert res2.already and not reg2.sets and calls2 == []

    # no Path value yet
    reg3 = FakeWinreg(None, None)
    shell_command.install_windows(
        reg3, executable=exe, frozen=True, broadcast=lambda: None)
    assert reg3.sets == [("Path", FakeWinreg.REG_EXPAND_SZ, folder)]


@pytest.mark.parametrize("args, redirected, expected", [
    (["--console"], [], ["CONIN$", "CONOUT$", "CONOUT$"]),
    (["--console"], ["stdin"], ["stdin", "CONOUT$", "CONOUT$"]),
    (["--console"], ["stdout"], ["CONIN$", "stdout", "CONOUT$"]),
    (["-b", "do", "x.do"], ["stderr"], ["CONIN$", "CONOUT$", "stderr"]),
    # the interface does not attach: closing the terminal would close it as well
    ([], [], [None, None, None]),
    (["x.do"], [], [None, None, None]),
])
def test_windows_launcher_attaches_to_the_terminal(monkeypatch, args, redirected, expected):
    import ctypes
    import importlib.util
    path = Path(__file__).resolve().parents[1] / "packaging" / "launcher.py"
    spec = importlib.util.spec_from_file_location("opendta_launcher", path)
    launcher = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(launcher)
    kernel32 = SimpleNamespace(AttachConsole=lambda pid: 1)
    with monkeypatch.context() as m:
        m.setattr(ctypes, "windll", SimpleNamespace(kernel32=kernel32), raising=False)
        m.setattr(launcher, "open", lambda name, *a, **k: name, raising=False)
        m.setattr(sys, "platform", "win32")
        m.setattr(sys, "frozen", True, raising=False)
        m.setattr(sys, "argv", ["opendta", *args])
        for name in ("stdin", "stdout", "stderr"):
            m.setattr(sys, name, name if name in redirected else None)
        launcher._attach_windows_console()
        streams = [sys.stdin, sys.stdout, sys.stderr]
    assert streams == expected


def test_gui_help_menu_installs_the_command(tmp_path, monkeypatch):
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    QtWidgets = pytest.importorskip("PySide6.QtWidgets")
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])  # noqa: F841
    monkeypatch.setenv("OPENDTA_SETTINGS", str(tmp_path / "prefs.ini"))
    from PySide6.QtWidgets import QMessageBox
    from opendta import i18n
    from opendta.gui.main_window import MainWindow

    result = shell_command.InstallResult(tmp_path / "bin/opendta", tmp_path / "bin")
    monkeypatch.setattr(shell_command, "install", lambda: result)
    shown = []
    monkeypatch.setattr(QMessageBox, "information",
                        lambda *args, **kwargs: shown.append(args[2]))
    w = MainWindow()
    try:
        help_menu = [a for a in w.menuBar().actions() if a.text() == "&Help"][0].menu()
        act = [a for a in help_menu.actions()
               if a.text() == "Install 'opendta' Command in PATH"]
        assert len(act) == 1
        act[0].trigger()
        # on Windows the message shows the folder that was added to the user PATH
        assert str(tmp_path / ("bin" if sys.platform == "win32" else "bin/opendta")) in shown[-1]
        i18n.set_language("pt")
        assert i18n.tr("Install 'opendta' Command in PATH") == \
            "Instalar o comando 'opendta' no PATH"
    finally:
        i18n.set_language("en")
        w.close()


def test_install_dispatches_by_platform(monkeypatch):
    sentinel = shell_command.InstallResult(Path("x"), Path("."))
    monkeypatch.setattr(shell_command, "install_macos", lambda: sentinel)
    monkeypatch.setattr(shell_command, "install_linux", lambda: sentinel)
    monkeypatch.setattr(shell_command, "install_windows", lambda: sentinel)
    for platform in ("darwin", "win32", "linux"):
        monkeypatch.setattr(sys, "platform", platform)
        assert shell_command.install() is sentinel
