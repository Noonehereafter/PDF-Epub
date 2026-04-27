# pdf2epub Antigravity Skill

This is the skill manifest for the PDF to EPUB conversion pipeline.

## External Integrations

### Stage 6: Translation
The pipeline's translation stage (`translate.py`) is designed to integrate seamlessly with an external translation skill. When calling the `run_pipeline` function from another Python module or Antigravity orchestration layer, you can pass a callback function to the `external_translator` parameter.

The pipeline handles parsing the PDF into logical blocks (Semantics IR), and will pass each block's text directly to the external skill.

```python
from pdf2epub_skill.src.pdf2epub.cli import run_pipeline
from external_translate_skill import translate_text # Import your external skill

# Hook the external translation skill into the pipeline
run_pipeline("input.pdf", "output.epub", "vi", external_translator=translate_text)
```
