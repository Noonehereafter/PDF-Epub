import argparse
import sys
import json
import os
from typing import Optional, Callable
from src.pdf2epub.stages.detect import detect_document
from src.pdf2epub.stages.ocr import ocr_document
from src.pdf2epub.stages.parse import parse_page
from src.pdf2epub.stages.semantics import classify_semantics
from src.pdf2epub.stages.translate import translate_semantic_ir
from src.pdf2epub.stages.compose_epub import compose_epub
from src.pdf2epub.stages.validate import validate_epub

def run_pipeline(pdf_path: str, output_epub: str, target_lang: str = "vi", external_translator: Optional[Callable[[str, str], str]] = None):
    print(f"Running pipeline for {pdf_path}...")

    if not os.path.exists(pdf_path):
        print(f"Error: PDF file {pdf_path} not found.")
        return

    # Stage 1: Detect
    print("Stage 1: Detecting document profile...")
    detect_res = detect_document(pdf_path)
    print("Detect complete:", json.dumps(detect_res["document_summary"]))

    # Stage 2 & 3: OCR
    print("Stage 2/3: Running OCR orchestrator...")
    ocr_res = ocr_document(pdf_path, detect_res, {})
    working_pdf = ocr_res["ocr_pdf"]
    print(f"OCR mode used: {ocr_res['mode']}")

    # Stage 4: Parse
    print("Stage 4: Parsing layout to IR...")
    import fitz
    doc = None
    try:
        doc = fitz.open(working_pdf)
    except Exception as e:
        print(f"Warning: Could not open PDF for parsing: {e}")
        pass

    pages_ir = []
    for i in range(detect_res["document_summary"].get("page_count", 1)):
        pages_ir.append(parse_page(doc, i, "native"))

    doc_ir = {"pages": pages_ir}

    # Stage 5: Semantics
    print("Stage 5: Classifying semantics...")
    sem_ir = classify_semantics(doc_ir)

    # Stage 6: Translate
    print(f"Stage 6: Translating to {target_lang}...")
    if external_translator:
        print("Note: Delegating text to external translation skill.")
    else:
        print("Note: No external translator hooked. Using mock translation.")
    trans_ir = translate_semantic_ir(sem_ir, target_lang, translator_callback=external_translator)

    # Stage 7: Compose EPUB
    print("Stage 7: Composing EPUB...")
    compose_epub(trans_ir, output_epub)
    print(f"EPUB composed successfully at {output_epub}")

    # Stage 8: Validate
    print("Stage 8: Validating EPUB...")
    val_res = validate_epub(output_epub)
    print("Validation status:", val_res["status"])

def main():
    parser = argparse.ArgumentParser(description="PDF to EPUB conversion pipeline.")
    parser.add_argument("pdf", help="Path to input PDF file")
    parser.add_argument("output", help="Path to output EPUB file")
    parser.add_argument("--lang", default="vi", help="Target language (default: vi)")
    args = parser.parse_args()

    # In a full Antigravity integration, you would import the external translation skill here
    # and pass it to the pipeline. For CLI usage, we leave it as None (mock).
    run_pipeline(args.pdf, args.output, args.lang, external_translator=None)

if __name__ == "__main__":
    main()
