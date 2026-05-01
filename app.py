"""Tkinter-Hauptanwendung: Stoffverwaltung + Schnittmuster-Designer."""
from __future__ import annotations

import os
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

from . import db
from .patterns import list_garments, parameter_spec, build
from .render import render_pattern


# ============================================================
#  Inventar-Tab
# ============================================================
class InventoryTab(ttk.Frame):
    COLS = ("name", "material", "color", "width_cm", "length_cm", "weight_gsm")

    def __init__(self, master):
        super().__init__(master)
        self._build()
        self.refresh()

    def _build(self):
        top = ttk.Frame(self)
        top.pack(fill="x", padx=8, pady=6)
        ttk.Button(top, text="Neuer Stoff", command=self._new).pack(side="left")
        ttk.Button(top, text="Bearbeiten", command=self._edit).pack(side="left", padx=4)
        ttk.Button(top, text="Verbrauchen", command=self._consume).pack(side="left")
        ttk.Button(top, text="Löschen", command=self._delete).pack(side="left", padx=4)
        ttk.Button(top, text="Aktualisieren", command=self.refresh).pack(side="right")

        self.tree = ttk.Treeview(self, columns=self.COLS, show="headings",
                                 height=14)
        headers = {"name": "Name", "material": "Material", "color": "Farbe",
                   "width_cm": "Breite (cm)", "length_cm": "Länge (cm)",
                   "weight_gsm": "g/m²"}
        for c in self.COLS:
            self.tree.heading(c, text=headers[c])
            self.tree.column(c, width=110, anchor="w")
        self.tree.pack(fill="both", expand=True, padx=8, pady=4)

        self.info = ttk.Label(self, text="", foreground="#444")
        self.info.pack(fill="x", padx=8, pady=4)

    def refresh(self):
        self.tree.delete(*self.tree.get_children())
        for f in db.list_fabrics():
            self.tree.insert("", "end", iid=str(f.id),
                             values=(f.name, f.material, f.color,
                                     f"{f.width_cm:.0f}", f"{f.length_cm:.0f}",
                                     f"{f.weight_gsm:.0f}"))
        total = sum(f.length_cm * f.width_cm / 10000 for f in db.list_fabrics())
        self.info.config(text=f"Gesamt-Stoffvorrat: {total:.2f} m²")

    def _selected_id(self) -> int | None:
        sel = self.tree.selection()
        return int(sel[0]) if sel else None

    def _new(self):
        FabricDialog(self, on_save=lambda _: self.refresh())

    def _edit(self):
        fid = self._selected_id()
        if not fid:
            return
        FabricDialog(self, fabric=db.get_fabric(fid),
                     on_save=lambda _: self.refresh())

    def _delete(self):
        fid = self._selected_id()
        if not fid:
            return
        if messagebox.askyesno("Löschen?", "Stoff wirklich entfernen?"):
            db.delete_fabric(fid)
            self.refresh()

    def _consume(self):
        fid = self._selected_id()
        if not fid:
            return
        f = db.get_fabric(fid)
        d = tk.Toplevel(self)
        d.title(f"Verbrauch - {f.name}")
        ttk.Label(d, text=f"Verfügbar: {f.length_cm:.0f} cm").pack(padx=8, pady=4)
        ttk.Label(d, text="Verbraucht (cm):").pack(padx=8)
        e = ttk.Entry(d)
        e.pack(padx=8, pady=2)
        e.focus_set()
        ttk.Label(d, text="Projekt:").pack(padx=8)
        proj = ttk.Entry(d)
        proj.pack(padx=8, pady=2)

        def save():
            try:
                cm = float(e.get().replace(",", "."))
                db.consume(fid, cm, proj.get())
                d.destroy()
                self.refresh()
            except ValueError:
                messagebox.showerror("Fehler", "Ungültige Zahl")

        ttk.Button(d, text="OK", command=save).pack(pady=6)


