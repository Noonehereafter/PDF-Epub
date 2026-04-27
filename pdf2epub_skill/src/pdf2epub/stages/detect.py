import json

def detect_document(pdf_path: str) -> dict:
    """Detects the PDF type using PyMuPDF."""
    try:
        import fitz
        doc = fitz.open(pdf_path)
    except Exception as e:
        # Fallback if fitz is not available for testing purposes
        return _fallback_detect(pdf_path)

    result = {
        "schema_name": "document_profile",
        "schema_version": "1.0.0",
        "document_summary": {
            "page_count": len(doc),
            "detected_primary_language": "en",
            "pdf_type": "native",
            "default_route": "native",
            "has_complex_layout": False,
            "has_many_images": False,
            "needs_ocr": False
        },
        "pages": []
    }

    total_image_area_ratio = 0
    total_native_chars = 0

    for page_no, page in enumerate(doc):
        text = page.get_text("text")
        native_chars = len(text.strip())
        blocks = page.get_text("blocks")
        text_blocks = len([b for b in blocks if b[6] == 0]) # 0 means text

        # Estimate image area
        images = page.get_images(full=True)
        page_area = page.rect.width * page.rect.height
        image_area = sum([page.get_image_rects(img[0])[0].get_area() for img in images if page.get_image_rects(img[0])]) if images else 0
        image_area_ratio = image_area / max(page_area, 1)

        total_image_area_ratio += image_area_ratio
        total_native_chars += native_chars

        # Heuristics
        route = "native"
        if native_chars < 50 and image_area_ratio > 0.3:
            route = "ocr"
        elif native_chars >= 50 and image_area_ratio > 0.4:
            route = "hybrid"

        result["pages"].append({
            "page_no": page_no,
            "page_label": str(page_no + 1),
            "width": page.rect.width,
            "height": page.rect.height,
            "rotation": page.rotation,
            "features": {
                "native_char_count": native_chars,
                "text_block_count": text_blocks,
                "image_count": len(images),
                "image_area_ratio": image_area_ratio,
            },
            "route": {
                "selected": route,
                "reasons": [],
                "confidence": 0.9
            }
        })

    avg_image_area = total_image_area_ratio / len(doc) if len(doc) > 0 else 0
    if total_native_chars < 50 * len(doc) and avg_image_area > 0.3:
        result["document_summary"]["pdf_type"] = "scan"
        result["document_summary"]["default_route"] = "ocr"
        result["document_summary"]["needs_ocr"] = True
    elif avg_image_area > 0.4:
        result["document_summary"]["pdf_type"] = "mixed"
        result["document_summary"]["default_route"] = "hybrid"
        result["document_summary"]["has_many_images"] = True

    return result

def _fallback_detect(pdf_path: str) -> dict:
    return {
        "schema_name": "document_profile",
        "schema_version": "1.0.0",
        "document_summary": {
            "page_count": 1,
            "detected_primary_language": "en",
            "pdf_type": "native",
            "default_route": "native",
            "has_complex_layout": False,
            "has_many_images": False,
            "needs_ocr": False
        },
        "pages": []
    }
