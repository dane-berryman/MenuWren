# MenuWren

Arrange your Cinnamon application menu by dragging apps and folders. Choose which folder opens first, rename shortcuts, and show the original app name or a custom description underneath.

MenuWren includes a GTK 3 editor and a separate Cinnamon panel applet. It builds the applet from your installed Cinnamon Menu and leaves the stock menu in place. Each user starts with their own applications and categories.

## Compatibility

The installer has been tested against Cinnamon 6.8.7. Other versions may have different menu code. If the patch does not apply cleanly, installation stops. This project targets Cinnamon, not GNOME Shell, KDE Plasma or Windows.

You need Python 3.9 or newer with PyGObject, GTK 3 and GNU patch. On Linux Mint with Cinnamon, install any missing dependencies with:

```sh
sudo apt install python3 python3-gi gir1.2-gtk-3.0 patch
```

## Standalone installer

[Download MenuWren Setup](https://raw.githubusercontent.com/dane-berryman/MenuWren/main/MenuWren-Setup.sh) (right-click and save the link if your browser displays the script). Open a terminal in the download folder and run:

```sh
sh MenuWren-Setup.sh
```

Choose **Install or update**. The setup window uses Zenity when available. Otherwise the terminal asks for confirmation. The script contains the editor and patch and needs no additional downloads once the dependencies above are installed.

Right-click your panel, open **Applets**, add **MenuWren**, then launch **MenuWren** from your applications. To uninstall, first remove its panel button, then run `sh MenuWren-Setup.sh --uninstall`.

## Install from source

Download and extract the repository ZIP or clone the repository. Open a terminal in the extracted folder and run as your normal desktop user:

```sh
/usr/bin/python3 install.py
```

1. Right-click the Cinnamon panel and open **Applets**. Add **MenuWren** with the plus button. If it is missing, sign out and back in.
2. Launch **MenuWren** from your applications. The panel applet must run first to discover your apps.
3. Edit the layout, click **Apply**, then open the **MenuWren** panel button. The stock menu keeps its own layout.

The new panel button has no keyboard shortcut by default. To use the Super key, release that shortcut in the stock menu settings first, then assign it in MenuWren’s panel settings.

## Editing

- Drag an app onto a row to take that position. Use the arrows for single steps.
- Drag from **All Applications** to add a shortcut. Drag between folders to move it. Removing a shortcut does not uninstall the application.
- Use **+ Folder** to create a category. Empty folders remain in the editor and disappear from the panel menu.
- Choose a populated folder under **Open main menu to**. If it becomes empty, the menu falls back to All Applications.
- Double-click an app to edit its label and description. Uncheck the original-name option to type your own description.
- Use **Undo** to reverse edits in the current session. Click **Apply** to save.

## Updates and removal

After upgrading Cinnamon, rerun the installer against the new stock menu and sign out and back in. For a nonstandard installation, pass `--stock /path/to/menu@cinnamon.org`.

To remove MenuWren, remove its panel button in Applets, then run:

```sh
/usr/bin/python3 install.py --uninstall
```

The editor saves settings and the local application catalog in `$XDG_CONFIG_HOME/menuwren` (normally `~/.config/menuwren`). Uninstalling keeps these files. The applet and launcher live under the user's XDG data directory. No account or network connection is required to run MenuWren.

## Development

After editing the installer, editor or patch, run `python3 build-installer.py` to rebuild the standalone download.

Run `/usr/bin/python3 test.py` from the repository root with Node.js and desktop-file-utils installed. The test uses a temporary data directory and intentionally tries an incompatible applet to check rollback. It does not change your panel.

## License

GPL-2.0-or-later. The patch adapts the [Linux Mint Cinnamon Menu applet](https://github.com/linuxmint/cinnamon/tree/master/files/usr/share/cinnamon/applets/menu%40cinnamon.org). The installer uses your distribution's copy of that applet. See [LICENSE](LICENSE).
