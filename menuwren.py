# SPDX-License-Identifier: GPL-2.0-or-later
import gi, json, uuid, copy, sys
gi.require_version('Gtk', '3.0')
from gi.repository import Gtk, Gdk, Gio, GLib
from pathlib import Path
base = Path(GLib.get_user_config_dir()) / 'menuwren'
path = base / 'layout.json'
HINT = 'Drag rows to reorder. Left-drag an app to move it. Right-drag to add a shortcut.'

class Editor(Gtk.ApplicationWindow):

    def __init__(self, app):
        super().__init__(application=app, title='MenuWren')
        self.set_default_size(800, 570)
        data = json.loads((base / 'catalog.json').read_text())
        self.infos = {a.get_id(): a for a in Gio.AppInfo.get_all()}
        self.descriptions = data.get('descriptions', {})
        self.names = dict(data['folders'])
        self.apps = {i: c for i, n, c in data['apps'] if i}
        self.names.update({i: n for i, n, c in data['apps'] if i})
        self.cfg = json.loads(path.read_text()) if path.exists() else {}
        for k, v in dict(opening='app', descriptions={}, originalDescription={}, names={}, members={}, order={}, extra=[], folders=[]).items():
            self.cfg.setdefault(k, v)
        self.start = copy.deepcopy(self.cfg)
        self.history = []
        self.folder = self.folders()[0]
        bar = Gtk.HeaderBar(title='MenuWren', show_close_button=True)
        self.set_titlebar(bar)

        def btn(name, fn):
            b = Gtk.Button(label=name)
            b.connect('clicked', lambda *_: fn())
            return b
        self.undo = btn('Undo', self.back)
        bar.pack_start(self.undo)
        self.save = btn('Apply', self.apply)
        self.save.get_style_context().add_class('suggested-action')
        bar.pack_end(self.save)
        box = Gtk.Box(orientation=1, spacing=12, margin=16)
        self.add(box)
        row = Gtk.Box(spacing=12)
        row.pack_start(Gtk.Label(label='Open main menu to'), False, False, 0)
        self.opening = Gtk.ComboBoxText()
        self.opening.connect('changed', self.choose)
        row.pack_start(self.opening, False, False, 0)
        box.pack_start(row, False, False, 0)
        body = Gtk.Box(spacing=16)
        box.pack_start(body, True, True, 0)
        self.views = []
        for j, title in enumerate(['Folders', 'Applications']):
            col = Gtk.Box(orientation=1, spacing=8)
            body.pack_start(col, bool(j), True, 0)
            h = Gtk.Box(spacing=6)
            col.pack_start(h, False, False, 0)
            label = Gtk.Label(xalign=0)
            label.set_markup('<b>' + title + '</b>')
            h.pack_start(label, True, True, 0)
            if not j:
                h.pack_end(btn('+ Folder', self.addfolder), False, False, 0)
            else:
                self.query = Gtk.SearchEntry(placeholder_text='Find an app')
                self.query.connect('search-changed', lambda *_: self.fill(1))
                h.pack_end(self.query, False, False, 0)
            sw = Gtk.ScrolledWindow(shadow_type=Gtk.ShadowType.IN)
            sw.set_min_content_width(272)
            col.pack_start(sw, True, True, 0)
            v = Gtk.TreeView(model=Gtk.ListStore(str, Gio.Icon, str), headers_visible=False)
            self.views.append(v)
            sw.add(v)
            p = Gtk.CellRendererPixbuf(xpad=9, ypad=7, stock_size=Gtk.IconSize.LARGE_TOOLBAR)
            v.append_column(Gtk.TreeViewColumn('', p, gicon=1))
            v.append_column(Gtk.TreeViewColumn('', Gtk.CellRendererText(ellipsize=3), text=2))
            v.set_search_column(2)
            v.add_events(Gdk.EventMask.POINTER_MOTION_MASK | Gdk.EventMask.BUTTON_MOTION_MASK | Gdk.EventMask.BUTTON_RELEASE_MASK)
            v.connect('button-press-event', self.press, j)
            v.connect('motion-notify-event', self.motion)
            v.connect('button-release-event', self.release)
            v.connect('grab-broken-event', self.cancel_drag)
            v.connect('key-press-event', self.drag_key)
            v.connect('row-activated', lambda v, p, c, j=j: self.edit(j))
            foot = Gtk.Box(spacing=5)
            col.pack_start(foot, False, False, 0)
            for t, f in [('Edit details' if j else 'Rename', lambda j=j: self.edit(j)), ('↑', lambda j=j: self.shift(j, -1)), ('↓', lambda j=j: self.shift(j, 1)), ('Remove' if j else 'Delete folder', lambda j=j: self.remove(j))]:
                foot.pack_start(btn(t, f), False, False, 0)
        self.views[0].get_selection().connect('changed', self.select)
        self.status = Gtk.Label(xalign=0, wrap=True)
        box.pack_start(self.status, False, False, 0)
        self.connect('delete-event', self.closecheck)
        self.refresh()
        self.show_all()

    def closecheck(self, *a):
        return self.cfg != self.start and (not self.confirm('Discard unapplied changes?'))

    def confirm(self, msg):
        d = Gtk.MessageDialog(transient_for=self, modal=True, text=msg, buttons=Gtk.ButtonsType.YES_NO)
        ok = d.run() == Gtk.ResponseType.YES
        d.destroy()
        return ok

    def folders(self):
        ids = [k for k in self.names if k not in self.apps] + self.cfg['extra']
        return list(dict.fromkeys([i for i in self.cfg['folders'] if i in ids] + ids))

    def items(self, j):
        if not j:
            return self.folders()
        ids = [i for i, c in self.apps.items() if self.folder == 'app' or self.folder in self.cfg['members'].get(i, c)]
        return list(dict.fromkeys([i for i in self.cfg['order'].get(self.folder, []) if i in ids] + ids))

    def name(self, i):
        return self.cfg['names'].get(i, self.names.get(i, 'Folder'))

    def selected(self, j):
        m, it = self.views[j].get_selection().get_selected()
        return m[it][0] if it else None

    def select(self, *a):
        i = self.selected(0)
        if i and i != self.folder:
            self.folder = i
            self.query.set_text('')
            self.fill(1)

    def fill(self, j, sel=None):
        v = self.views[j]
        m = v.get_model()
        m.clear()
        for i in self.items(j):
            if j and self.query.get_text().casefold() not in self.name(i).casefold():
                continue
            a = self.infos.get(i) if j else None
            icon = (a.get_icon() if a else None) or Gio.ThemedIcon.new('application-x-executable' if j else 'view-grid' if i == 'app' else 'folder')
            it = m.append([i, icon, self.name(i)])
            if i == sel:
                v.set_cursor(m.get_path(it))
                v.scroll_to_cell(m.get_path(it))

    def choose(self, combo):
        i = combo.get_active_id()
        if i and i != self.cfg['opening']:
            self.mark()
            self.cfg['opening'] = i
            self.undo.set_sensitive(True)
            self.save.set_sensitive(self.cfg != self.start)

    def update_choices(self):
        self.opening.remove_all()
        occupied = {'app'}
        for item, default in self.apps.items():
            occupied.update(self.cfg['members'].get(item, default))
        choices = [i for i in self.folders() if i in occupied]
        if self.cfg['opening'] not in choices:
            self.cfg['opening'] = 'app'
        for i in choices:
            self.opening.append(i, self.name(i))
        self.opening.set_active_id(self.cfg['opening'])

    def refresh(self, sel=None):
        self.update_choices()
        self.fill(0, self.folder)
        self.fill(1, sel)
        self.undo.set_sensitive(bool(self.history))
        self.save.set_sensitive(self.cfg != self.start)
        self.status.set_text(HINT)

    def mark(self):
        self.history.append((copy.deepcopy(self.cfg), self.folder))

    def back(self):
        self.cfg, self.folder = self.history.pop()
        self.refresh()

    def ask(self, title, value=''):
        d = Gtk.Dialog(title=title, transient_for=self, modal=True)
        d.add_buttons('Cancel', -6, 'OK', -5)
        d.set_default_response(-5)
        e = Gtk.Entry(text=value, margin=16, width_chars=32, activates_default=True, max_length=70)
        d.get_content_area().add(e)
        d.show_all()
        e.select_region(0, -1)
        s = e.get_text().strip() if d.run() == -5 else ''
        d.destroy()
        return s

    def addfolder(self):
        n = self.ask('New folder')
        if n:
            self.mark()
            i = 'custom-' + uuid.uuid4().hex
            self.cfg['extra'].append(i)
            self.cfg['names'][i] = n
            self.folder = i
            self.query.set_text('')
            self.refresh()

    def details(self, i):
        d = Gtk.Dialog(title='Edit application', transient_for=self, modal=True)
        d.add_buttons('Cancel', -6, 'Done', -5)
        d.set_default_response(-5)
        b = Gtk.Box(orientation=1, spacing=9, margin=18)
        d.get_content_area().add(b)
        original = self.names[i]
        desc = self.descriptions.get(i, '').split('\n')[0]
        name = Gtk.Entry(text=self.name(i), width_chars=46, activates_default=True)
        text = Gtk.Entry(text=self.cfg['descriptions'].get(i, desc), activates_default=True)
        auto = Gtk.CheckButton(label='Use original app name as description when renamed')
        auto.set_active(self.cfg['originalDescription'].get(i, i not in self.cfg['names'] and i not in self.cfg['descriptions']))
        reset = Gtk.Button(label='Restore original name and description')
        for widget in (Gtk.Label(label='Display name', xalign=0), name, Gtk.Label(label='Description', xalign=0), text, auto, reset):
            b.pack_start(widget, False, False, 0)
        manual = [text.get_text()]

        def sync(*args):
            use = auto.get_active() and name.get_text().strip() != original
            if text.get_sensitive():
                manual[0] = text.get_text()
            text.set_sensitive(not use)
            text.set_text(original if use else manual[0])
            d.set_response_sensitive(-5, bool(name.get_text().strip()))

        def restore(*args):
            name.set_text(original)
            auto.set_active(True)
            text.set_text(desc)
        reset.connect('clicked', restore)
        auto.connect('toggled', sync)
        name.connect('changed', sync)
        sync()
        d.show_all()
        if d.run() == -5:
            self.mark()
            for key, val, default in [('names', name.get_text().strip(), original), ('descriptions', text.get_text() if text.get_sensitive() else manual[0], desc), ('originalDescription', auto.get_active(), True if name.get_text().strip() == original and text.get_text() == desc else None)]:
                if val == default:
                    self.cfg[key].pop(i, None)
                else:
                    self.cfg[key][i] = val
            self.query.set_text('')
            self.refresh(i)
        d.destroy()

    def edit(self, j):
        i = self.selected(j)
        if not i:
            return
        if j:
            return self.details(i)
        n = self.ask('Rename', self.name(i))
        if n and n != self.name(i):
            self.mark()
            self.cfg['names'][i] = n
            self.query.set_text('')
            self.refresh(i if j else None)

    def move(self, i, dest, shortcut=False):
        if dest == 'app':
            return self.status.set_text('All Applications already contains every app.')
        if dest == self.folder:
            return
        c = self.cfg['members'].get(i, self.apps[i])
        keep = shortcut or self.folder == 'app'
        if keep and dest in c:
            self.status.set_text('That folder already contains this app.')
            return
        self.mark()
        remaining = [x for x in c if keep or x != self.folder]
        self.cfg['members'][i] = list(dict.fromkeys(remaining + ([dest] if dest else [])))
        self.refresh(i if keep else None)
        if dest:
            self.status.set_text(('Shortcut added to ' if keep else 'Moved to ') + self.name(dest))

    def remove(self, j):
        i = self.selected(j)
        if not i:
            return
        if j:
            if self.folder == 'app':
                return self.status.set_text('Select a folder to remove a shortcut. All Applications is always complete.')
            return self.move(i, None)
        if i not in self.cfg['extra']:
            return self.status.set_text('Only folders created here can be deleted.')
        if self.confirm('Delete this folder? Apps stay in All Applications.'):
            self.mark()
            self.cfg['extra'].remove(i)
            self.cfg['names'].pop(i, None)
            self.cfg['order'].pop(i, None)
            for c in [self.cfg['folders'], *self.cfg['members'].values()]:
                if i in c:
                    c.remove(i)
            self.folder = 'app'
            self.refresh()

    def reorder(self, j, i, pos):
        ids = self.items(j)
        ids.remove(i)
        ids.insert(max(0, pos), i)
        if ids == self.items(j):
            return
        self.mark()
        if j:
            self.cfg['order'][self.folder] = ids
        else:
            self.cfg['folders'] = ids
            self.folder = i
            self.update_choices()
        v = self.views[j]
        m = v.get_model()
        old = {row[0]: n for n, row in enumerate(m)}
        m.reorder([old[k] for k in ids if k in old])
        if i in old:
            p = Gtk.TreePath.new_from_indices([[k for k in ids if k in old].index(i)])
            v.set_cursor(p)
            v.scroll_to_cell(p)
        self.undo.set_sensitive(True)
        self.save.set_sensitive(self.cfg != self.start)

    def shift(self, j, d):
        i = self.selected(j)
        if i:
            self.reorder(j, i, self.items(j).index(i) + d)

    drag = None

    def press(self, view, event, column):
        self.cancel_drag()
        if event.type == Gdk.EventType.DOUBLE_BUTTON_PRESS and event.button == 1:
            self.edit(column)
            return True
        if event.type != Gdk.EventType.BUTTON_PRESS or event.button not in (1, 3):
            return False
        if event.button == 3 and not column:
            return False
        if event.window != view.get_bin_window():
            return False
        hit = view.get_path_at_pos(int(event.x), int(event.y))
        if not hit:
            return False
        item = view.get_model()[hit[0]][0]
        view.grab_focus()
        view.set_cursor(hit[0])
        self.drag = (column, item, self.folder)
        self.button = event.button
        self.start_xy = (int(event.x_root), int(event.y_root))
        self.dragging = False
        return True

    def drag_key(self, view, event):
        if self.drag and event.keyval == Gdk.KEY_Escape:
            self.cancel_drag()
            return True
        return False

    def cancel_drag(self, *args):
        if self.drag:
            for view in self.views:
                view.set_drag_dest_row(None, 0)
            self.drag = None
            self.status.set_text(HINT)
        return False

    def destination(self, v, x, y, j, drag):
        src, item, folder = drag
        if not item or (src and folder != self.folder):
            return None
        m = v.get_model()
        if not len(m) or not 0 <= x < v.get_allocated_width() or (not 0 <= y < v.get_allocated_height()):
            return None
        bx, by = v.convert_widget_to_bin_window_coords(x, y)
        hit = v.get_path_at_pos(bx, by)
        if src != j:
            if not src or not hit or m[hit[0]][0] in ('app', folder):
                return None
            return (hit[0], Gtk.TreeViewDropPosition.INTO_OR_BEFORE)
        p = hit[0] if hit else Gtk.TreePath.new_from_indices([len(m) - 1])
        ids = self.items(j)
        if item not in ids:
            return None
        old = ids.index(item)
        new = ids.index(m[p][0])
        if old == new:
            return None
        return (p, Gtk.TreeViewDropPosition.BEFORE if new < old else Gtk.TreeViewDropPosition.AFTER)

    def locate(self, event):
        # Both lists share a toplevel. Use the bin windows so scrolling and
        # pointer grabs do not change the row or list under the pointer.
        for j, view in enumerate(self.views):
            if self.button == 3 and j:
                continue
            _, left, top = view.get_bin_window().get_origin()
            x, y = view.convert_bin_window_to_widget_coords(
                int(event.x_root - left), int(event.y_root - top))
            dest = self.destination(view, x, y, j, self.drag)
            if dest:
                return j, dest
        return None

    def motion(self, view, event):
        if not self.drag:
            return False
        if not self.dragging:
            self.dragging = view.drag_check_threshold(
                *self.start_xy, int(event.x_root), int(event.y_root))
            if not self.dragging:
                return True
        hit = self.locate(event)
        for j, widget in enumerate(self.views):
            widget.set_drag_dest_row(*(hit[1] if hit and hit[0] == j else (None, 0)))
        if hit:
            j, (path, side) = hit
            label = self.views[j].get_model()[path][2]
            action = 'Move before ' if side == Gtk.TreeViewDropPosition.BEFORE else 'Move after '
            if j != self.drag[0]:
                action = 'Add shortcut to ' if self.button == 3 or self.folder == 'app' else 'Move to '
            self.status.set_text(action + label)
        else:
            self.status.set_text('Release to cancel')
        return True

    def release(self, view, event):
        if not self.drag or event.button != self.button:
            return False
        src, item, folder = self.drag
        hit = self.locate(event) if self.dragging else None
        self.cancel_drag()
        if hit:
            j, (path, _) = hit
            target_id = self.views[j].get_model()[path][0]
            if src != j:
                self.move(item, target_id, shortcut=event.button == 3)
            else:
                self.reorder(j, item, self.items(j).index(target_id))
        return True

    def apply(self):
        tmp = path.with_suffix('.tmp')
        tmp.write_text(json.dumps(self.cfg, indent=2))
        tmp.replace(path)
        self.start = copy.deepcopy(self.cfg)
        self.refresh()
        self.status.set_text('Saved. Open your main menu to see your changes.')
app = Gtk.Application(application_id='org.menuwren.Editor')

def activate(app):
    if not (base / 'catalog.json').is_file():
        d = Gtk.MessageDialog(text='Cinnamon has not loaded MenuWren yet.', secondary_text='Sign out and back in. Make sure the standard Cinnamon Menu is on your panel, then reopen this editor.', buttons=Gtk.ButtonsType.OK)
        d.run()
        d.destroy()
        return
    w = app.get_active_window() or Editor(app)
    w.present()
app.connect('activate', activate)
if __name__ == '__main__':
    app.run(sys.argv)
