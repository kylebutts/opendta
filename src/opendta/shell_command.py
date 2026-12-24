"""Install the `opendta` command in the user's PATH (Help > Install 'opendta' Command).

Works from the packaged application and from a source install:

- macOS: symlink in /usr/local/bin (asks for the administrator password with
  osascript when that folder is not writable, like "Install 'code' in PATH").
- Linux: symlink in /usr/local/bin when writable, otherwise in ~/.local/bin.
- Windows: adds the folder of the executable (or of the console script in a
  source install) to the user's Path in the registry and tells the other
  windows (WM_SETTINGCHANGE), so new terminals find `opendta`.
"""

from __future__ import annotations

import os
import shlex
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path, PureWindowsPath

from . import i18n

NAME = "opendta"
MACOS_BIN = Path("/usr/local/bin")
LINUX_BIN = Path("/usr/local/bin")


class ShellCommandError(Exception):
    pass


@dataclass
class InstallResult:
    command: Path | PureWindowsPath  # the command that was installed (or where Windows looks for it)
    directory: Path | PureWindowsPath  # folder that must be in PATH
    already: bool = False              # it was already installed there
    on_path: bool = True               # the folder is already in PATH (or was added to it)


# ---------------------------------------------------------------------------
# POSIX (macOS and Linux)
# ---------------------------------------------------------------------------

