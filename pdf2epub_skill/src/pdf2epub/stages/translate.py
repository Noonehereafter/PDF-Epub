import json
from typing import Callable, Optional

def translate_semantic_ir(semantic_ir: dict, target_lang: str = "vi", translator_callback: Optional[Callable[[str, str], str]] = None) -> dict:
    """
    Translates the semantic IR into the target language.

    If 'translator_callback' is provided (e.g., pointing to an external Antigravity translation skill),
    it is used to translate each block. Otherwise, it falls back to a mock representation.
    """
    for chapter in semantic_ir.get("chapters", []):
        for item in chapter.get("items", []):
            if item.get("semantic_type") in ("paragraph", "heading", "figure_caption"):
                original_text = item.get("text", "")

                if translator_callback:
                    # Delegate translation to the external skill
                    try:
                        translated_text = translator_callback(original_text, target_lang)
                        item["translation_status"] = "translated"
                    except Exception as e:
                        print(f"External translation skill failed for block {item['id']}: {e}")
                        translated_text = original_text
                        item["translation_status"] = "failed"
                else:
                    # Mock translation logic for local testing without the external skill
                    translated_text = f"[VI] {original_text}"
                    item["translation_status"] = "mock_translated"

                item["translated_text"] = translated_text
                item["source_language"] = "en"
                item["target_language"] = target_lang

    return semantic_ir
