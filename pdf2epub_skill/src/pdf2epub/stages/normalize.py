def normalize_page(pdf_path: str, page_no: int, dpi: int = 300) -> dict:
    return {
        "page_no": page_no,
        "skew_angle": 0.0,
        "variant_paths": {},
        "selected_variant": None
    }
