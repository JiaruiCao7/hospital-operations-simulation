"""Typeset the accompanying Markdown report with its saved figures.

The text is a dated analysis. Re-running an experiment cannot update the
interpretation automatically. Review the manuscript before issuing a new PDF.
"""
from pathlib import Path
import os
import re
from urllib.parse import urljoin

import matplotlib
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader, simpleSplit
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

W, H = A4
LEFT = 46
RIGHT = W - LEFT
WIDTH = RIGHT - LEFT
INK, TEAL, GREY = "#152f3b", "#006f6b", "#496274"
LINE, TINT, RUST = "#b8cece", "#e7f4f1", "#a74b29"
MEASURE = pdfmetrics.stringWidth


def register():
    """Optionally use a directory of static Google Fonts in family subfolders."""
    optional = os.environ.get("REPORT_FONT_DIR")
    bundled = Path(matplotlib.get_data_path()) / "fonts/ttf"
    for key, family, bold, face in [
        ("title", "Lora", True, "DejaVuSerif-Bold"),
        ("intro", "Lora", False, "DejaVuSerif"),
        ("body", "Lato", False, "DejaVuSans"),
        ("strong", "Lato", True, "DejaVuSans-Bold"),
        ("label", "Inter", True, "DejaVuSans-Bold"),
        ("caption", "Inter", False, "DejaVuSans"),
        ("code", "", False, "DejaVuSansMono"),
    ]:
        path = bundled / (face + ".ttf")
        if optional and family:
            variant = "700Bold" if bold else "400Regular"
            path = Path(optional) / family.lower() / f"{family}_{variant}.ttf"
        pdfmetrics.registerFont(TTFont(key, str(path)))


def draw(c, x, top, value, font, size, colour=INK, right=False):
    c.setFillColor(colour)
    c.setFont(font, size)
    method = c.drawRightString if right else c.drawString
    method(x, H - top, value)


def line(c, top, left=LEFT, right=RIGHT, colour=LINE):
    c.setStrokeColor(colour)
    c.setLineWidth(0.55)
    c.line(left, H - top, right, H - top)


def box(c, top, height, colour, x=LEFT, width=WIDTH):
    c.setFillColor(colour)
    c.rect(x, H - top - height, width, height, fill=1, stroke=0)


def tabulate(c, block, top, scale):
    rows = [s.strip("|").split("|") for s in block.splitlines()]
    align = [col.strip().endswith(":") for col in rows.pop(1)]
    rows = [[cell.strip() for cell in row] for row in rows]
    if any(len(row) != len(align) for row in rows):
        raise ValueError(block)
    size = 10.75 * scale
    lengths = [max(MEASURE(t.strip("*"), "strong", 1) for t in col)
               for col in zip(*rows)]
    size = min(size, (WIDTH - len(align)*13) / sum(lengths))
    if size < 8.0:
        raise ValueError(f"Wide table: {rows[0]}")
    gap = (WIDTH - size * sum(lengths)) / len(align)
    widths = [v*size + gap for v in lengths]
    h = 23.2*scale
    for idx, row in enumerate(rows):
        highlight = row[0].startswith("**")
        if idx == 0 or highlight:
            box(c, top, h, INK if idx == 0 else TINT)
        x = LEFT
        for field, width, right in zip(row, widths, align):
            x0 = x + width - 7 if right else x + 7
            draw(c, x0, top + h/2 + size*.32, field.strip("*"),
                 "strong" if not idx or highlight else "body",
                 size*.94 if not idx else size,
                 "#ffffff" if not idx else TEAL if highlight else INK, right)
            x += width
        top += h
        if idx:
            line(c, top)
    return top + 10*scale


