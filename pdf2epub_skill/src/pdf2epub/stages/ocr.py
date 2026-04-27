import json
import subprocess
import os

def ocr_document(pdf_path: str, detect_result: dict, cfg: dict) -> dict:
    """Orchestrates OCR based on document profile using ocrmypdf."""
    ocr_pages = [p for p in detect_result.get("pages", []) if p.get("route", {}).get("selected") in ("ocr", "hybrid")]

    if not ocr_pages:
        return {
            "mode": "none",
            "ocr_pdf": pdf_path,
            "pages": []
        }

    output_pdf = pdf_path.replace(".pdf", "_ocr.pdf")

    # Check if ocrmypdf is available
    import shutil
    if shutil.which("ocrmypdf"):
        try:
            # We skip text because we only want to OCR what doesn't have text
            # This is the "mixed PDF" and "scan book" strategy recommended.
            subprocess.run(["ocrmypdf", "--skip-text", "-l", "eng+vie", pdf_path, output_pdf], check=True, capture_output=True)
            return {
                "mode": "ocrmypdf",
                "ocr_pdf": output_pdf,
                "pages": [{"page_no": p["page_no"], "ocr_applied": True} for p in ocr_pages]
            }
        except subprocess.CalledProcessError as e:
            print(f"OCR failed: {e.stderr}")
            pass

    # Fallback if ocrmypdf isn't available or fails
    return {
        "mode": "fallback_none",
        "ocr_pdf": pdf_path,
        "pages": [{"page_no": p["page_no"], "ocr_applied": False} for p in ocr_pages]
    }