class FabricDialog(tk.Toplevel):
    FIELDS = [
        ("name", "Name", str),
        ("material", "Material", str),
        ("color", "Farbe", str),
        ("width_cm", "Stoffbreite (cm)", float),
        ("length_cm", "Länge (cm)", float),
        ("weight_gsm", "Gewicht (g/m²)", float),
        ("stretch_pct", "Dehnung (%)", float),
        ("notes", "Notizen", str),
    ]

    def __init__(self, master, fabric=None, on_save=None):
        super().__init__(master)
        self.title("Stoff" if fabric is None else f"Stoff: {fabric.name}")
        self.resizable(False, False)
        self.fabric = fabric
        self.on_save = on_save
        self.entries: dict[str, tk.Entry] = {}
        for i, (key, lbl, _t) in enumerate(self.FIELDS):
            ttk.Label(self, text=lbl).grid(row=i, column=0, sticky="e",
                                           padx=6, pady=2)
            e = ttk.Entry(self, width=30)
            e.grid(row=i, column=1, padx=6, pady=2)
            if fabric is not None:
                e.insert(0, str(getattr(fabric, key)))
            self.entries[key] = e
        ttk.Button(self, text="Speichern",
                   command=self._save).grid(row=len(self.FIELDS), column=0,
                                            columnspan=2, pady=8)
        self.entries["name"].focus_set()

    def _save(self):
        try:
            data = {}
            for key, _lbl, t in self.FIELDS:
                val = self.entries[key].get().strip()
                if t is float:
                    val = float(val.replace(",", ".") or 0)
                data[key] = val
        except ValueError:
            messagebox.showerror("Fehler", "Ungültige Zahl")
            return
        if not data["name"]:
            messagebox.showerror("Fehler", "Name darf nicht leer sein")
            return
        f = db.Fabric(id=self.fabric.id if self.fabric else None, **data)
        db.upsert_fabric(f)
        if self.on_save:
            self.on_save(f)
        self.destroy()