def _posix_payload() -> tuple[Path | None, str | None]:
    """(symlink target, wrapper script). Frozen builds link to the executable; a source
    install links to the console script next to the Python interpreter, or writes a small
    wrapper when the project was not installed with pip."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).absolute(), None
    python = Path(sys.executable).absolute()
    script = python.parent / NAME
    if script.is_file():
        return script, None
    text = f'#!/bin/sh\nexec {shlex.quote(str(python))} -m opendta "$@"\n'
    return None, text


def _same_command(dest: Path, target: Path | None, wrapper: str | None) -> bool:
    try:
        if wrapper is None:
            # also true when the console script itself is at dest (Python in /usr/local/bin):
            # a link there would replace the script and point to itself
            return dest.samefile(target)
        return (dest.is_file() and not dest.is_symlink()
                and dest.read_text(encoding="utf-8", errors="replace") == wrapper)
    except OSError:
        return False


def _replaceable(dest: Path) -> bool:
    """A link or a wrapper from an earlier installation. Any other file (a console script
    from pip, a script of the user's) is not ours to delete."""
    if dest.is_symlink():
        return True
    try:
        text = dest.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return False
    return text.startswith("#!/bin/sh\nexec ") and text.endswith(' -m opendta "$@"\n')


def _install_file(dest: Path, target: Path | None, wrapper: str | None) -> None:
    if dest.is_dir():
        raise ShellCommandError(f"{dest} is a directory")
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.is_symlink() or dest.exists():
        if not _replaceable(dest):
            raise ShellCommandError(i18n.L(
                f"{dest} already exists and was not created by OpenDTA. Rename or remove it "
                "and try again.",
                f"{dest} já existe e não foi criado pelo OpenDTA. Renomeie ou remova esse "
                "arquivo e tente de novo."))
        dest.unlink()
    if wrapper is None:
        dest.symlink_to(target)
    else:
        dest.write_text(wrapper, encoding="utf-8")
        dest.chmod(0o755)


def _admin_shell_command(dest: Path, target: Path | None, wrapper: str | None) -> str:
    q = shlex.quote
    if wrapper is None:
        action = f"rm -f {q(str(dest))} && ln -s {q(str(target))} {q(str(dest))}"
    else:
        # printf %b with \n escapes: one line, safe inside an AppleScript string
        escaped = wrapper.replace("\\", "\\\\").replace("\n", "\\n")
        action = (f"rm -f {q(str(dest))} && printf '%b' {q(escaped)} > {q(str(dest))} "
                  f"&& chmod 755 {q(str(dest))}")
    return f"mkdir -p {q(str(dest.parent))} && {action}"


def _run_osascript_admin(shell_command: str) -> None:
    escaped = shell_command.replace("\\", "\\\\").replace('"', '\\"')
    script = f'do shell script "{escaped}" with administrator privileges'
    try:
        proc = subprocess.run(["osascript", "-e", script], capture_output=True, text=True)
    except OSError as exc:
        raise ShellCommandError(f"could not ask for administrator privileges: {exc}") from exc
    if proc.returncode != 0:
        detail = (proc.stderr or proc.stdout).strip()
        if not detail or "(-128)" in detail:        # userCanceledErr, in any system language
            detail = i18n.L("The administrator password prompt was cancelled.",
                            "O pedido da senha de administrador foi cancelado.")
        raise ShellCommandError(detail)


def _dir_on_path(directory: Path) -> bool:
    """Whether a new terminal will find `directory` in PATH. macOS GUI apps get a
    minimal PATH from Finder, so the system files (/etc/paths and /etc/paths.d) count too."""
    d = os.path.normcase(os.path.abspath(os.path.expanduser(str(directory))))
    entries = os.environ.get("PATH", "").split(os.pathsep)
    if sys.platform == "darwin":
        try:
            entries += Path("/etc/paths").read_text(encoding="utf-8").splitlines()
            entries += [line for p in sorted(Path("/etc/paths.d").glob("*"))
                        for line in p.read_text(encoding="utf-8").splitlines()]
        except OSError:
            pass
    for entry in entries:
        entry = entry.strip()
        if entry and os.path.normcase(os.path.abspath(os.path.expanduser(entry))) == d:
            return True
    return False


def _install_posix(bin_dir: Path, *, allow_admin: bool) -> InstallResult:
    target, wrapper = _posix_payload()
    dest = bin_dir / NAME
    already = _same_command(dest, target, wrapper)
    if not already:
        try:
            _install_file(dest, target, wrapper)
        except IsADirectoryError as exc:
            raise ShellCommandError(f"{dest} is a directory") from exc
        except PermissionError as exc:
            if not allow_admin:
                raise ShellCommandError(f"cannot write to {bin_dir}: {exc}") from exc
            _run_osascript_admin(_admin_shell_command(dest, target, wrapper))
        except OSError as exc:
            raise ShellCommandError(f"cannot install {dest}: {exc}") from exc
    return InstallResult(dest, bin_dir, already=already, on_path=_dir_on_path(bin_dir))


def _on_disk_image(exe: Path) -> bool:
    """Whether the .app was opened from the mounted .dmg (a read-only volume) or from the
    temporary copy that macOS makes of a downloaded app (App Translocation). That path
    disappears when the image is ejected or the app is closed."""
    if "AppTranslocation" in exe.parts:
        return True
    return sys.platform == "darwin" and bool(os.statvfs(exe).f_flag & os.ST_RDONLY)


def install_macos(bin_dir: Path | None = None) -> InstallResult:
    if getattr(sys, "frozen", False) and _on_disk_image(Path(sys.executable)):
        raise ShellCommandError(i18n.L(
            "OpenDTA is running from the disk image or from a temporary copy. Move it to the "
            "Applications folder, open it from there and try again.",
            "O OpenDTA está sendo executado da imagem de disco ou de uma cópia temporária. "
            "Mova-o para a pasta Aplicativos, abra-o de lá e tente de novo."))
    return _install_posix(bin_dir or MACOS_BIN, allow_admin=True)


def install_linux(system_bin: Path | None = None, home: Path | None = None) -> InstallResult:
    system_bin = system_bin or LINUX_BIN
    home = home or Path.home()
    if system_bin.is_dir() and os.access(system_bin, os.W_OK):
        bin_dir = system_bin
    else:
        bin_dir = home / ".local" / "bin"
        try:
            bin_dir.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            raise ShellCommandError(f"cannot create {bin_dir}: {exc}") from exc
    return _install_posix(bin_dir, allow_admin=False)


# ---------------------------------------------------------------------------
# Windows
# ---------------------------------------------------------------------------

def _broadcast_environment_change() -> None:
    import ctypes
    HWND_BROADCAST = 0xFFFF
    WM_SETTINGCHANGE = 0x001A
    SMTO_ABORTIFHUNG = 0x0002
    result = ctypes.c_ulong()
    ctypes.windll.user32.SendMessageTimeoutW(
        HWND_BROADCAST, WM_SETTINGCHANGE, 0, ctypes.c_wchar_p("Environment"),
        SMTO_ABORTIFHUNG, 5000, ctypes.byref(result))


def _same_windows_dir(entry: str, folder: PureWindowsPath) -> bool:
    entry = entry.strip().strip('"')
    if not entry:
        return False
    import ntpath
    a = ntpath.normcase(ntpath.normpath(os.path.expandvars(entry)))
    b = ntpath.normcase(ntpath.normpath(str(folder)))
    return a == b


def _windows_launcher(folder: PureWindowsPath, frozen: bool) -> None:
    """In a source install the console script (opendta.exe) sits next to python.exe; if
    the project was run without installing it, write an opendta.cmd that calls python -m."""
    if frozen:
        return
    folder_path = Path(str(folder))
    if (folder_path / "opendta.exe").exists() or (folder_path / "opendta.cmd").exists():
        return
    # %~dp0 is the folder of the .cmd, the same as Python's: cmd does not read the file as
    # UTF-8, so a folder with accents (C:\Users\João) cannot be written in it
    wrapper = f'@"%~dp0{PureWindowsPath(sys.executable).name}" -m opendta %*\n'
    try:
        (folder_path / "opendta.cmd").write_text(wrapper, encoding="utf-8")
    except OSError as exc:
        raise ShellCommandError(f"cannot write opendta.cmd in {folder}: {exc}") from exc


def install_windows(registry=None, *, executable: str | None = None,
                    frozen: bool | None = None, broadcast=None) -> InstallResult:
    if sys.platform != "win32" and registry is None:
        raise ShellCommandError("not on Windows")
    if registry is None:
        import winreg as registry
    if broadcast is None:
        broadcast = _broadcast_environment_change
    if frozen is None:
        frozen = bool(getattr(sys, "frozen", False))
    exe = PureWindowsPath(executable if executable is not None else sys.executable)
    folder = exe.parent
    _windows_launcher(folder, frozen)

    key_name = "Environment"
    access = registry.KEY_READ | registry.KEY_SET_VALUE
    try:
        with registry.OpenKey(registry.HKEY_CURRENT_USER, key_name, 0, access) as key:
            try:
                value, value_type = registry.QueryValueEx(key, "Path")
            except FileNotFoundError:
                value, value_type = "", registry.REG_EXPAND_SZ
            entries = [e.strip() for e in str(value).split(";") if e.strip()]
            already = any(_same_windows_dir(e, folder) for e in entries)
            if not already:
                entries.append(str(folder))
                if value_type not in (registry.REG_SZ, registry.REG_EXPAND_SZ):
                    value_type = registry.REG_EXPAND_SZ
                registry.SetValueEx(key, "Path", 0, value_type, ";".join(entries))
    except OSError as exc:
        raise ShellCommandError(f"cannot update the user Path: {exc}") from exc
    if not already:
        broadcast()
    return InstallResult(exe, folder, already=already, on_path=True)


# ---------------------------------------------------------------------------

def install() -> InstallResult:
    if sys.platform == "darwin":
        return install_macos()
    if sys.platform == "win32":
        return install_windows()
    return install_linux()
