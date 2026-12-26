#!/usr/bin/env python3
"""Preserve authored lines when LibreOffice imports ppt-master text shapes.

This is a post-export container fix, not a page authoring engine. It changes
only text frame width/x position and autofit. Text, run formatting, font sizes,
shape IDs, media, relationships, and all non-slide package parts are preserved.
"""

import argparse
import hashlib
import json
from pathlib import Path
import re
from zipfile import ZipFile

from lxml import etree


NS = {
    "p": "http://schemas.openxmlformats.org/presentationml/2006/main",
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
}
A = "{" + NS["a"] + "}"
SLIDE = re.compile(r"ppt/slides/slide\d+\.xml$")


def normalize_slide(data):
    root = etree.fromstring(data)
    count = 0
    for shape in root.findall(".//p:sp", NS):
        body = shape.find("p:txBody", NS)
        xfrm = shape.find("p:spPr/a:xfrm", NS)
        if body is None or xfrm is None or not body.findall(".//a:t", NS):
            continue
        off = xfrm.find("a:off", NS)
        ext = xfrm.find("a:ext", NS)
        bodypr = body.find("a:bodyPr", NS)
        if off is None or ext is None or bodypr is None:
            raise ValueError("Text shape has no complete frame geometry")
        width = int(ext.get("cx"))
        new_width = round(width * 1.23 + 8 * 9525)
        extra = new_width - width
        paragraph = body.find("a:p/a:pPr", NS)
        align = paragraph.get("algn", "l") if paragraph is not None else "l"
        x = int(off.get("x"))
        if align == "ctr":
            off.set("x", str(x - extra // 2))
        elif align == "r":
            off.set("x", str(x - extra))
        ext.set("cx", str(new_width))
        for child in list(bodypr):
            if child.tag in {A + "spAutoFit", A + "normAutofit", A + "noAutofit"}:
                bodypr.remove(child)
        etree.SubElement(bodypr, A + "noAutofit")
        count += 1
    return etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True), count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    if args.source.resolve() == args.output.resolve():
        parser.error("Source and output must differ; retain the unmodified native export")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    frames = slides = 0
    with ZipFile(args.source) as source, ZipFile(args.output, "w") as output:
        for item in source.infolist():
            data = source.read(item.filename)
            if SLIDE.fullmatch(item.filename):
                data, count = normalize_slide(data)
                frames += count
                slides += 1
            output.writestr(item, data)
    with ZipFile(args.output) as result:
        if result.testzip() is not None:
            raise ValueError("PPTX ZIP integrity failed")
    report = {
        "status": "passed",
        "source": str(args.source),
        "output": str(args.output),
        "slides": slides,
        "text_frames_normalized": frames,
        "changes": ["text frame horizontal headroom", "explicit noAutofit"],
        "source_sha256": hashlib.sha256(args.source.read_bytes()).hexdigest(),
        "output_sha256": hashlib.sha256(args.output.read_bytes()).hexdigest(),
        "scope": "Run once on the original ppt-master native export; not idempotent.",
    }
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