# ============================================================
#  Designer-Tab mit Realtime-Preview
# ============================================================
class DesignerTab(ttk.Frame):
    def __init__(self, master):
        super().__init__(master)
        self.current_pattern = None
        self.scale = 1.0          # px / mm  (1.0 = 1:1 falls DPI passt)
        self.user_zoom = 1.0       # zusätzlicher Faktor durch Zoom-Buttons
        self.auto_fit = True       # immer einpassen
        self._build()
        self._on_garment_change()

    def _build(self):
        # Linke Seitenleiste: Parameter
        side = ttk.Frame(self, width=280)
        side.pack(side="left", fill="y", padx=6, pady=6)

        ttk.Label(side, text="Kleidungsstück:",
                  font=("TkDefaultFont", 10, "bold")).pack(anchor="w")
        self.garment_var = tk.StringVar(value=list_garments()[0])
        garment_box = ttk.Combobox(side, textvariable=self.garment_var,
                                   values=list_garments(), state="readonly")
        garment_box.pack(fill="x", pady=(0, 6))
        garment_box.bind("<<ComboboxSelected>>",
                         lambda _: self._on_garment_change())

        self.param_frame = ttk.LabelFrame(side, text="Parameter")
        self.param_frame.pack(fill="x", pady=4)

        opt = ttk.LabelFrame(side, text="Anzeige")
        opt.pack(fill="x", pady=4)
        self.show_seam = tk.BooleanVar(value=True)
        ttk.Checkbutton(opt, text="Nahtzugabe anzeigen",
                        variable=self.show_seam,
                        command=self._refresh_preview).pack(anchor="w")
        self.show_dims = tk.BooleanVar(value=True)
        ttk.Checkbutton(opt, text="Bemaßung (mm + Winkel)",
                        variable=self.show_dims,
                        command=self._refresh_preview).pack(anchor="w")

        # Stoff-Empfehlung
        self.fabric_info = ttk.LabelFrame(side, text="Stoffbedarf")
        self.fabric_info.pack(fill="x", pady=4)
        self.fabric_label = ttk.Label(self.fabric_info, text="-",
                                      justify="left")
        self.fabric_label.pack(anchor="w", padx=6, pady=4)

        # Export
        exp = ttk.LabelFrame(side, text="Export PDF")
        exp.pack(fill="x", pady=4)
        self.page_var = tk.StringVar(value="A4")
        ttk.Radiobutton(exp, text="A4", variable=self.page_var,
                        value="A4").pack(side="left", padx=6)
        ttk.Radiobutton(exp, text="A3", variable=self.page_var,
                        value="A3").pack(side="left", padx=6)
        ttk.Button(exp, text="PDF speichern...",
                   command=self._export).pack(fill="x", padx=6, pady=4)

        # Community Sharing
        share = ttk.LabelFrame(side, text="Teilen")
        share.pack(fill="x", pady=4)
        ttk.Button(share, text="In Galerie speichern...",
                   command=self._save_to_gallery).pack(fill="x", padx=6, pady=2)
        ttk.Button(share, text="Als JSON exportieren...",
                   command=self._export_json).pack(fill="x", padx=6, pady=2)

        # Rechte Seite: Canvas
        right = ttk.Frame(self)
        right.pack(side="left", fill="both", expand=True, padx=6, pady=6)

        ctrl = ttk.Frame(right)
        ctrl.pack(fill="x")
        ttk.Button(ctrl, text="Zoom +", command=lambda: self._zoom(1.25)).pack(side="left")
        ttk.Button(ctrl, text="Zoom -", command=lambda: self._zoom(0.8)).pack(side="left", padx=4)
        ttk.Button(ctrl, text="Anpassen", command=self._fit).pack(side="left")
        self.fit_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(ctrl, text="Auto-Anpassen", variable=self.fit_var,
                        command=self._on_fit_toggle).pack(side="left", padx=8)
        self.status = ttk.Label(ctrl, text="")
        self.status.pack(side="right")

        self.canvas = tk.Canvas(right, bg="white", scrollregion=(0, 0, 2000, 2000))
        self.canvas.pack(fill="both", expand=True)
        sx = ttk.Scrollbar(right, orient="horizontal", command=self.canvas.xview)
        sx.pack(fill="x")
        self.canvas.configure(xscrollcommand=sx.set)
        # vertikale Scrollbar in eigenem Frame
        self.canvas.bind("<Configure>", lambda _e: self._refresh_preview())

    # ------------------ Parameter-Handling ------------------

    def _on_garment_change(self):
        for w in self.param_frame.winfo_children():
            w.destroy()
        self.param_vars: dict[str, tk.DoubleVar] = {}
        spec = parameter_spec(self.garment_var.get())
        for i, (name, (mn, mx, default, unit)) in enumerate(spec.items()):
            row = ttk.Frame(self.param_frame)
            row.pack(fill="x", pady=1)
            ttk.Label(row, text=f"{name} ({unit})", width=22,
                      anchor="w").pack(side="left")
            var = tk.DoubleVar(value=default)
            self.param_vars[name] = var
            ent = ttk.Entry(row, textvariable=var, width=6)
            ent.pack(side="right")
            scl = ttk.Scale(row, from_=mn, to=mx, variable=var,
                            orient="horizontal",
                            command=lambda _v: self._refresh_preview())
            scl.pack(side="right", fill="x", expand=True, padx=4)
            var.trace_add("write", lambda *_: self._refresh_preview())
        self._refresh_preview()

    def _current_params(self) -> dict[str, float]:
        return {k: float(v.get()) for k, v in self.param_vars.items()}

    # ------------------ Preview ------------------

    def _refresh_preview(self):
        try:
            self.current_pattern = build(self.garment_var.get(),
                                         self._current_params())
        except Exception as e:
            self.status.config(text=f"Fehler: {e}", foreground="red")
            return
        self.status.config(text="", foreground="black")
        self._draw()
        self._update_fabric_info()

    def get_pattern(self):
        return self.current_pattern

    def _on_fit_toggle(self):
        self.auto_fit = self.fit_var.get()
        if self.auto_fit:
            self.user_zoom = 1.0
        self._draw()

    def _zoom(self, factor: float):
        # Manueller Zoom deaktiviert Auto-Fit, behält aber Maßstab korrekt
        self.auto_fit = False
        self.fit_var.set(False)
        self.user_zoom *= factor
        self._draw()

    def _fit(self):
        self.auto_fit = True
        self.fit_var.set(True)
        self.user_zoom = 1.0
        self._draw()

    def _compute_fit_scale(self, w_mm: float, h_mm: float) -> float:
        cw = max(50, self.canvas.winfo_width()) - 60
        ch = max(50, self.canvas.winfo_height()) - 60
        if w_mm <= 0 or h_mm <= 0:
            return 1.0
        # max 100% der verfügbaren Fläche, Seitenverhältnis bleibt -> Maßstab korrekt
        return min(cw / w_mm, ch / h_mm)

    def _draw(self):
        self.canvas.delete("all")
        if not self.current_pattern:
            return
        cmds, (w, h) = render_pattern(
            self.current_pattern, with_seam=self.show_seam.get(),
            with_measurements=self.show_dims.get())
        # Auto-Fit-Skala bestimmen (max. 100% des Canvas, Seitenverhältnis erhalten)
        fit_s = self._compute_fit_scale(w, h)
        if self.auto_fit:
            s = fit_s
        else:
            # Manueller Zoom relativ zur Fit-Skala -> Maßstab bleibt konsistent
            s = fit_s * self.user_zoom
        if s <= 0:
            return
        self.scale = s
        pad = 30
        self.canvas.config(scrollregion=(0, 0, w * s + 2 * pad, h * s + 2 * pad))

        def to_canvas(pt):
            return pt[0] * s + pad, pt[1] * s + pad

        # cm-Raster zur Orientierung
        for x_mm in range(0, int(w) + 100, 100):
            x = x_mm * s + pad
            self.canvas.create_line(x, pad, x, h * s + pad,
                                    fill="#eee")
        for y_mm in range(0, int(h) + 100, 100):
            y = y_mm * s + pad
            self.canvas.create_line(pad, y, w * s + pad, y,
                                    fill="#eee")

        for cmd in cmds:
            color = cmd.color
            width_px = max(1, int(cmd.width * s * 1.5))
            if cmd.kind in ("poly", "line"):
                pts = [c for p in cmd.points for c in to_canvas(p)]
                self.canvas.create_line(*pts, fill=color, width=width_px,
                                        smooth=False)
            elif cmd.kind == "dashed":
                pts = [c for p in cmd.points for c in to_canvas(p)]
                self.canvas.create_line(*pts, fill=color, width=width_px,
                                        dash=(4, 3))
            elif cmd.kind == "arrow":
                p0 = to_canvas(cmd.points[0])
                p1 = to_canvas(cmd.points[-1])
                self.canvas.create_line(*p0, *p1, fill=color, width=width_px,
                                        arrow="both", arrowshape=(10, 12, 4))
            elif cmd.kind == "dot":
                x, y = to_canvas(cmd.points[0])
                r = max(2, cmd.size * s * 0.4)
                self.canvas.create_oval(x - r, y - r, x + r, y + r,
                                        fill=color, outline=color)
            elif cmd.kind == "text":
                x, y = to_canvas(cmd.points[0])
                size_pt = max(7, int(cmd.size * s * 0.85))
                self.canvas.create_text(x, y, text=cmd.text, fill=color,
                                        anchor="w",
                                        font=("TkDefaultFont", size_pt))

        # Maßstabs-Anzeige (immer korrekt: Balken in Modell-mm)
        bar_mm = 100
        bx = pad
        by = h * s + pad + 12
        self.canvas.create_line(bx, by, bx + bar_mm * s, by, width=2)
        zoom_pct = (s / max(1e-6, fit_s)) * 100 if fit_s > 0 else 100
        self.canvas.create_text(bx + bar_mm * s / 2, by + 10,
                                text=f"{bar_mm} mm  -  Anzeige {zoom_pct:.0f}%",
                                font=("TkDefaultFont", 8))

    def _update_fabric_info(self):
        if not self.current_pattern:
            return
        w_mm, h_mm = self.current_pattern.total_bbox_size()
        # Empfehlung: Stoffbreite >= max Teilbreite
        widths = [p.size_mm(True)[0] for p in self.current_pattern.pieces]
        min_w_cm = max(widths) / 10
        # Länge grob = sum der Höhen / Spalten basierend auf 140cm Stoffbreite
        suitable = db.find_suitable(min_w_cm, h_mm / 10)
        text = (f"Stoffbreite ≥ {min_w_cm:.0f} cm\n"
                f"Stofflänge ≈ {h_mm/10:.0f} cm\n"
                f"({len(suitable)} passende Stoffe im Lager)")
        self.fabric_label.config(text=text)

    # ------------------ Export ------------------

    def _export(self):
        if not self.current_pattern:
            return
        path = filedialog.asksaveasfilename(
            defaultextension=".pdf",
            filetypes=[("PDF", "*.pdf")],
            initialfile=f"{self.current_pattern.name}.pdf")
        if not path:
            return
        try:
            from .export_pdf import export_pdf
        except ImportError:
            messagebox.showerror("Fehler",
                                 "reportlab fehlt. Bitte:\n"
                                 "  pip install reportlab")
            return
        cols, rows = export_pdf(self.current_pattern, path,
                                page=self.page_var.get(),
                                with_seam=self.show_seam.get(),
                                with_measurements=self.show_dims.get())
        messagebox.showinfo("Export OK",
                            f"PDF gespeichert:\n{path}\n\n"
                            f"{cols} × {rows} Seiten ({self.page_var.get()})")

    def _save_to_gallery(self):
        if not self.current_pattern:
            return
        from . import community
        d = ShareDialog(self, self.current_pattern,
                        garment=self.garment_var.get())
        self.wait_window(d)

    def _export_json(self):
        if not self.current_pattern:
            return
        from . import serialize
        path = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("naehbud Pattern", "*.json")],
            initialfile=f"{self.current_pattern.name}.json")
        if not path:
            return
        serialize.save(self.current_pattern, path,
                       garment=self.garment_var.get())
        messagebox.showinfo("Export OK", f"JSON gespeichert:\n{path}")


