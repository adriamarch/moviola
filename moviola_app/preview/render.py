"""Visor: composició de capes, correcció de color, text i dibuix del llenç."""
from __future__ import annotations

import logging
import math
import os

from PIL import Image, ImageChops, ImageEnhance, ImageFilter, ImageOps
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QImage, QPainter, QPainterPath, QPen, QPolygonF

from ..core.clip_model import CLIP_DEF, crop_box, dur
from ..core.presets import TEXT_FAMILIES
from ..core.text_tools import qcolor, text_anim, text_transform
from .imaging import GRADE_KEYS, custom_family, pil_to_qimg, qimg_to_pil
from ..ui.theme import C, ui_family


class PreviewRenderMixin:
    """Visor: composició de capes, correcció de color, text i dibuix del llenç."""

    # ---- entrades ----
    def feed(self, track: int, frame) -> None:
        cur = self.vids.get(track)
        if not frame.isValid() or (cur is not None and cur.get("img")):    # un fotograma endarrerit no ha de tapar una foto
            return
        img = frame.toImage()
        if not img.isNull():
            self.frames[track] = img
            self.update()

    def drop(self, track: int) -> None:
        self.frames.pop(track, None); self.update()

    def clear(self) -> None:
        self.frames.clear(); self.vids = {}; self.update()

    def set_state(self, t: float, vids: dict, size: tuple, wm: dict) -> None:
        self.t, self.vids, self.size_px, self.wm = t, vids, size, wm
        self.update()

    # ---- composició ----
    def canvas_rect(self) -> QRectF:
        W, H = self.size_px
        r = QRectF(self.rect()).adjusted(6, 6, -6, -6)
        s = max(0.01, min(r.width() / W, r.height() / H))
        return QRectF(r.center().x() - W * s / 2, r.center().y() - H * s / 2, W * s, H * s)

    def compose(self, cw: int, ch: int) -> QImage:
        out = QImage(cw, ch, QImage.Format.Format_ARGB32_Premultiplied)
        out.fill(QColor("black"))
        p = QPainter(out)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        for tr in sorted(self.vids, reverse=True):                        # pista 2 (V1) primer, pista 0 (V3) al capdamunt
            img = self.frames.get(tr)
            if img is None or img.isNull():
                continue
            try:
                layer, k = self.layer(self.vids[tr], img, cw, ch)
            except Exception:                                             # un efecte que falli no ha de deixar el visor en blanc
                logging.exception("Previsualització: capa fallida")
                continue
            p.setOpacity(k)
            p.drawImage(0, 0, layer)
        p.setOpacity(1.0)
        if not self.bypass:
            self.draw_wm(p, cw, ch)
        p.end()
        return out

    def layer(self, c: dict, img: QImage, cw: int, ch: int):
        t_loc, d = self.t - c["s"], dur(c)
        fx = not self.bypass
        k = 1.0
        if fx:
            if c["fi"] > 0 and t_loc < c["fi"]:
                k = max(0.0, t_loc / c["fi"])
            if c["fo"] > 0 and t_loc > d - c["fo"]:
                k = min(k, max(0.0, (d - t_loc) / c["fo"]))
            k *= c["op"]
        src = img
        if fx and (c["cl"] or c["cr"] or c["ctp"] or c["cbt"]):           # retall de la font abans d'ajustar-la
            w, h = img.width(), img.height()
            x, y, fw, fh = crop_box(c)
            src = img.copy(int(w * x), int(h * y), max(2, int(w * fw)), max(2, int(h * fh)))
        if c.get("ttl"):                                                  # clip de text: només el text, sobre transparent
            base = QImage(cw, ch, QImage.Format.Format_ARGB32_Premultiplied)
            base.fill(Qt.GlobalColor.transparent)
            if fx and c["text"].strip():
                self.draw_text(base, c, cw, ch, t_loc, d)
            return base, (k if fx else 1.0)
        base = QImage(cw, ch, QImage.Format.Format_ARGB32_Premultiplied)
        base.fill(QColor("black"))                                        # com a l'exportació, les barres són negres i opaques
        s = min(cw / src.width(), ch / src.height())
        tw, th = src.width() * s, src.height() * s
        q = QPainter(base); q.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        q.drawImage(QRectF((cw - tw) / 2, (ch - th) / 2, tw, th), src); q.end()
        if not fx:
            return base, 1.0
        base = self.grade(base, c, cw, ch)
        base = self.transform(base, c, cw, ch, t_loc, d)
        if c["ck"]:
            base = self.key(base, c)
        if c["text"].strip():
            self.draw_text(base, c, cw, ch, t_loc, d)
        return base, k

    def grade(self, im: QImage, c: dict, cw: int, ch: int) -> QImage:
        if all(c[k] == CLIP_DEF[k] for k in GRADE_KEYS):
            return im
        pil = qimg_to_pil(im).convert("RGB")
        scale = cw / self.size_px[0]
        br, ct, gam = c["br"], c["ct"], c["gam"]
        if (br, ct, gam) != (0, 1, 1):
            lut = [int(255 * min(1.0, max(0.0, (v / 255 - .5) * ct + .5 + br)) ** (1 / gam) + .5) for v in range(256)]
            pil = pil.point(lut * 3)
        if c["sat"] != 1:
            pil = ImageEnhance.Color(pil).enhance(c["sat"])
        if c["hue"]:
            h, s_, v_ = pil.convert("HSV").split()
            sh = int(round(c["hue"] * 256 / 360))
            pil = Image.merge("HSV", (h.point([(i + sh) % 256 for i in range(256)]), s_, v_)).convert("RGB")
        if c["temp"]:
            k2 = c["temp"] * .4
            w = [1 - abs(2 * v / 255 - 1) * .5 for v in range(256)]
            red = [min(255, max(0, int(v + 255 * k2 * .5 * w[v] + .5))) for v in range(256)]
            blue = [min(255, max(0, int(v - 255 * k2 * .5 * w[v] + .5))) for v in range(256)]
            pil = pil.point(red + list(range(256)) + blue)
        if c["blur"] > 0:
            pil = pil.filter(ImageFilter.GaussianBlur(max(.3, c["blur"] * scale)))
        if c["sharp"] > 0:
            pil = pil.filter(ImageFilter.UnsharpMask(radius=max(1.0, 2 * scale * 2), percent=int(c["sharp"] * 120), threshold=0))
        if c["pix"] > 0:
            b = max(2.0, c["pix"] * cw / 1920)
            pil = pil.resize((max(2, int(cw / b)), max(2, int(ch / b))), Image.Resampling.NEAREST).resize((cw, ch), Image.Resampling.NEAREST)
        if c["grain"] > 0:
            noise = Image.effect_noise((cw, ch), 2 + c["grain"] * 22).convert("RGB")
            pil = ImageChops.add(pil, noise, 1.0, -128)
        if c["neg"]:
            pil = ImageOps.invert(pil)
        if c["vig"] > 0:
            pil = Image.composite(Image.new("RGB", pil.size), pil, self.vig_mask(cw, ch, c["vig"]))
        return pil_to_qimg(pil)

    def vig_mask(self, cw: int, ch: int, v: float) -> Image.Image:
        key = (cw, ch, round(v, 2))
        if key not in self._vig:
            if len(self._vig) > 6:
                self._vig.clear()
            g = Image.radial_gradient("L").resize((cw, ch), Image.Resampling.BILINEAR)         # 0 al centre → 255 a les vores
            self._vig[key] = g.point([int(255 * min(1.0, .9 * v * (x / 255) ** 2.5)) for x in range(256)])
        return self._vig[key]

    def transform(self, im: QImage, c: dict, cw: int, ch: int, t_loc: float, d: float) -> QImage:
        z, px, py, rot = c["zoom"], c["px"], c["py"], c["rot"]
        sx, sy = c["sx"], c["sy"]
        if c["kb"]:                                                       # zoom animat: + acosta, - allunya
            k3, prog = abs(c["kb"]) / 100, min(1.0, max(0.0, t_loc / max(d, .1)))
            z *= (1 + k3 * prog) if c["kb"] > 0 else (1 + k3 * (1 - prog))
        if z == 1 and sx == 1 and sy == 1 and not (px or py or rot or c["fh"] or c["fv"]):
            return im
        out = QImage(cw, ch, QImage.Format.Format_ARGB32_Premultiplied)
        out.fill(Qt.GlobalColor.transparent)
        p = QPainter(out)
        p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
        p.translate(cw / 2 + px * cw / 100, ch / 2 + py * ch / 100)
        p.rotate(rot)
        p.scale(z * sx * (-1 if c["fh"] else 1), z * sy * (-1 if c["fv"] else 1))
        p.drawImage(QPointF(-cw / 2, -ch / 2), im); p.end()
        return out

    def key(self, im: QImage, c: dict) -> QImage:
        """Croma: el color triat (i els semblants, segons la tolerància) passa a ser transparent."""
        kr, kg, kb = (0, 255, 0) if c["ck"] == "0x00ff00" else (0, 0, 255)
        pil = qimg_to_pil(im)
        r, g, b, a = pil.split()
        thr = c["cks"] * 255 * 1.4
        dist = ImageChops.lighter(ImageChops.lighter(r.point([abs(v - kr) for v in range(256)]), g.point([abs(v - kg) for v in range(256)])),
                                  b.point([abs(v - kb) for v in range(256)]))
        pil.putalpha(ImageChops.multiply(a, dist.point([0 if v <= thr else 255 for v in range(256)])))
        return pil_to_qimg(pil)

    def text_font(self, c: dict, fs: float) -> QFont:
        f = QFont()
        own = custom_family(c["tff"]) if c.get("tff") else None
        if own:
            f.setFamily(own)
        else:
            f.setFamilies(TEXT_FAMILIES.get(c["tfont"], TEXT_FAMILIES["sans"])); f.setBold(bool(c["tbold"]))
        f.setPixelSize(int(fs))
        return f

    def text_layout(self, c: dict, cw: float, ch: float):
        """Disposició del text sobre un llenç de cw × ch: (tipografia, mètriques, línies, interlineat, mida, rectangle)."""
        fs = max(8.0, ch * c["tsize"] / 1080)
        f = self.text_font(c, fs)
        fm = QFontMetricsF(f)
        lines = text_transform(c["text"], c.get("tcase", "")).split("\n")
        lh = fm.lineSpacing() + fs * c.get("tlh", 0.0) / 100
        tw, th = max(fm.horizontalAdvance(s) for s in lines), lh * len(lines)
        x0 = {"left": cw * .05, "right": cw - tw - cw * .05}.get(c["tal"], (cw - tw) / 2) + c["tx"] * cw / 100
        y0 = {"top": ch * .08, "center": (ch - th) / 2}.get(c["tpos"], ch - th - ch * .08) + c["ty"] * ch / 100
        return f, fm, lines, lh, fs, QRectF(x0, y0, tw, th)

    def text_rect(self, c: dict) -> QRectF:
        """Rectangle del text en coordenades del giny (per marcar-lo i arrossegar-lo)."""
        r = self.canvas_rect()
        return self.text_layout(c, r.width(), r.height())[5].translated(r.topLeft())

    def draw_text(self, im: QImage, c: dict, cw: int, ch: int, t_loc: float = 0.0, d: float = 0.0) -> None:
        f, fm, lines, lh, fs, rc = self.text_layout(c, cw, ch)
        x0, y0, tw, th = rc.x(), rc.y(), rc.width(), rc.height()
        # Amb el clip seleccionat i en pausa el text es veu sencer (si no, un «fosa» deixaria el text invisible al primer fotograma mentre l'edites).
        exact = self.live or c["id"] not in self.sel_ids
        alpha, dx, dy = text_anim(c, t_loc, d, cw, ch) if (exact and d > 0) else (float(c.get("tpa", 1.0)), 0.0, 0.0)
        if alpha <= 0.003:
            return
        x0 += dx; y0 += dy
        col = qcolor(c["tcol"])
        auto = QColor("white" if c["tcol"] == "black" else "black")
        edge = qcolor(c.get("tocol"), auto) if c.get("tocol") else auto
        boxc = qcolor(c.get("tbcol"), auto) if c.get("tbcol") else auto
        p = QPainter(im)
        p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.TextAntialiasing)
        p.setOpacity(max(0.0, min(1.0, alpha)))
        if c["tbox"]:
            bw = max(4, int(fs) // 3) * cw / self.size_px[0] * 2 * c.get("tbpad", 1.0)
            box = QColor(boxc); box.setAlphaF(float(c.get("tbop", .55)))
            p.fillRect(QRectF(x0 - bw, y0 - bw, tw + 2 * bw, th + 2 * bw), box)
        path = QPainterPath()
        for i, s in enumerate(lines):
            path.addText(x0, y0 + i * lh + fm.ascent(), f, s)
        if c["tsh"] and c.get("tshd", 1.0) > 0:
            off = max(2.0, fs // 16) * c.get("tshd", 1.0)
            shadow = QPainterPath(path); shadow.translate(off, off)
            sc = QColor("black"); sc.setAlphaF(.6)
            p.setPen(Qt.PenStyle.NoPen); p.setBrush(sc); p.drawPath(shadow)
        if c.get("tow", 1.0) > 0:
            outline = QColor(edge); outline.setAlphaF(.8)
            p.setPen(QPen(outline, max(1.0, fs / 22) * 2 * c.get("tow", 1.0), Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
            p.setBrush(Qt.BrushStyle.NoBrush); p.drawPath(path)
        p.setPen(Qt.PenStyle.NoPen); p.setBrush(col); p.drawPath(path); p.end()

    def draw_wm(self, p: QPainter, cw: int, ch: int) -> None:
        wm = self.wm
        if not (wm.get("on") and os.path.exists(wm.get("path", ""))):
            return
        if self._wm_cache[0] != wm["path"]:
            self._wm_cache = (wm["path"], QImage(wm["path"]))
        img = self._wm_cache[1]
        if img is None or img.isNull():
            return
        w = max(8, int(cw * wm["size"] / 100))
        img = img.scaledToWidth(w, Qt.TransformationMode.SmoothTransformation)
        m = 20 * cw / self.size_px[0]
        x = {"tl": m, "bl": m}.get(wm["pos"], cw - img.width() - m)
        y = {"tl": m, "tr": m}.get(wm["pos"], ch - img.height() - m)
        p.setOpacity(wm["op"]); p.drawImage(QPointF(x, y), img); p.setOpacity(1.0)

    # ---- dibuix ----
    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        p.fillRect(self.rect(), QColor(C["bg0"]))
        r = self.canvas_rect()
        cw = max(16, min(self.maxw, int(r.width() * self.devicePixelRatioF())))
        ch = max(16, int(round(cw * r.height() / r.width())))
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        p.setPen(Qt.PenStyle.NoPen)                                                     # ombra suau: el fotograma "flota" sobre el fons
        for k, a in ((14, 14), (9, 20), (5, 28)):
            p.setBrush(QColor(0, 0, 0, a)); p.drawRoundedRect(r.adjusted(-k, -k + 4, k, k + 4), 3 + k, 3 + k)
        p.drawImage(r, self.compose(cw, ch))
        p.setBrush(Qt.BrushStyle.NoBrush); p.setPen(QPen(QColor(255, 255, 255, 26), 1)); p.drawRect(r)
        if self.guides:
            p.setPen(QPen(QColor(255, 255, 255, 90), 1))
            for i in (1, 2):
                p.drawLine(QPointF(r.left() + r.width() * i / 3, r.top()), QPointF(r.left() + r.width() * i / 3, r.bottom()))
                p.drawLine(QPointF(r.left(), r.top() + r.height() * i / 3), QPointF(r.right(), r.top() + r.height() * i / 3))
            p.setPen(QPen(QColor(C["warn"]), 1, Qt.PenStyle.DashLine))
            for m in (.05, .10):                                          # marges de seguretat: acció (90 %) i títols (80 %)
                p.drawRect(r.adjusted(r.width() * m, r.height() * m, -r.width() * m, -r.height() * m))
        if self.snap_lines:                                                   # el clip toca el llenç: línia de guia
            p.setPen(QPen(QColor("#ff2d95"), 2))
            for axis, pos in self.snap_lines:
                if axis == "v":
                    p.drawLine(QPointF(pos, r.top()), QPointF(pos, r.bottom()))
                else:
                    p.drawLine(QPointF(r.left(), pos), QPointF(r.right(), pos))
        pr = None if self.bypass else self.primary()
        if pr is not None and pr[0]["text"].strip():                      # requadre del text: s'arrossega directament
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            p.setPen(QPen(QColor(C["accent"]), 1.2, Qt.PenStyle.DashLine)); p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawRect(self.text_rect(pr[0]).adjusted(-6, -4, 6, 4))
        g = None if self.bypass else self.handle_geom()
        if g is not None:
            c, ctr, pts = g
            hs = self.handles(g)
            acc = QColor(C["accent"])
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            dragging = self._mode is not None
            active = self.grab_i if dragging else self.hot
            p.setPen(QPen(acc, 3 if dragging else 1.5)); p.setBrush(Qt.BrushStyle.NoBrush); p.drawPolygon(QPolygonF(pts))
            p.setPen(QPen(acc, 1.5)); p.drawLine(hs[4] if hs[4] is not None else (pts[0] + pts[1]) / 2, hs[8])   # tija del tirador de rotació
            on = active == 8
            p.setPen(QPen(acc if on else QColor("white"), 2)); p.setBrush(QColor("white") if on else acc)
            p.drawEllipse(hs[8], 7.0 if on else 5.5, 7.0 if on else 5.5); p.setBrush(Qt.BrushStyle.NoBrush)
            for idx in (4, 5, 6, 7):                                      # vores: només estiren aquest costat
                q = hs[idx]
                if q is None:
                    continue
                on = idx == active
                p.save(); p.translate(q); p.rotate(c["rot"] + (0 if idx in (4, 6) else 90))
                w_, h_ = (20, 9) if on else (14, 6)
                p.setPen(QPen(acc if on else QColor("white"), 2 if on else 1)); p.setBrush(QColor("white") if on else acc)
                p.drawRoundedRect(QRectF(-w_ / 2, -h_ / 2, w_, h_), 3, 3); p.restore()
            for idx, q in enumerate(pts):                                 # quadradet + fletxa doble en diagonal a cada cantonada
                on = idx == active                                        # cantonada marcada: es tocada o arrossegada
                v = q - ctr
                n = math.hypot(v.x(), v.y()) or 1.0
                u = QPointF(v.x() / n, v.y() / n)
                nu = QPointF(-u.y(), u.x())
                if on:
                    glow = QColor(acc); glow.setAlpha(80)
                    p.setPen(Qt.PenStyle.NoPen); p.setBrush(glow); p.drawEllipse(q, 20, 20)
                ln = 22 if on else 16
                a1, a2 = q - u * ln, q + u * ln
                p.setPen(QPen(QColor("white") if on else acc, 3 if on else 2)); p.drawLine(a1, a2)
                for tip, sgn in ((a1, 1), (a2, -1)):
                    base = tip + u * ((8 if on else 6) * sgn)
                    p.drawLine(tip, base + nu * 5); p.drawLine(tip, base - nu * 5)
                half = 6 if on else 4
                p.setPen(QPen(acc if on else QColor("white"), 2 if on else 1)); p.setBrush(QColor("white") if on else acc)
                p.drawRect(QRectF(q.x() - half, q.y() - half, half * 2, half * 2))
                p.setBrush(Qt.BrushStyle.NoBrush)
            if dragging:                                                  # creu al centre i indicador del valor mentre s'arrossega
                p.setPen(QPen(QColor(255, 255, 255, 200), 1))
                p.drawLine(ctr + QPointF(-7, 0), ctr + QPointF(7, 0)); p.drawLine(ctr + QPointF(0, -7), ctr + QPointF(0, 7))
            if self.badge:
                txt, at = self.badge
                p.setFont(QFont(ui_family(), 9, QFont.Weight.Bold))
                tw = p.fontMetrics().horizontalAdvance(txt) + 14
                box = QRectF(min(max(at.x() - tw / 2, 4), self.width() - tw - 4), min(max(at.y() + 26, 4), self.height() - 26), tw, 20)
                p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(C["accent"])); p.drawRoundedRect(box, 5, 5)
                p.setPen(QColor("white")); p.drawText(box, Qt.AlignmentFlag.AlignCenter, txt)
        if self.bypass:
            p.setPen(QColor(C["warn"])); p.setFont(QFont(ui_family(), 9, QFont.Weight.Bold))
            p.drawText(r.adjusted(10, 8, -10, -8), Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft, "ORIGINAL (sense efectes)")
        p.end()
