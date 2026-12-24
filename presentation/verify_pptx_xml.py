"""Strict OOXML Integrity Verifier for MFI_Topic6_Executive_Defense.pptx."""

from __future__ import annotations

import sys
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
from pptx import Presentation

PPTX_PATH = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parent / "MFI_Topic6_Executive_Defense.pptx"
NS = {
    "p": "http://schemas.openxmlformats.org/presentationml/2006/main",
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
}


def main() -> None:
    assert PPTX_PATH.exists(), f"Missing {PPTX_PATH}"
    prs = Presentation(str(PPTX_PATH))
    assert len(prs.slides) == 20, f"Expected 20 slides, got {len(prs.slides)}"

    all_text = []
    notes_count = 0
    img_count = 0
    for idx, slide in enumerate(prs.slides, start=1):
        for sh in slide.shapes:
            if sh.has_text_frame:
                all_text.append(sh.text)
            if sh.shape_type == 13:
                img_count += 1
        if slide.has_notes_slide and slide.notes_slide.notes_text_frame.text.strip():
            notes_count += 1

    joined = "\n".join(all_text).lower()
    assert "bred" not in joined and "flexcube" not in joined, "Forbidden BRED/FLEXCUBE reference found!"
    assert "dark mode" not in joined, "Forbidden dark mode mention found in academic presentation!"
    assert notes_count == 20, f"Expected 20/20 speaker notes, got {notes_count}/20"
    assert img_count >= 8, f"Expected >=8 embedded images (diagrams + Light Mode app peek), got {img_count}"

    transitions = 0
    timings = 0
    hlinks = 0
    with zipfile.ZipFile(PPTX_PATH, "r") as zf:
        for idx in range(1, 21):
            slide_xml = f"ppt/slides/slide{idx}.xml"
            rels_xml = f"ppt/slides/_rels/slide{idx}.xml.rels"
            root = ET.fromstring(zf.read(slide_xml))
            children = [c.tag.split("}")[-1] for c in root]
            assert "transition" in children, f"Slide {idx} missing <p:transition>"
            assert "timing" in children, f"Slide {idx} missing <p:timing>"
            assert children.index("cSld") < children.index("transition") < children.index("timing"), (
                f"Slide {idx} invalid child order: {children}"
            )
            transitions += 1
            timings += 1

            # Verify unique cTn ids and valid spTgt spid targets
            sp_ids = {el.attrib["id"] for el in root.findall(".//p:spTree//p:cNvPr", NS) if "id" in el.attrib}
            ctn_ids = [el.attrib["id"] for el in root.findall(".//p:timing//p:cTn", NS) if "id" in el.attrib]
            assert len(ctn_ids) == len(set(ctn_ids)), f"Slide {idx} duplicate cTn ids!"
            for sp_tgt in root.findall(".//p:timing//p:spTgt", NS):
                spid = sp_tgt.attrib.get("spid")
                assert spid in sp_ids, f"Slide {idx} invalid animation spTgt spid={spid}"

            # Verify hlinkClick rIds exist in slide rels
            rels_root = ET.fromstring(zf.read(rels_xml))
            valid_rids = {rel.attrib["Id"] for rel in rels_root}
            for hl in root.findall(".//a:hlinkClick", NS):
                rid = hl.attrib.get(f"{{{NS['r']}}}id")
                if rid:
                    assert rid in valid_rids, f"Slide {idx} broken hlinkClick r:id={rid}"
                hlinks += 1

    assert hlinks == 0, f"Expected 0 artificial navigation hyperlinks, got {hlinks}"
    print(
        f"PPTX OOXML PASS: slides=20 images={img_count} notes={notes_count}/20 "
        f"transitions={transitions}/20 timings={timings}/20 hlinks={hlinks} dark_mode=0 bred_flex=0"
    )


if __name__ == "__main__":
    main()
