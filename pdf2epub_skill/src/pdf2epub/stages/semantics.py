import json

def classify_semantics(document_ir: dict) -> dict:
    """Classifies block semantics to build chapters/headings."""
    chapters = []
    current_chapter_items = []
    chapter_counter = 1

    # Improved heuristic parsing to demonstrate full pipeline value
    for page in document_ir.get("pages", []):
        for b in page.get("blocks", []):
            if b["block_type"] == "text":
                text = b.get("text", "").strip()
                if not text:
                    continue

                # Simple heuristic: if it's short and starts with a capital or number, might be a heading
                is_heading = len(text) < 60 and (text[0].isupper() or text[0].isdigit())

                if is_heading:
                    # Start a new chapter if we already have items in the current one
                    if current_chapter_items:
                        chapters.append({
                            "chapter_id": f"chap-{chapter_counter:03d}",
                            "title": current_chapter_items[0].get("text", f"Chapter {chapter_counter}"),
                            "page_start": 0, # simplified
                            "page_end": 0,
                            "items": current_chapter_items
                        })
                        chapter_counter += 1
                        current_chapter_items = []

                    current_chapter_items.append({
                        "id": f"sem-{b['id']}",
                        "source_block_ids": [b["id"]],
                        "semantic_type": "heading",
                        "level": 1,
                        "text": text
                    })
                else:
                    current_chapter_items.append({
                        "id": f"sem-{b['id']}",
                        "source_block_ids": [b["id"]],
                        "semantic_type": "paragraph",
                        "text": text
                    })

    if current_chapter_items:
        chapters.append({
            "chapter_id": f"chap-{chapter_counter:03d}",
            "title": current_chapter_items[0].get("text", f"Chapter {chapter_counter}") if current_chapter_items[0]["semantic_type"] == "heading" else f"Chapter {chapter_counter}",
            "page_start": 0,
            "page_end": len(document_ir.get("pages", [])) - 1,
            "items": current_chapter_items
        })

    return {
        "schema_name": "semantic_ir",
        "schema_version": "1.0.0",
        "pages": document_ir.get("pages", []),
        "chapters": chapters,
        "toc_candidates": []
    }
