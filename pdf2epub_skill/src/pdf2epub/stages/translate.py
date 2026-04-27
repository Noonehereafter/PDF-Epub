import json

def translate_semantic_ir(semantic_ir: dict, target_lang: str = "vi") -> dict:
    """Translates the semantic IR into the target language."""
    # A real implementation would call an LLM or Translation API here.
    # Since this is a self-contained skill skeleton meant for Antigravity Agent,
    # the Agent itself can provide translation by intercepting the blocks,
    # or we provide a placeholder wrapper here.

    for chapter in semantic_ir.get("chapters", []):
        for item in chapter.get("items", []):
            if item.get("semantic_type") in ("paragraph", "heading", "figure_caption"):
                original_text = item.get("text", "")

                # Mock translation logic for testing pipeline end-to-end
                # Real implementation relies on external translation engine
                item["translated_text"] = f"[VI] {original_text}"
                item["source_language"] = "en"
                item["target_language"] = target_lang
                item["translation_status"] = "translated"

    return semantic_ir
