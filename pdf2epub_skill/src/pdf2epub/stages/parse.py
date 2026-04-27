import json

def parse_page(doc, page_no: int, source_mode: str) -> dict:
    """Parses a page into intermediate representation (IR)."""
    if doc is None:
        return _fallback_parse(page_no)

    try:
        page = doc[page_no]
        raw = page.get_text("dict")
        blocks = []

        for idx, b in enumerate(raw.get("blocks", [])):
            if b["type"] == 0: # text
                block = _parse_text_block(b, page_no, source_mode, idx)
            elif b["type"] == 1: # image
                block = _parse_image_block(b, page_no, idx)
            else:
                block = _parse_unknown_block(b, page_no, idx)
            blocks.append(block)

        # Simplified reading order assignment
        blocks = sorted(blocks, key=lambda x: (x["bbox"][1], x["bbox"][0]))
        for i, b in enumerate(blocks):
            b["reading_order"] = i

        return {
            "page_no": page_no,
            "width": page.rect.width,
            "height": page.rect.height,
            "blocks": blocks,
            "figures": [], # Figures would be linked in a full implementation
            "header_candidates": [],
            "footer_candidates": []
        }
    except Exception:
        return _fallback_parse(page_no)

def _parse_text_block(b: dict, page_no: int, source_mode: str, idx: int) -> dict:
    return {
        "id": f"blk-p{page_no:04d}-{idx:04d}",
        "page_no": page_no,
        "bbox": b["bbox"],
        "block_type": "text",
        "source": source_mode,
        "lines": b.get("lines", []),
        "text": "".join([span["text"] for line in b.get("lines", []) for span in line.get("spans", [])])
    }

def _parse_image_block(b: dict, page_no: int, idx: int) -> dict:
    return {
        "id": f"img-p{page_no:04d}-{idx:04d}",
        "page_no": page_no,
        "bbox": b["bbox"],
        "block_type": "image",
        "source": "native",
        "lines": [],
        "text": ""
    }

def _parse_unknown_block(b: dict, page_no: int, idx: int) -> dict:
    return {
        "id": f"unk-p{page_no:04d}-{idx:04d}",
        "page_no": page_no,
        "bbox": b["bbox"],
        "block_type": "unknown",
        "source": "native",
        "lines": [],
        "text": ""
    }

def _fallback_parse(page_no: int) -> dict:
     return {
        "page_no": page_no,
        "width": 0.0,
        "height": 0.0,
        "blocks": [],
        "figures": [],
        "header_candidates": [],
        "footer_candidates": []
    }
