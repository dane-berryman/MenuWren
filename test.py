"""Offline smoke test using the installed stock menu and isolated user data."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

with tempfile.TemporaryDirectory(prefix="menuwren test ") as tmp:
    root = Path(tmp)
    env = dict(os.environ, XDG_DATA_HOME=tmp, XDG_CONFIG_HOME=str(root / "config"))
    applet = root / "cinnamon/applets/menu@cinnamon.org"
    launcher = root / "applications/org.menuwren.Editor.desktop"

    def run(*args, success=True):
        result = subprocess.run([sys.executable, "install.py", *args], env=env)
        assert (result.returncode == 0) == success

    run()
    run()
    assert json.loads((applet / "metadata.json").read_text())["uuid"] == applet.name
    js = (applet / "applet.js").read_bytes()
    assert b"menu@cinnamon.org" in js and b"_watchLayout" in js
    stock = Path("/usr/share/cinnamon/applets/menu@cinnamon.org")
    for name in ("metadata.json", "settings-schema.json", "settings-override.json"):
        if (stock / name).exists():
            assert (applet / name).read_bytes() == (stock / name).read_bytes()
    assert b"org.menuwren.Editor.desktop" not in js
    assert b'Util.spawnCommandLine("cinnamon-menu-editor")' in js
    subprocess.run(["node", "--check", applet / "applet.js"], check=True)
    subprocess.run(["desktop-file-validate", launcher], check=True)
    subprocess.run([sys.executable, "-m", "py_compile", applet / "menuwren.py"], check=True)
    (root / "applet.js").write_text("// incompatible")
    bad = root / "bad"
    bad.mkdir()
    (root / "applet.js").rename(bad / "applet.js")
    run("--stock", bad, success=False)
    assert (applet / "applet.js").read_bytes() == js
    run("--uninstall")
    assert not launcher.exists() and not applet.exists()
    print("MenuWren smoke test passed")
