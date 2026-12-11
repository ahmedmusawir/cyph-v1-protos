"""A small PDF writer: real text in an embedded TrueType subset, filled shapes, US Letter.

Python standard library only. It writes exactly what this prototype needs and no more:
rectangles, rounded rectangles, lines, one two-colour gradient, and text.
Text is written with glyph numbers (Identity-H) and a ToUnicode map, so a PDF reader
can extract the characters. The font program in the file holds only the glyphs used.
Coordinates given to this module are in points from the TOP-LEFT of the page.
"""
import hashlib
import struct
import zlib

PAGE_W, PAGE_H = 612.0, 792.0          # US Letter
KAPPA = 0.5523                         # circle-to-curve constant for rounded corners


def rgb(hex_colour):
    h = hex_colour.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def num(x):
    s = "%.3f" % x
    return s.rstrip("0").rstrip(".") if "." in s else s


class Font:
    """One TrueType file: character map, widths, and a subset of it for embedding."""

    def __init__(self, path, ps_name):
        with open(path, "rb") as fh:
            self.data = fh.read()
        self.ps_name = ps_name
        n = struct.unpack(">H", self.data[4:6])[0]
        self.tables = {}
        for i in range(n):
            tag, _, off, length = struct.unpack(">4sIII", self.data[12 + 16 * i:28 + 16 * i])
            self.tables[tag.decode("latin-1")] = (off, length)
        head = self.table("head")
        self.upm = struct.unpack(">H", head[18:20])[0]
        self.bbox = struct.unpack(">hhhh", head[36:44])
        self.loca_long = struct.unpack(">h", head[50:52])[0] == 1
        hhea = self.table("hhea")
        self.ascent, self.descent = struct.unpack(">hh", hhea[4:8])
        n_hm = struct.unpack(">H", hhea[34:36])[0]
        self.n_glyphs = struct.unpack(">H", self.table("maxp")[4:6])[0]
        hmtx = self.table("hmtx")
        adv = [struct.unpack(">H", hmtx[4 * i:4 * i + 2])[0] for i in range(n_hm)]
        self.advance = adv + [adv[-1]] * (self.n_glyphs - n_hm)
        os2 = self.table("OS/2")
        if struct.unpack(">H", os2[8:10])[0] & 0x0002:
            raise ValueError("font licence forbids embedding: " + path)
        self.cap_height = struct.unpack(">h", os2[88:90])[0] if struct.unpack(">H", os2[0:2])[0] >= 2 else self.ascent
        self.cmap = self._read_cmap()
        self.used = {0: None}              # glyph number -> character

    def table(self, tag):
        off, length = self.tables[tag]
        return self.data[off:off + length]

    def _read_cmap(self):
        cm = self.table("cmap")
        n = struct.unpack(">H", cm[2:4])[0]
        sub = None
        for i in range(n):
            plat, enc, off = struct.unpack(">HHI", cm[4 + 8 * i:12 + 8 * i])
            if (plat, enc) in ((3, 1), (0, 3)) and struct.unpack(">H", cm[off:off + 2])[0] == 4:
                sub = off
        if sub is None:
            raise ValueError("no Unicode character map (format 4) in font")
        segs = struct.unpack(">H", cm[sub + 6:sub + 8])[0] // 2
        p = sub + 14
        end = struct.unpack(">%dH" % segs, cm[p:p + 2 * segs])
        p += 2 * segs + 2
        start = struct.unpack(">%dH" % segs, cm[p:p + 2 * segs])
        p += 2 * segs
        delta = struct.unpack(">%dh" % segs, cm[p:p + 2 * segs])
        p += 2 * segs
        range_at = p
        roff = struct.unpack(">%dH" % segs, cm[p:p + 2 * segs])
        out = {}
        for i in range(segs):
            for c in range(start[i], end[i] + 1):
                if c == 0xFFFF:
                    continue
                if roff[i] == 0:
                    g = (c + delta[i]) & 0xFFFF
                else:
                    at = range_at + 2 * i + roff[i] + 2 * (c - start[i])
                    g = struct.unpack(">H", cm[at:at + 2])[0]
                    if g:
                        g = (g + delta[i]) & 0xFFFF
                if g:
                    out[c] = g
        return out

    def glyphs(self, text):
        out = []
        for ch in text:
            g = self.cmap.get(ord(ch))
            if g is None:
                raise ValueError("character %r is not in font %s" % (ch, self.ps_name))
            self.used[g] = ch
            out.append(g)
        return out

    def width(self, text, size):
        return sum(self.advance[self.cmap.get(ord(ch), 0)] for ch in text) * size / self.upm

    def _glyph_bytes(self, g):
        loca = self.table("loca")
        if self.loca_long:
            a, b = struct.unpack(">II", loca[4 * g:4 * g + 8])
        else:
            a, b = (2 * v for v in struct.unpack(">HH", loca[2 * g:2 * g + 4]))
        off = self.tables["glyf"][0]
        return self.data[off + a:off + b]

    def _components(self, glyph):
        """Glyph numbers a composite glyph is built from."""
        if len(glyph) < 10 or struct.unpack(">h", glyph[0:2])[0] >= 0:
            return []
        out, p = [], 10
        while True:
            flags, g = struct.unpack(">HH", glyph[p:p + 4])
            out.append(g)
            p += 4 + (4 if flags & 0x0001 else 2)
            p += 2 if flags & 0x0008 else 4 if flags & 0x0040 else 8 if flags & 0x0080 else 0
            if not flags & 0x0020:
                return out

    def subset(self):
        """A TrueType file with the same glyph numbers but outlines only for the glyphs used."""
        keep, todo = set(), list(self.used)
        while todo:
            g = todo.pop()
            if g not in keep:
                keep.add(g)
                todo += self._components(self._glyph_bytes(g))
        glyf, loca = b"", [0]
        for g in range(self.n_glyphs):
            if g in keep:
                d = self._glyph_bytes(g)
                glyf += d + b"\0" * (-len(d) % 4)
            loca.append(len(glyf))
        head = bytearray(self.table("head"))
        head[8:12] = b"\0\0\0\0"
        head[50:52] = struct.pack(">h", 1)
        parts = {"head": bytes(head), "hhea": self.table("hhea"), "maxp": self.table("maxp"),
                 "hmtx": self.table("hmtx"), "loca": struct.pack(">%dI" % len(loca), *loca), "glyf": glyf}
        for tag in ("cvt ", "fpgm", "prep"):
            if tag in self.tables:
                parts[tag] = self.table(tag)
        tags = sorted(parts)

        def checksum(b):
            b += b"\0" * (-len(b) % 4)
            return sum(struct.unpack(">%dI" % (len(b) // 4), b)) & 0xFFFFFFFF

        n = len(tags)
        power = 1
        while power * 2 <= n:
            power *= 2
        out = struct.pack(">IHHHH", 0x00010000, n, power * 16, power.bit_length() - 1, n * 16 - power * 16)
        offset, body, head_at = 12 + 16 * n, b"", 0
        for tag in tags:
            d = parts[tag]
            if tag == "head":
                head_at = offset
            out += struct.pack(">4sIII", tag.encode("latin-1"), checksum(d), offset, len(d))
            d += b"\0" * (-len(d) % 4)
            body += d
            offset += len(d)
        font = bytearray(out + body)
        font[head_at + 8:head_at + 12] = struct.pack(">I", (0xB1B0AFBA - checksum(bytes(font))) & 0xFFFFFFFF)
        return bytes(font)


class Page:
    def __init__(self, doc):
        self.doc = doc
        self.ops = []

    def _y(self, y):
        return PAGE_H - y

    def _path_rect(self, x, y, w, h, r):
        if r <= 0:
            return "%s %s %s %s re" % (num(x), num(self._y(y + h)), num(w), num(h))
        k = r * KAPPA
        x0, x1, y0, y1 = x, x + w, self._y(y + h), self._y(y)       # y0 bottom, y1 top
        p = ["%s %s m" % (num(x0 + r), num(y0)),
             "%s %s l" % (num(x1 - r), num(y0)),
             "%s %s %s %s %s %s c" % (num(x1 - r + k), num(y0), num(x1), num(y0 + r - k), num(x1), num(y0 + r)),
             "%s %s l" % (num(x1), num(y1 - r)),
             "%s %s %s %s %s %s c" % (num(x1), num(y1 - r + k), num(x1 - r + k), num(y1), num(x1 - r), num(y1)),
             "%s %s l" % (num(x0 + r), num(y1)),
             "%s %s %s %s %s %s c" % (num(x0 + r - k), num(y1), num(x0), num(y1 - r + k), num(x0), num(y1 - r)),
             "%s %s l" % (num(x0), num(y0 + r)),
             "%s %s %s %s %s %s c" % (num(x0), num(y0 + r - k), num(x0 + r - k), num(y0), num(x0 + r), num(y0)),
             "h"]
        return " ".join(p)

    def rect(self, x, y, w, h, fill=None, stroke=None, radius=0, line_width=0.75):
        op = self._path_rect(x, y, w, h, radius)
        if fill:
            self.ops.append("%s %s %s rg %s f" % (*map(num, rgb(fill)), op))
        if stroke:
            self.ops.append("%s w %s %s %s RG %s S" % (num(line_width), *map(num, rgb(stroke)), op))

    def gradient_rect(self, x, y, w, h, start, end, radius=0):
        """Left-to-right, top-to-bottom two-colour blend, clipped to a rounded rectangle."""
        name = self.doc.shading((x, self._y(y), x + w, self._y(y + h)), rgb(start), rgb(end))
        self.ops.append("q %s W n /%s sh Q" % (self._path_rect(x, y, w, h, radius), name))

    def line(self, x1, y1, x2, y2, colour, width=0.6):
        self.ops.append("%s w %s %s %s RG %s %s m %s %s l S" % (
            num(width), *map(num, rgb(colour)), num(x1), num(self._y(y1)), num(x2), num(self._y(y2))))

    def text(self, x, baseline, text, font, size, colour, align="left"):
        """Draws one line of text. align='right' puts the END of the text at x."""
        if not text:
            return
        f = self.doc.fonts[font]
        if align == "right":
            x -= f.width(text, size)
        hexed = "".join("%04X" % g for g in f.glyphs(text))
        self.ops.append("BT /%s %s Tf %s %s %s rg 1 0 0 1 %s %s Tm <%s> Tj ET" % (
            font, num(size), *map(num, rgb(colour)), num(x), num(self._y(baseline)), hexed))


class Document:
    def __init__(self, title, creation_stamp):
        """creation_stamp: 'YYYYMMDDHHMM' supplied by the caller, never read from the clock."""
        self.title = title
        self.stamp = creation_stamp
        self.fonts = {}
        self.pages = []
        self.shadings = []

    def add_font(self, key, path, ps_name):
        self.fonts[key] = Font(path, ps_name)

    def page(self):
        p = Page(self)
        self.pages.append(p)
        return p

    def shading(self, box, c0, c1):
        self.shadings.append((box, c0, c1))
        return "Sh%d" % len(self.shadings)

    def save(self, path):
        objs = []                                    # object bodies, numbered from 1

        def add(body):
            objs.append(body if isinstance(body, bytes) else body.encode("latin-1"))
            return len(objs)

        def stream(dictionary, data):
            z = zlib.compress(data, 9)
            return ("<< %s /Filter /FlateDecode /Length %d >>\nstream\n" % (dictionary, len(z))).encode("latin-1") \
                + z + b"\nendstream"

        font_refs = []
        for key in sorted(self.fonts):
            f = self.fonts[key]
            program = f.subset()
            used = sorted(g for g in f.used if g)
            tag = "".join(chr(65 + b % 26) for b in hashlib.sha256(repr((f.ps_name, used)).encode()).digest()[:6])
            base = "%s+%s" % (tag, f.ps_name)
            k = 1000.0 / f.upm
            file_obj = add(stream("/Length1 %d" % len(program), program))
            desc = add("<< /Type /FontDescriptor /FontName /%s /Flags 32 /FontBBox [%s] /ItalicAngle 0 "
                       "/Ascent %s /Descent %s /CapHeight %s /StemV 80 /FontFile2 %d 0 R >>" % (
                           base, " ".join(num(v * k) for v in f.bbox), num(f.ascent * k), num(f.descent * k),
                           num(f.cap_height * k), file_obj))
            widths = " ".join("%d [%s]" % (g, num(f.advance[g] * k)) for g in used)
            cid = add("<< /Type /Font /Subtype /CIDFontType2 /BaseFont /%s "
                      "/CIDSystemInfo << /Registry (Adobe) /Ordering (Identity) /Supplement 0 >> "
                      "/FontDescriptor %d 0 R /DW 1000 /W [%s] /CIDToGIDMap /Identity >>" % (base, desc, widths))
            lines = ["/CIDInit /ProcSet findresource begin", "12 dict begin", "begincmap",
                     "/CIDSystemInfo << /Registry (Adobe) /Ordering (UCS) /Supplement 0 >> def",
                     "/CMapName /Adobe-Identity-UCS def", "/CMapType 2 def",
                     "1 begincodespacerange", "<0000> <FFFF>", "endcodespacerange"]
            for i in range(0, len(used), 100):
                chunk = used[i:i + 100]
                lines.append("%d beginbfchar" % len(chunk))
                lines += ["<%04X> <%04X>" % (g, ord(f.used[g])) for g in chunk]
                lines.append("endbfchar")
            lines += ["endcmap", "CMapName currentdict /CMap defineresource pop", "end", "end"]
            to_unicode = add(stream("", "\n".join(lines).encode("latin-1")))
            font_refs.append("/%s %d 0 R" % (key, add(
                "<< /Type /Font /Subtype /Type0 /BaseFont /%s /Encoding /Identity-H "
                "/DescendantFonts [%d 0 R] /ToUnicode %d 0 R >>" % (base, cid, to_unicode))))

        shade_refs = []
        for i, (box, c0, c1) in enumerate(self.shadings, start=1):
            shade_refs.append("/Sh%d %d 0 R" % (i, add(
                "<< /ShadingType 2 /ColorSpace /DeviceRGB /Coords [%s] /Extend [true true] "
                "/Function << /FunctionType 2 /Domain [0 1] /C0 [%s] /C1 [%s] /N 1 >> >>" % (
                    " ".join(map(num, box)), " ".join(map(num, c0)), " ".join(map(num, c1))))))
        resources = add("<< /Font << %s >> /Shading << %s >> >>" % (" ".join(font_refs), " ".join(shade_refs)))

        pages_obj = len(objs) + 2 * len(self.pages) + 1
        kids = []
        for p in self.pages:
            content = add(stream("", "\n".join(p.ops).encode("latin-1")))
            kids.append(add("<< /Type /Page /Parent %d 0 R /MediaBox [0 0 %s %s] /Resources %d 0 R "
                            "/Contents %d 0 R >>" % (pages_obj, num(PAGE_W), num(PAGE_H), resources, content)))
        assert add("<< /Type /Pages /Count %d /Kids [%s] >>" % (
            len(kids), " ".join("%d 0 R" % k for k in kids))) == pages_obj
        catalog = add("<< /Type /Catalog /Pages %d 0 R >>" % pages_obj)
        safe_title = "".join(c for c in self.title if 32 <= ord(c) < 127 and c not in "()\\")
        info = add("<< /Title (%s) /Producer (PROTO-PDF prototype writer, Python standard library) "
                   "/CreationDate (D:%s00Z) >>" % (safe_title, self.stamp))

        out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
        offsets = []
        for i, body in enumerate(objs, start=1):
            offsets.append(len(out))
            out += b"%d 0 obj\n" % i + body + b"\nendobj\n"
        file_id = hashlib.sha256(bytes(out)).hexdigest()[:32].upper()
        xref = len(out)
        out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1)
        for off in offsets:
            out += b"%010d 00000 n \n" % off
        out += ("trailer\n<< /Size %d /Root %d 0 R /Info %d 0 R /ID [<%s> <%s>] >>\nstartxref\n%d\n%%%%EOF\n" % (
            len(objs) + 1, catalog, info, file_id, file_id, xref)).encode("latin-1")
        with open(path, "wb") as fh:
            fh.write(out)
        return len(self.pages)
