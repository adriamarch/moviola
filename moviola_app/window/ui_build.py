"""Finestra principal: construcció de menús, barra d'eines, panells i barra d'estat."""
from __future__ import annotations

from PySide6.QtCore import QSize, QUrl, Qt
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QFrame, QHBoxLayout, QLabel, QLineEdit, QListWidget, QPlainTextEdit, QProgressBar,
    QPushButton, QScrollArea, QScrollBar, QSizePolicy, QSlider, QSplitter, QToolBar, QVBoxLayout, QWidget,
)

from ..core.clip_model import CHECKS, CLIP_DEF, tcode
from ..core.config import APP, DATA_DIR
from ..core.presets import (
    KEY_COLORS, LOOKS, TEXT_ALIGN, TEXT_ANIM_IN, TEXT_ANIM_OUT, TEXT_CASE, TEXT_COLORS, TEXT_FONTS, TEXT_POS,
    TEXT_STYLES,
)
from ..core.text_tools import font_available
from ..preview.widget import Preview
from ..timeline.widget import Timeline
from ..ui.inspector_spec import INSPECTOR, SEC_EXTRA, SEC_OPEN
from ..ui.media_pool import Pool
from ..ui.theme import C, logo_pixmap, make_icon
from ..ui.widgets import PropRow, Section


