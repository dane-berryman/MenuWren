# SPDX-License-Identifier: GPL-2.0-or-later
"""Build a separate panel applet from the user's installed Cinnamon menu."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

source = Path(__file__).resolve().parent
data = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share")
uuid = "menuwren@menuwren"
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
        shutil.copytree(stock, stage, ignore=shutil.ignore_patterns("settings-override.json"))
        result = subprocess.run(["patch", "--batch", "--forward", "--fuzz=0",
                                 "applet.js", "-i", str(source / "menu.patch")], cwd=stage)
        if result.returncode:
            raise SystemExit("Incompatible Cinnamon menu. No applet was replaced.")
        (stage / "applet.js.orig").unlink(missing_ok=True)
        schema = stage / "settings-schema.json"
        settings = json.loads(schema.read_text())
        settings["overlay-key"]["default"] = ""
        schema.write_text(json.dumps(settings, indent=2))
        meta = stage / "metadata.json"
        info = json.loads(meta.read_text())
        info.update(uuid=uuid, name="MenuWren", icon="applications-other",
                    description="Customizable application menu with drag-and-drop editing")
        meta.write_text(json.dumps(info, indent=2))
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
    print("Installed. Add MenuWren through Cinnamon's Applets settings, then launch MenuWren.")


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
        print("Removed MenuWren. Your layout has been kept.")
    else:
        install(args.stock.resolve())
