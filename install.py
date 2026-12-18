# SPDX-License-Identifier: GPL-2.0-or-later
"""Customize the user's existing Cinnamon menu."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

source = Path(__file__).resolve().parent
data = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share")
uuid = "menu@cinnamon.org"
dest = data / "cinnamon/applets" / uuid
launcher = data / "applications/org.menuwren.Editor.desktop"
marker = ".menuwren-install"
tag = "X-MenuWren-Installer=true"


def install(stock):
    if not (stock / "applet.js").is_file():
        raise SystemExit("Cinnamon Menu not found. Pass --stock with its directory.")
    if not shutil.which("patch"):
        raise SystemExit("Install GNU patch first.")
    import gi
    gi.require_version("Gtk", "3.0")
    from gi.repository import Gtk
    dest.parent.mkdir(parents=True, exist_ok=True)
    launcher.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        stage = Path(tmp) / "new"
        shutil.copytree(stock, stage)
        result = subprocess.run(["patch", "--batch", "--forward", "--fuzz=0",
                                 "applet.js", "-i", str(source / "menu.patch")], cwd=stage)
        if result.returncode:
            raise SystemExit("Incompatible Cinnamon menu. No applet was replaced.")
        (stage / "applet.js.orig").unlink(missing_ok=True)
        if json.loads((stage / "metadata.json").read_text())["uuid"] != uuid:
            raise SystemExit("Expected Cinnamon's standard Menu applet.")
        shutil.copyfile(source / "menuwren.py", stage / "menuwren.py")
        (stage / marker).touch()
        executable = str(dest / "menuwren.py").replace("%", "%%")
        for char in ('\\', '"', '$', '`'):
            executable = executable.replace(char, '\\' + char)
        executable = executable.replace('\\', '\\\\')
        entry = f"""[Desktop Entry]
Type=Application
Name=MenuWren
Comment=Arrange your Cinnamon menu
Exec=/usr/bin/python3 "{executable}"
Icon=applications-other
Categories=Settings;DesktopSettings;
Keywords=Menu;Editor;Folders;
{tag}
"""
        old = Path(tmp) / "previous"
        if dest.exists():
            dest.rename(old)
        try:
            stage.rename(dest)
            launcher.write_text(entry)
        except Exception:
            if dest.exists():
                dest.rename(stage)
            if old.exists():
                old.rename(dest)
            raise

def retire_legacy():
    """Only remove a previous MenuWren installation when the stock button exists."""
    legacy = dest.parent / "menuwren@menuwren"
    if legacy.is_symlink() or not (legacy / marker).is_file():
        return
    from gi.repository import Gio
    settings = Gio.Settings.new("org.cinnamon")
    buttons = settings.get_strv("enabled-applets")
    keep = [b for b in buttons if ":menuwren@menuwren:" not in b]
    if keep != buttons:
        if not any(":menu@cinnamon.org:" in b for b in keep):
            print("Add Cinnamon's standard Menu button first, then rerun setup to retire the old button.")
            return
        if not settings.set_strv("enabled-applets", keep):
            raise SystemExit("Could not remove the legacy panel button.")
        Gio.Settings.sync()
    shutil.rmtree(legacy)



if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stock", type=Path, default=Path("/usr/share/cinnamon/applets/menu@cinnamon.org"))
    parser.add_argument("--uninstall", action="store_true")
    args = parser.parse_args()
    if os.geteuid() == 0:
        parser.error("Run as your desktop user without sudo.")
    if dest.is_symlink() or (dest.exists() and not (dest / marker).is_file()):
        parser.error("Refusing to replace an unmanaged applet.")
    if launcher.is_symlink() or (launcher.exists() and tag not in launcher.read_text()):
        parser.error("Refusing to replace an unmanaged launcher.")
    if args.uninstall:
        if dest.exists():
            shutil.rmtree(dest)
        launcher.unlink(missing_ok=True)
        retire_legacy()
        print("Removed MenuWren. Sign out and back in to restore the stock menu. Your layout is saved.")
    else:
        install(args.stock.resolve())
        print("Installed. Sign out and back in, then right-click your usual menu and choose Edit menu.")
        retire_legacy()