class ShareDialog(tk.Toplevel):
    def __init__(self, master, pattern, garment: str):
        super().__init__(master)
        self.title("In Galerie speichern")
        self.pattern = pattern
        self.garment = garment
        ttk.Label(self, text="Autor / Pseudonym:").grid(row=0, column=0,
                                                        sticky="e", padx=6,
                                                        pady=2)
        self.author = ttk.Entry(self, width=32)
        self.author.grid(row=0, column=1, padx=6, pady=2)

        ttk.Label(self, text="Lizenz:").grid(row=1, column=0, sticky="e",
                                              padx=6, pady=2)
        self.license = ttk.Combobox(self, values=["CC-BY-4.0", "CC-BY-SA-4.0",
                                                  "CC0-1.0", "MIT"],
                                    state="readonly", width=30)
        self.license.set("CC-BY-4.0")
        self.license.grid(row=1, column=1, padx=6, pady=2)

        ttk.Label(self, text="Tags (Komma):").grid(row=2, column=0, sticky="e",
                                                    padx=6, pady=2)
        self.tags = ttk.Entry(self, width=32)
        self.tags.grid(row=2, column=1, padx=6, pady=2)

        ttk.Label(self, text="Beschreibung:").grid(row=3, column=0,
                                                    sticky="ne", padx=6, pady=2)
        self.desc = tk.Text(self, width=32, height=5)
        self.desc.grid(row=3, column=1, padx=6, pady=2)
        self.desc.insert("1.0", pattern.description)

        ttk.Button(self, text="Speichern", command=self._save).grid(
            row=4, column=0, columnspan=2, pady=8)

    def _save(self):
        from . import community
        tags = [t.strip() for t in self.tags.get().split(",") if t.strip()]
        path = community.save_pattern(
            self.pattern,
            garment=self.garment,
            author=self.author.get().strip() or "anon",
            license_=self.license.get(),
            tags=tags,
            description=self.desc.get("1.0", "end").strip(),
        )
        messagebox.showinfo("Gespeichert",
                            f"In Galerie gespeichert:\n{path}")
        self.destroy()