class UiBuildMixin:
    """Finestra principal: construcció de menús, barra d'eines, panells i barra d'estat."""

    def build_ui(self) -> None:
        """Munta tota la finestra. Cada part viu en el seu mètode, més avall."""
        self._build_icons()
        A = self._build_menus()
        self._build_toolbar(A)
        self._build_central(self._build_media_panel(), self._build_preview_panel(), self._build_inspector_panel())
        self._build_statusbar()

    def _build_icons(self) -> None:
        self.icons = {n: make_icon(n) for n in ("import", "open", "save", "split", "delete", "undo", "redo", "magnet", "fit", "export",
                                                 "play", "pause", "back", "fwd", "start", "end", "volume")}
        for n in ("play", "pause", "export"):                                 # sobre el botó taronja, la icona és fosca
            self.icons[n] = make_icon(n, C["ink"], C["ink"], hover="#000000")

    def _build_menus(self) -> dict:
        """Crea la barra de menús; retorna les accions que també van a la barra d'eines."""
        mb = self.menuBar()
        mf, me, mc, mv, mt, mx, mp, mk, mh = (mb.addMenu(n) for n in ("Fitxer", "Edita", "Clip", "Visualitza", "Text", "Efectes", "Reproducció", "Marcadors", "Ajuda"))
        A = {}
        self._menu_file(mf, A)
        self._menu_edit(me, A)
        self._menu_clip(mc, A)
        self._menu_view(mv, A)

        self.menu_sync = {id(mt): [], id(mx): []}                            # tot el que s'ha de posar al dia quan s'obre cada menú
        self.build_text_menu(mt, self.menu_sync[id(mt)])
        self.build_fx_menu(mx, self.menu_sync[id(mx)])
        for m in (mt, mx):
            m.aboutToShow.connect(lambda m=m: [f() for f in self.menu_sync[id(m)]])
        self._menu_playback(mp)
        self._menu_markers(mk)
        self._menu_help(mh)
        self.rebuild_recent()
        return A

    # ---- menú Fitxer
    def _menu_file(self, mf, A: dict) -> None:
        A["imp"] = self.act(mf, "Importa mitjans…", "Ctrl+I", self.imp, icon="import"); mf.addSeparator()
        self.act(mf, "Projecte nou", "Ctrl+N", self.new)
        A["open"] = self.act(mf, "Obre…", "Ctrl+O", self.open_project, icon="open")
        self.recent_menu = mf.addMenu("Obre recent")
        A["save"] = self.act(mf, "Desa", "Ctrl+S", self.save, icon="save")
        self.act(mf, "Desa com…", "Ctrl+Shift+S", lambda: self.save(True)); mf.addSeparator()
        self.act(mf, "Configuració del projecte…", "Ctrl+,", self.settings_dlg)
        self.act(mf, "Preferències…", "Ctrl+Shift+P", self.prefs_dlg); mf.addSeparator()
        A["exp"] = self.act(mf, "Exporta…", "Ctrl+E", self.export, icon="export"); mf.addSeparator()
        self.act(mf, "Desa el fotograma actual com a imatge…", "Ctrl+Alt+S", self.export_frame)
        mf.addSeparator()
        self.act(mf, "Surt", "Ctrl+Q", self.close)

    # ---- menú Edita
    def _menu_edit(self, me, A: dict) -> None:
        A["undo"] = self.act(me, "Desfés", "Ctrl+Z", lambda: self.history(self.undo, self.redo), icon="undo")
        A["redo"] = self.act(me, "Refés", ["Ctrl+Y", "Ctrl+Shift+Z"], lambda: self.history(self.redo, self.undo), icon="redo"); me.addSeparator()
        self.act(me, "Retalla", "Ctrl+X", self.cut); self.act(me, "Copia", "Ctrl+C", self.copy)
        self.act(me, "Enganxa", "Ctrl+V", self.paste); self.act(me, "Duplica", "Ctrl+D", self.duplicate); me.addSeparator()
        self.act(me, "Selecciona-ho tot", "Ctrl+A", self.select_all)
        A["rem"] = self.act(me, "Elimina", "Delete", self.rem, icon="delete")
        self.act(me, "Elimina i tanca el buit", "Shift+Delete", self.ripple_rem)
        self.act(me, "Tanca els buits entre clips", None, self.close_gaps); me.addSeparator()
        self.act(me, "Retalla l'inici fins al cap de lectura", "Q", lambda: self.trim_playhead("in"))
        self.act(me, "Retalla el final des del cap de lectura", "W", lambda: self.trim_playhead("out"))
        self.act(me, "Selecciona des del cap de lectura", "Ctrl+Shift+A", self.select_from_playhead)

    # ---- menú Clip
    def _menu_clip(self, mc, A: dict) -> None:
        A["split"] = self.act(mc, "Divideix", "S", self.split, icon="split")
        self.act(mc, "Separa l'àudio", "Ctrl+Shift+D", self.detach_audio)
        self.act(mc, "Restableix les propietats", None, self.reset_props); mc.addSeparator()
        self.act(mc, "Elimina els silencis…", None, self.remove_silences); mc.addSeparator()

    # ---- menú Visualitza
    def _menu_view(self, mv, A: dict) -> None:
        A["snap"] = self.act(mv, "Imant", "N", self.set_snap, True, icon="magnet")
        A["snap"].blockSignals(True); A["snap"].setChecked(True); A["snap"].blockSignals(False)      # sense disparar la UI encara inexistent
        self.act(mv, "Guies de composició i marges segurs", "G", self.set_guides, True)
        self.act(mv, "Compara amb l'original (sense efectes)", "B", self.set_bypass, True)
        mq = mv.addMenu("Qualitat de la previsualització")
        for q in Preview.QUALITY:
            mq.addAction(q).triggered.connect(lambda _=False, q=q: self.set_quality(q))
        self.act(mv, "Copia el fotograma al porta-retalls", "Ctrl+Shift+C", self.copy_frame); mv.addSeparator()
        self.act(mv, "Pantalla completa", "F11", self.fullscreen)
        A["fit"] = self.act(mv, "Ajusta la línia de temps", "Z", lambda: self.tlw.zoom_fit(), icon="fit")
        self.act(mv, "Apropa", "Ctrl+=", lambda: self.zoom(1.3)); self.act(mv, "Allunya", "Ctrl+-", lambda: self.zoom(1 / 1.3))

    # ---- menú Reproducció
    def _menu_playback(self, mp) -> None:
        self.act(mp, "Reprodueix / pausa", "Space", self.toggle)
        self.act(mp, "Fotograma enrere", "Left", lambda: self.step(-1)); self.act(mp, "Fotograma endavant", "Right", lambda: self.step(1))
        self.act(mp, "Principi", "Home", lambda: self.set_t(0, True, True)); self.act(mp, "Final", "End", lambda: self.set_t(self.total(), True, True))
        self.act(mp, "Punt d'edició anterior", "PgUp", lambda: self.edit_point(-1)); self.act(mp, "Punt d'edició següent", "PgDown", lambda: self.edit_point(1))
        self.act(mp, "Salta 1 s enrere", "Shift+Left", lambda: self.step(-self.fps)); self.act(mp, "Salta 1 s endavant", "Shift+Right", lambda: self.step(self.fps))
        mp.addSeparator(); self.act(mp, "Bucle del rang In/Out", "Ctrl+L", self.set_loop, True)

    # ---- menú Marcadors
    def _menu_markers(self, mk) -> None:
        self.act(mk, "Afegeix / treu marcador", "M", self.toggle_marker)
        self.act(mk, "Marcador anterior", "Ctrl+Left", lambda: self.marker_jump(-1)); self.act(mk, "Marcador següent", "Ctrl+Right", lambda: self.marker_jump(1))
        mk.addSeparator()
        self.act(mk, "Marca l'entrada (In)", "I", self.set_in); self.act(mk, "Marca la sortida (Out)", "O", self.set_out)
        self.act(mk, "Esborra el rang", "Alt+X", self.clear_range); mk.addSeparator()
        self.act(mk, "Esborra tots els marcadors", None, self.clear_markers); mk.addSeparator()
        self.act(mk, "Copia els marcadors com a capítols de YouTube", None, self.copy_chapters)

    # ---- menú Ajuda
    def _menu_help(self, mh) -> None:
        self.act(mh, "Dreceres de teclat", "F1", self.help)
        self.act(mh, "Obre la carpeta del registre", None, lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(DATA_DIR))))
        self.act(mh, f"Quant a {APP}", None, self.about)

    def _build_toolbar(self, A: dict) -> None:
        tb = QToolBar(); tb.setMovable(False); tb.setIconSize(QSize(20, 20)); tb.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonIconOnly)
        self.addToolBar(tb)
        brand = QWidget(); bl = QHBoxLayout(brand); bl.setContentsMargins(2, 0, 14, 0); bl.setSpacing(9)
        lg = QLabel(); lg.setPixmap(logo_pixmap(24)); lg.setFixedSize(24, 24)
        nm = QLabel("Moviola"); nm.setObjectName("brand"); bd = QLabel("PRO"); bd.setObjectName("badge"); bd.setFixedHeight(17); bd.setAlignment(Qt.AlignmentFlag.AlignCenter)
        bl.addWidget(lg); bl.addWidget(nm); bl.addWidget(bd, 0, Qt.AlignmentFlag.AlignVCenter)
        tb.addWidget(brand); tb.addSeparator()
        for k in ("imp", "open", "save", None, "split", "rem", None, "undo", "redo", None, "snap", "fit"):
            tb.addSeparator() if k is None else tb.addAction(A[k])
        spacer = QWidget(); spacer.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred); tb.addWidget(spacer)
        self.btn_export = QPushButton("Exporta"); self.btn_export.setObjectName("primary"); self.btn_export.setIcon(self.icons["export"])
        self.btn_export.setToolTip("Exporta el projecte (Ctrl+E)"); self.btn_export.clicked.connect(self.export); tb.addWidget(self.btn_export)

    def _build_media_panel(self) -> QWidget:
        pool_w = QFrame(); pool_w.setObjectName("panel"); v = QVBoxLayout(pool_w); v.setContentsMargins(12, 12, 12, 12); v.setSpacing(8)
        v.addWidget(self.header("Mitjans"))
        self.filter = QLineEdit(); self.filter.setPlaceholderText("Filtra mitjans…"); self.filter.setClearButtonEnabled(True)
        self.filter.textChanged.connect(self.apply_filter); v.addWidget(self.filter)
        self.pool = Pool(); self.pool.setViewMode(QListWidget.ViewMode.IconMode); self.pool.setIconSize(QSize(130, 74))
        self.pool.setResizeMode(QListWidget.ResizeMode.Adjust); self.pool.setMovement(QListWidget.Movement.Static); self.pool.setDragEnabled(True)
        self.pool.setDragDropMode(QListWidget.DragDropMode.DragOnly); self.pool.setWordWrap(True); self.pool.setGridSize(QSize(150, 128))
        self.pool.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.pool.itemDoubleClicked.connect(lambda it: self.add_clip(it.data(Qt.ItemDataRole.UserRole)))
        self.pool.customContextMenuRequested.connect(self.pool_menu)
        self.pool_hint = QLabel("Arrossega vídeos, àudios o un projecte a la finestra,\no fes servir Fitxer › Importa mitjans.")
        self.pool_hint.setObjectName("empty"); self.pool_hint.setAlignment(Qt.AlignmentFlag.AlignCenter); self.pool_hint.setWordWrap(True)
        v.addWidget(self.pool, 1); v.addWidget(self.pool_hint)
        return pool_w

    def _build_preview_panel(self) -> QWidget:
        prev_w = QFrame(); prev_w.setObjectName("panel"); v = QVBoxLayout(prev_w); v.setContentsMargins(12, 12, 12, 12); v.setSpacing(10)
        v.addWidget(self.vw, 1)
        row = QHBoxLayout()
        self.tcl = QLabel(tcode(0)); self.tcl.setObjectName("tc")
        self.totl = QLabel(tcode(0)); self.totl.setObjectName("tcDim")
        row.addWidget(self.tcl); row.addStretch()
        self.pbtn = None
        for name, tip, fn in (("start", "Principi (Inici)", lambda: self.set_t(0, True, True)), ("back", "Fotograma enrere (←)", lambda: self.step(-1)),
                              ("play", "Reprodueix / pausa (Espai)", self.toggle), ("fwd", "Fotograma endavant (→)", lambda: self.step(1)),
                              ("end", "Final (Fi)", lambda: self.set_t(self.total(), True, True))):
            b = QPushButton(); b.setObjectName("play" if name == "play" else "transport"); b.setIcon(self.icons[name]); b.setIconSize(QSize(18, 18))
            b.setToolTip(tip); b.setFocusPolicy(Qt.FocusPolicy.NoFocus); b.clicked.connect(fn); row.addWidget(b)
            if name == "play": self.pbtn = b
        self.vol = QSlider(Qt.Orientation.Horizontal); self.vol.setRange(0, 100); self.vol.setValue(100); self.vol.setFixedWidth(90)
        self.vol.setToolTip("Volum general (només previsualització)"); self.vol.valueChanged.connect(self.set_master)
        vol_icon = QLabel(); vol_icon.setPixmap(self.icons["volume"].pixmap(18, 18))
        row.addSpacing(12); row.addWidget(vol_icon); row.addWidget(self.vol); row.addStretch(); row.addWidget(self.totl)
        v.addLayout(row)
        return prev_w

    def _build_inspector_panel(self) -> QWidget:
        ins = QWidget(); v = QVBoxLayout(ins); v.setContentsMargins(4, 6, 6, 6); v.setSpacing(10)
        v.addWidget(self.header("Inspector"))
        self.clipinfo = QLabel("Cap clip seleccionat"); self.clipinfo.setObjectName("muted"); self.clipinfo.setWordWrap(True); self.clipinfo.setTextFormat(Qt.TextFormat.RichText); v.addWidget(self.clipinfo)
        self.F, self.CB, self.cbtn, self.cbtn_widgets = {}, {}, {}, []
        self.sections, self.sec_keys = {}, {}
        for title, fields in INSPECTOR:
            sec = Section(title, title in SEC_OPEN); self.sections[title] = sec; v.addWidget(sec)
            self.sec_keys[title] = [f[1] for f in fields] + [k for _l, k in CHECKS.get(title, ())] + list(SEC_EXTRA.get(title, ()))
            form = sec.form
            for label, key, lo, hi, st, suf, dec in fields:
                w = PropRow(label, lo, hi, st, suf, dec)
                w.valueChanged.connect(lambda val, k=key: self.prop(k, val))
                w.reset.connect(lambda k=key: (self.prop(k, CLIP_DEF[k]), self.load_insp()))
                self.F[key] = w; form.addRow("", w)
            self._build_section_extras(title, form)
        for cb_ in ins.findChildren(QComboBox):                              # que una llista amb opcions llargues no ampliï l'inspector
            cb_.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon); cb_.setMinimumContentsLength(8)
        self.btn_reset = QPushButton("Restableix les propietats"); self.btn_reset.clicked.connect(self.reset_props); v.addWidget(self.btn_reset)
        v.addStretch()
        hint = QLabel("F1 · Dreceres de teclat"); hint.setObjectName("muted"); v.addWidget(hint)
        scroll = QScrollArea(); scroll.setWidgetResizable(True); scroll.setFrameShape(QFrame.Shape.NoFrame); scroll.setMinimumWidth(350)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff); scroll.setWidget(ins)
        ins_w = QFrame(); ins_w.setObjectName("panel"); il = QVBoxLayout(ins_w); il.setContentsMargins(6, 6, 2, 6); il.addWidget(scroll)
        return ins_w

    def _build_section_extras(self, title: str, form) -> None:
        """Camps propis d'algunes seccions de l'inspector (text, croma, look…), afegits després dels camps numèrics."""
        if title == "Retall":
            self.btn_crop = QPushButton("Retalla sobre el visor…"); self.btn_crop.setToolTip("Arrossega les vores directament sobre el vídeo (C)")
            self.btn_crop.clicked.connect(lambda _=False: self.crop_toggle()); form.insertRow(0, "", self.btn_crop)
        if title == "Àudio":
            self.auchk = QCheckBox("Àudio del clip"); self.auchk.toggled.connect(lambda val: self.prop("au", bool(val))); form.addRow("", self.auchk)
        if title == "Text":
            self.tstyle = QComboBox(); self.tstyle.addItems(["Tria un estil…"] + list(TEXT_STYLES)); self.tstyle.activated.connect(self.apply_text_style)
            form.insertRow(0, "Estil", self.tstyle)
            self.tx = QPlainTextEdit(); self.tx.setPlaceholderText("Títol o text (Retorn = nova línia)"); self.tx.setFixedHeight(84)
            self.tx.textChanged.connect(self.text_edited)
            form.insertRow(1, "", self.tx)
            self.tcol, self.tpos = QComboBox(), QComboBox()
            for lab, val in TEXT_COLORS.items(): self.tcol.addItem(lab, val)
            self.tcol.addItem("Personalitzat…", "custom")
            for lab, val in TEXT_POS.items(): self.tpos.addItem(lab, val)
            self.tcol.activated.connect(self.text_color_chosen)
            self.tpos.currentIndexChanged.connect(lambda i: self.prop("tpos", self.tpos.itemData(i)))
            form.addRow("Color", self.tcol); form.addRow("Posició", self.tpos)
            self.tfont, self.tal, self.tcase = QComboBox(), QComboBox(), QComboBox()
            for lab, val in TEXT_FONTS.items():
                self.tfont.addItem(lab if val in ("sans", "serif", "mono") or font_available(val) else lab + " (no instal·lada)", val)
            for lab, val in TEXT_ALIGN.items(): self.tal.addItem(lab, val)
            for lab, val in TEXT_CASE.items(): self.tcase.addItem(lab, val)
            self.tfont.currentIndexChanged.connect(lambda i: self.prop("tfont", self.tfont.itemData(i)))
            self.tal.currentIndexChanged.connect(lambda i: self.prop("tal", self.tal.itemData(i)))
            self.tcase.activated.connect(lambda i: self.prop("tcase", self.tcase.itemData(i)))
            form.addRow("Tipografia", self.tfont); form.addRow("Alineació", self.tal); form.addRow("Majúscules", self.tcase)
            fr = QWidget(); fh = QHBoxLayout(fr); fh.setContentsMargins(0, 0, 0, 0); fh.setSpacing(4)
            self.btn_ff = QPushButton("Tria un .ttf / .otf…"); self.btn_ff.clicked.connect(self.pick_font_file)
            self.btn_ffx = QPushButton("×"); self.btn_ffx.setFixedWidth(30); self.btn_ffx.setToolTip("Torna a la tipografia de la llista")
            self.btn_ffx.clicked.connect(lambda _=False: (self.prop("tff", ""), self.load_insp()))
            fh.addWidget(self.btn_ff, 1); fh.addWidget(self.btn_ffx)
            form.addRow("Tipografia pròpia", fr)
        elif title == "Text · contorn i fons":
            form.insertRow(0, "Color del contorn", self.color_row("tocol"))
            form.insertRow(1, "Color del requadre", self.color_row("tbcol"))
        elif title == "Text · animació":
            self.tin, self.tout = QComboBox(), QComboBox()
            for lab, val in TEXT_ANIM_IN.items(): self.tin.addItem(lab, val)
            for lab, val in TEXT_ANIM_OUT.items(): self.tout.addItem(lab, val)
            self.tin.activated.connect(lambda i: self.prop("tin", self.tin.itemData(i)))
            self.tout.activated.connect(lambda i: self.prop("tout", self.tout.itemData(i)))
            form.insertRow(0, "Entrada", self.tin); form.insertRow(1, "Sortida", self.tout)
            hint = QLabel("S'aprecien en reproduir, o amb el clip sense seleccionar."); hint.setObjectName("muted"); hint.setWordWrap(True)
            form.addRow("", hint)
        for lab, key in CHECKS.get(title, ()):
            cb = QCheckBox(lab); cb.toggled.connect(lambda val, k=key: self.prop(k, bool(val))); self.CB[key] = cb; form.addRow("", cb)
        if title == "Efectes":
            self.kcol = QComboBox()
            for lab, val in KEY_COLORS.items(): self.kcol.addItem(lab, val)
            self.kcol.currentIndexChanged.connect(lambda i: self.prop("ck", self.kcol.itemData(i))); form.insertRow(0, "Croma", self.kcol)
        if title == "Color":
            self.look = QComboBox(); self.look.addItems(["Tria un look…"] + list(LOOKS)); self.look.activated.connect(self.apply_look)
            form.insertRow(0, "Look", self.look)

    def _build_central(self, pool_w: QWidget, prev_w: QWidget, ins_w: QWidget) -> None:
        """Munta els panells (mitjans · visor · inspector) i la línia de temps."""
        top = QSplitter(Qt.Orientation.Horizontal)
        for w in (pool_w, prev_w, ins_w):
            top.addWidget(w)
        top.setContentsMargins(10, 10, 10, 0); top.setHandleWidth(10)
        top.setSizes([360, 760, 360]); top.setCollapsible(1, False)
        self.hsplit = top

        self.tlw = Timeline(self)
        self.sbar = QScrollBar(Qt.Orientation.Horizontal); self.sbar.valueChanged.connect(self.scrolled); self.tlw.viewChanged.connect(self.sync_scroll)
        self.sbar.setObjectName("tlbar")
        tw = QFrame(); tw.setObjectName("panel"); tl = QVBoxLayout(tw); tl.setContentsMargins(1, 1, 1, 4); tl.setSpacing(0); tl.addWidget(self.tlw, 1); tl.addWidget(self.sbar)
        self.vsplit = QSplitter(Qt.Orientation.Vertical); self.vsplit.addWidget(top); self.vsplit.addWidget(tw); self.vsplit.setSizes([560, 360])
        self.vsplit.setHandleWidth(10); self.vsplit.setChildrenCollapsible(False)
        tw.setContentsMargins(0, 0, 0, 0); self.vsplit.setContentsMargins(0, 0, 0, 10)
        self.setCentralWidget(self.vsplit)

    def _build_statusbar(self) -> None:
        sb = self.statusBar(); sb.setSizeGripEnabled(False)
        self.sprog = QProgressBar(); self.sprog.setFixedWidth(220); self.sprog.hide()
        self.lab_proj, self.lab_snap, self.nlab = QLabel(), QLabel(), QLabel()
        self.zoom_slider = QSlider(Qt.Orientation.Horizontal); self.zoom_slider.setRange(0, 1000); self.zoom_slider.setFixedWidth(110)
        self.zoom_slider.setToolTip("Zoom de la línia de temps (Ctrl+roda)"); self.zoom_slider.valueChanged.connect(self.zoom_slider_changed)
        for w in (self.sprog, self.lab_snap, self.lab_proj, self.nlab, self.zoom_slider):
            sb.addPermanentWidget(w)
