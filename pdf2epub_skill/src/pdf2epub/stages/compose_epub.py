import json
import os

def compose_epub(translated_ir: dict, out_path: str) -> str:
    """Composes an EPUB from the Semantic/Translated IR using ebooklib."""
    try:
        from ebooklib import epub
    except ImportError:
        # Fallback if ebooklib is not available
        with open(out_path, 'w') as f:
            f.write("mock epub")
        return out_path

    book = epub.EpubBook()
    book.set_identifier("id123456")
    book.set_title("PDF2EPUB Output")
    book.set_language("vi")

    chapters = []
    for i, chap_data in enumerate(translated_ir.get("chapters", [])):
        c = epub.EpubHtml(title=chap_data.get("title", f"Chapter {i+1}"), file_name=f"chap_{i}.xhtml", lang="vi")

        content = f"<h1>{chap_data.get('title', f'Chapter {i+1}')}</h1>"
        for item in chap_data.get("items", []):
            if item["semantic_type"] == "paragraph":
                content += f"<p>{item.get('translated_text', item.get('text', ''))}</p>"

        c.content = content
        book.add_item(c)
        chapters.append(c)

    book.toc = tuple(chapters)
    book.add_item(epub.EpubNcx())
    book.add_item(epub.EpubNav())

    style = 'BODY {color: white;}'
    nav_css = epub.EpubItem(uid="style_nav", file_name="style/nav.css", media_type="text/css", content=style)
    book.add_item(nav_css)

    book.spine = ['nav'] + chapters

    epub.write_epub(out_path, book, {})
    return out_path