# ============================================================
#  Community-Tab
# ============================================================
class CommunityTab(ttk.Frame):
    GITHUB_URL = "https://github.com/naehbud/naehbud"  # Platzhalter

    def __init__(self, master, designer: "DesignerTab"):
        super().__init__(master)
        self.designer = designer
        self._build()
        self.refresh()

    def _build(self):
        from . import community
        top = ttk.Frame(self)
        top.pack(fill="x", padx=8, pady=6)
        ttk.Label(top,
                  text=f"Lokale Galerie: {community.GALLERY_DIR}",
                  foreground="#444").pack(side="left")
        ttk.Button(top, text="Aktualisieren",
                   command=self.refresh).pack(side="right")
        ttk.Button(top, text="Auf GitHub teilen ...",
                   command=self._open_github).pack(side="right", padx=4)
        ttk.Button(top, text="JSON importieren ...",
                   command=self._import).pack(side="right")

        cols = ("name", "garment", "author", "license", "tags")
        self.tree = ttk.Treeview(self, columns=cols, show="headings",
                                 height=14)
        for c, w in zip(cols, (200, 100, 130, 110, 200)):
            self.tree.heading(c, text=c.capitalize())
            self.tree.column(c, width=w, anchor="w")
        self.tree.pack(fill="both", expand=True, padx=8, pady=4)
        self.tree.bind("<Double-1>", lambda _e: self._load())

        bottom = ttk.Frame(self)
        bottom.pack(fill="x", padx=8, pady=4)
        ttk.Button(bottom, text="In Designer laden",
                   command=self._load).pack(side="left")
        ttk.Button(bottom, text="JSON exportieren ...",
                   command=self._export).pack(side="left", padx=4)
        ttk.Button(bottom, text="Löschen",
                   command=self._delete).pack(side="left")
        info = ("Teile deine Schnitte: 'JSON exportieren' und z.B. als "
                "Pull-Request auf der Community-Repo veröffentlichen.\n"
                "Lizenzhinweis: Standard ist CC-BY-4.0 - Autoren müssen "
                "genannt werden.")
        ttk.Label(self, text=info, foreground="#444",
                  justify="left").pack(anchor="w", padx=8, pady=4)

    def refresh(self):
        from . import community
        self.tree.delete(*self.tree.get_children())
        self._items = community.list_items()
        for i, it in enumerate(self._items):
            self.tree.insert("", "end", iid=str(i),
                             values=(it.name, it.garment, it.author,
                                     it.license, ", ".join(it.tags)))

    def _selected(self):
        sel = self.tree.selection()
        if not sel:
            return None
        return self._items[int(sel[0])]

    def _load(self):
        from . import community
        it = self._selected()
        if not it:
            return
        pattern, _meta = community.load_pattern(it.file)
        # In Designer übernehmen: zeige Pattern direkt
        self.designer.current_pattern = pattern
        self.designer._draw()
        self.designer._update_fabric_info()
        messagebox.showinfo("Geladen",
                            f"'{pattern.name}' im Designer-Tab angezeigt.\n"
                            f"(Parameter-Slider werden nicht überschrieben.)")

    def _import(self):
        from . import community, serialize
        path = filedialog.askopenfilename(
            filetypes=[("naehbud Pattern", "*.json")])
        if not path:
            return
        try:
            pattern, meta = serialize.load(path)
        except Exception as e:
            messagebox.showerror("Fehler", f"Konnte JSON nicht laden:\n{e}")
            return
        community.save_pattern(
            pattern,
            garment=meta.get("garment", ""),
            author=meta.get("author", "anon"),
            license_=meta.get("license", "CC-BY-4.0"),
            tags=meta.get("tags", []) if isinstance(meta.get("tags"), list)
            else [],
            description=meta.get("description", ""),
        )
        self.refresh()

    def _export(self):
        from . import community, serialize
        it = self._selected()
        if not it:
            return
        path = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("naehbud Pattern", "*.json")],
            initialfile=os.path.basename(it.file))
        if not path:
            return
        import shutil as _sh
        _sh.copy2(it.file, path)
        messagebox.showinfo("Exportiert", f"Datei kopiert:\n{path}")

    def _delete(self):
        from . import community
        it = self._selected()
        if not it:
            return
        if messagebox.askyesno("Löschen?", f"'{it.name}' entfernen?"):
            community.delete_item(it.file)
            self.refresh()

    def _open_github(self):
        import webbrowser
        webbrowser.open(self.GITHUB_URL)


