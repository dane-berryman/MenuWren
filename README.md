# MenuWren

MenuWren is part of [BlueWren OS](https://github.com/dane-berryman/BlueWren-OS), a Cinnamon desktop project for Fedora.

Arrange your Cinnamon application menu by dragging apps and folders. Choose which folder opens first, rename shortcuts, and show the original app name or a custom description underneath.

MenuWren edits your existing Cinnamon Menu. It keeps the same panel button, shortcut and appearance. The installer patches a per-user copy of the distribution's Menu applet. System files stay untouched. Each user starts with their own applications and categories.

The “Wren” in MenuWren refers to the Australian Superb Fairywren (*Malurus cyaneus*).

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

Sign out and back in. Launch **MenuWren** from your applications. The **Edit menu** action still opens Cinnamon’s built-in editor. No extra button is needed. To uninstall, run `sh MenuWren-Setup.sh --uninstall` and sign out and back in.

If upgrading from the separate MenuWren applet, setup removes its button when the standard Cinnamon Menu is present. If you previously removed Cinnamon's standard Menu, add it through Applets before upgrading. Existing MenuWren layouts are retained. Setup will not overwrite an unrelated user-installed Menu override.

## Install from source

Download and extract the repository ZIP or clone the repository. Open a terminal in the extracted folder and run as your normal desktop user:

```sh
/usr/bin/python3 install.py
```

Sign out and back in to load the integration, then search for **MenuWren** in your applications.

## Editing

- Left-drag a folder or app onto another row in its list to take that position. Use the arrows for single steps.
- Drag from **All Applications** to add a shortcut. Left-drag an app to another folder to move it. Right-drag to add a shortcut and keep the original. Repeating a drop will not duplicate a shortcut. Removing a shortcut does not uninstall the application.
- Use **+ Folder** to create a category. Empty folders remain in the editor and disappear from the panel menu.
- Choose a populated folder under **Open main menu to**. If it becomes empty, the menu falls back to All Applications.
- Double-click an app to edit its label and description. Uncheck the original-name option to type your own description.
- Use **Undo** to reverse edits in the current session. Click **Apply** to save.

## Updates and removal

After upgrading Cinnamon, rerun the installer against the new stock menu and sign out and back in. For a nonstandard installation, pass `--stock /path/to/menu@cinnamon.org`.

To restore the stock menu, run the following command and then sign out and back in. Leave your Menu button on the panel.

```sh
/usr/bin/python3 install.py --uninstall
```

The editor saves settings and the local application catalog in `$XDG_CONFIG_HOME/menuwren` (normally `~/.config/menuwren`). Uninstalling keeps these files. The applet and launcher live under the user's XDG data directory. No account or network connection is required to run MenuWren.

## Development

After editing the installer, editor or patch, run `python3 build-installer.py` to rebuild the standalone download.

Run `/usr/bin/python3 test.py` from the repository root with Node.js and desktop-file-utils installed. The test uses a temporary data directory and intentionally tries an incompatible applet to check rollback. It does not change your panel.

## License

GPL-2.0-or-later. The patch adapts the [Linux Mint Cinnamon Menu applet](https://github.com/linuxmint/cinnamon/tree/master/files/usr/share/cinnamon/applets/menu%40cinnamon.org). The installer uses your distribution's copy of that applet. See [LICENSE](LICENSE).