def content(c, blocks, top, scale, folder):
    for block in blocks:
        if block.startswith("|"):
            top = tabulate(c, block, top, scale)
        elif block.startswith("!["):
            path = folder / re.fullmatch(r"!\[.*?\]\((.+)\)", block)[1]
            im = ImageReader(str(path))
            w, h = im.getSize()
            width = WIDTH*min(1, scale)
            height = width*h/w
            c.drawImage(im, (W-width)/2, H-top-height, width, height)
            top += height + 7*scale
        elif block.startswith("```"):
            lines = block.splitlines()[1:-1]
            size = min(10*scale, (WIDTH-24)/max(MEASURE(s, "code", 1) for s in lines))
            if size < 7.6:
                raise ValueError(lines)
            height = len(lines)*size*1.42+13
            box(c, top, height, "#f1f6f6")
            box(c, top, height, TEAL, width=1.8)
            for i, s in enumerate(lines):
                draw(c, LEFT+11, top+6+size*(1+i*1.42), s, "code", size)
            top += height + 11*scale
        else:
            font, size, leading, gap, colour = "body", 11.9, 16.3, 9.6, INK
            if block.startswith("### "):
                block = block[4:]
                top += 4*scale
                font, size, leading, gap = "strong", 14, 17.2, 4
            elif block.startswith("> "):
                block = block[2:]
                font, size, leading, gap, colour = "intro", 12.5, 17.8, 13, TEAL
            elif block.startswith("*"):
                block = block.strip("*")
                font, size, leading, gap, colour = "caption", 9.45, 13.5, 10, GREY
            for s in simpleSplit(block.replace("`", ""), font, size*scale, WIDTH):
                draw(c, LEFT, top+size*scale*.88, s, font, size*scale, colour)
                top += leading*scale
            top += gap*scale
    return top


def render(source, output=None, brief=False):
    register()
    source = Path(source)
    pages = source.read_text(encoding="utf-8").strip().split("\n\n---\n\n")
    name, repo, sha = pages[0].splitlines()[0][5:-4].rsplit(" / ", 2)
    if brief:
        pages = pages[:1]
    target = output or source.with_suffix(".pdf")
    c = Canvas(str(target), pagesize=A4, invariant=True, pageCompression=1)
    c.setAuthor("Jiarui Cao")
    base = f"https://github.com/{repo}/blob/{sha}/{source.parent.name}/"
    for page, item in enumerate(pages, 1):
        pieces = item.strip().split("\n\n")
        if page == 1:
            pieces.pop(0)
        tag = pieces.pop(0)[5:-4]
        title = pieces.pop(0).lstrip("# ")
        if page == 1:
            c.setTitle(title)
            pieces.pop(0)
        c.bookmarkPage(str(page))
        c.addOutlineEntry(title, str(page))
        for i, h in enumerate([6, 10, 14]):
            box(c, 40-h, h, RUST if i == 0 else TEAL, LEFT+i*5, 3.3)
        draw(c, LEFT+21, 40, name, "label", 8.2, TEAL)
        draw(c, RIGHT, 40, "OPERATIONS BRIEF" if brief else tag, "label", 8.2, GREY, True)
        line(c, 50)
        top = 63
        size = 26 if page == 1 else 23.8
        lines = simpleSplit(title, "title", size, WIDTH)
        if len(lines) > 1 and MEASURE(title, "title", 21.3) <= WIDTH:
            size = (WIDTH-1)/MEASURE(title, "title", 1)
            lines = [title]
        for line_text in lines:
            draw(c, LEFT, top+size, line_text, "title", size)
            top += 1.18*size
        top += 9
        if page == 1:
            draw(c, LEFT, top+8, "Jiarui Cao     /     18 December 2026", "label", 9, GREY)
            label = "Analysis version " + sha[:7]
            draw(c, RIGHT, top+8, label, "caption", 9, GREY, True)
            c.linkURL(f"https://github.com/{repo}/tree/{sha}",
                      (RIGHT-MEASURE(label, "caption", 9), H-top-10, RIGHT, H-top+2))
            line(c, top+17)
            top += 30
        links = re.findall(r"\[([^]]+)\]\(([^)]+)\)", pieces.pop())
        if not links:
            raise ValueError(f"Missing sources for {title}")
        line(c, 791)
        x = LEFT
        for label, href in links:
            url = urljoin(base, href)
            size = 8.3
            draw(c, x, 808, label, "caption", size, TEAL)
            end = x + MEASURE(label, "caption", size)
            line(c, 811, x, end, "#83b8b0")
            c.linkURL(url, (x, H-813, end, H-799))
            x = end + 15
        if x > RIGHT-37:
            raise ValueError("Shorten footer links")
        draw(c, RIGHT, 808, f"{page:02d}   /   {len(pages):02d}", "label", 8.4, GREY, True)
        for step in range(108, 79, -1):
            start = len(c._code)
            bottom = content(c, pieces, top, step/100, source.parent)
            if bottom <= 784:
                break
            del c._code[start:]
        else:
            raise ValueError(f"Too much on page {page}")
        print(f"{source.stem} {page:02d}  scale {step}  end {bottom:.0f}  {title}")
        c.showPage()
    c.save()