# ============================================================
#  Backup-Tab
# ============================================================
class BackupTab(ttk.Frame):
    def __init__(self, master):
        super().__init__(master)
        self._build()
        self.refresh()

    def _build(self):
        from . import backup
        info = (f"DB-Snapshots: {backup.DB_BACKUP_DIR}\n"
                "Beim Start wird automatisch eine tägliche Sicherung "
                "angelegt (Rotation: 14). Vollsicherungen (ZIP) enthalten "
                "DB + Community-Galerie.")
        ttk.Label(self, text=info, foreground="#444",
                  justify="left").pack(anchor="w", padx=8, pady=6)

        bar = ttk.Frame(self)
        bar.pack(fill="x", padx=8, pady=4)
        ttk.Button(bar, text="Snapshot jetzt",
                   command=self._snapshot).pack(side="left")
        ttk.Button(bar, text="Wiederherstellen ...",
                   command=self._restore).pack(side="left", padx=4)
        ttk.Button(bar, text="Vollsicherung (ZIP) ...",
                   command=self._export_zip).pack(side="left")
        ttk.Button(bar, text="Vollsicherung importieren ...",
                   command=self._import_zip).pack(side="left", padx=4)
        ttk.Button(bar, text="Aktualisieren",
                   command=self.refresh).pack(side="right")

        self.tree = ttk.Treeview(self,
                                 columns=("file", "created", "size"),
                                 show="headings", height=14)
        self.tree.heading("file", text="Datei")
        self.tree.heading("created", text="Erstellt")
        self.tree.heading("size", text="Größe (KB)")
        self.tree.column("file", width=380)
        self.tree.column("created", width=160)
        self.tree.column("size", width=100, anchor="e")
        self.tree.pack(fill="both", expand=True, padx=8, pady=4)

    def refresh(self):
        from . import backup
        self.tree.delete(*self.tree.get_children())
        self._items = backup.list_db_backups()
        for i, b in enumerate(self._items):
            self.tree.insert("", "end", iid=str(i),
                             values=(os.path.basename(b.path), b.created,
                                     f"{b.size/1024:.1f}"))

    def _snapshot(self):
        from . import backup
        path = backup.snapshot_db()
        self.refresh()
        messagebox.showinfo("Snapshot", f"Erstellt:\n{path}")

    def _restore(self):
        from . import backup
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo("Auswahl",
                                "Bitte erst einen Snapshot auswählen.")
            return
        item = self._items[int(sel[0])]
        if not messagebox.askyesno(
                "Wiederherstellen?",
                f"Aktuelle DB wird durch '{os.path.basename(item.path)}' "
                "ersetzt.\n(Vorher wird automatisch ein Pre-Restore-Snapshot "
                "erstellt.)\nFortfahren?"):
            return
        try:
            pre = backup.restore_db(item.path)
        except Exception as e:
            messagebox.showerror("Fehler", str(e))
            return
        self.refresh()
        messagebox.showinfo("Wiederhergestellt",
                            f"DB ersetzt.\nPre-Restore: {pre}\n"
                            "Bitte App neu starten, um Änderungen zu sehen.")

    def _export_zip(self):
        from . import backup
        path = filedialog.asksaveasfilename(
            defaultextension=".zip",
            filetypes=[("ZIP", "*.zip")],
            initialfile=f"naehbud_backup_{__import__('datetime').datetime.now():%Y%m%d}.zip")
        if not path:
            return
        backup.export_full_backup(path)
        messagebox.showinfo("Vollsicherung", f"Gespeichert:\n{path}")

    def _import_zip(self):
        from . import backup
        path = filedialog.askopenfilename(filetypes=[("ZIP", "*.zip")])
        if not path:
            return
        if not messagebox.askyesno(
                "Importieren?",
                "Aktuelle Daten werden überschrieben. "
                "(Pre-Restore-Snapshot wird erstellt.) Fortfahren?"):
            return
        try:
            pre = backup.import_full_backup(path)
        except Exception as e:
            messagebox.showerror("Fehler", str(e))
            return
        self.refresh()
        messagebox.showinfo("Importiert",
                            f"Pre-Restore: {pre}\nBitte App neu starten.")


# ============================================================
#  Main App
# ============================================================
class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("naehbud - Schnittmuster & Stoffverwaltung")
        self.geometry("1200x800")
        db.init_db()
        # Tägliches Auto-Backup beim Start
        try:
            from . import backup
            backup.auto_startup_backup()
        except Exception:
            pass
        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True)
        designer = DesignerTab(nb)
        nb.add(designer, text="Schnittmuster")
        nb.add(InventoryTab(nb), text="Stoffvorrat")
        nb.add(CommunityTab(nb, designer), text="Community")
        nb.add(BackupTab(nb), text="Backup")


def main():
    App().mainloop()


if __name__ == "__main__":
    main()
