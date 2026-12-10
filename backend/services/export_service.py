"""Génération des exports DOCX / PDF / TXT / EPUB.

Les routeurs de ``routers/export.py`` ne font plus que déclarer les endpoints
et renvoyer les fichiers produits ici.
"""

import html2text
import logging
import os
import tempfile
from io import StringIO
from typing import List, Tuple

import docx
import traceback
from ebooklib import epub
from fastapi import HTTPException, status
from sqlalchemy.orm import Session, joinedload
from xhtml2pdf import pisa

from .. import models

logger = logging.getLogger(__name__)


# --- Helpers communs -------------------------------------------------------

def convert_html_to_plain_text(html_content: str) -> str:
    """Convertit du HTML en texte simple lisible."""
    converter = html2text.HTML2Text(bodywidth=0)
    converter.ignore_links = True
    converter.ignore_images = True
    converter.ignore_emphasis = False
    return converter.handle(html_content or "")


def remove_file(path: str) -> None:
    """Supprime un fichier temporaire sans faire échouer la requête."""
    try:
        os.remove(path)
        logger.debug("Temporary file %s removed.", path)
    except OSError as exc:
        if exc.errno != 2:  # 2 = fichier déjà absent
            logger.warning("Error removing temporary file %s: %s", path, exc)


def create_safe_filename(base_title: str, extension: str) -> str:
    """Génère un nom de fichier sûr à partir d'un titre."""
    safe_base = "".join(c if c.isalnum() or c in ("_", "-") else "_" for c in base_title)
    safe_base = safe_base[:100]
    if not safe_base.strip("_"):
        safe_base = f"export_{extension}"
    return f"{safe_base}.{extension}"


def get_chapter_or_404(db: Session, chapter_id: int) -> models.Chapter:
    chapter = db.query(models.Chapter).filter(models.Chapter.id == chapter_id).first()
    if not chapter:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Chapter with id {chapter_id} not found",
        )
    return chapter


def get_project_with_chapters_or_404(db: Session, project_id: int) -> models.Project:
    project = (
        db.query(models.Project)
        .options(joinedload(models.Project.chapters))
        .filter(models.Project.id == project_id)
        .first()
    )
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Project with id {project_id} not found",
        )
    project.chapters.sort(key=lambda c: (c.order, c.id))
    return project


def _chapter_title(chapter: models.Chapter) -> str:
    return chapter.title or f"Chapitre {chapter.id}"


def _project_title(project: models.Project) -> str:
    return project.title or f"Projet {project.id}"


def _new_temp_path(suffix: str) -> str:
    fd, path = tempfile.mkstemp(suffix=suffix)
    os.close(fd)
    return path


def _pdf_bytes_from_html(styled_html: str) -> bytes:
    """Rend du HTML en PDF et renvoie les octets (aucun fichier intermédiaire)."""
    from io import BytesIO

    buffer = BytesIO()
    pisa_status = pisa.CreatePDF(StringIO(styled_html), dest=buffer, encoding="utf-8")
    if pisa_status.err:
        raise RuntimeError(f"PDF generation error code: {pisa_status.err}")
    return buffer.getvalue()


def _write_temp(data: bytes, suffix: str) -> str:
    path = _new_temp_path(suffix)
    with open(path, "wb") as handle:
        handle.write(data)
    return path


# --- Chapitre : DOCX / PDF / TXT / EPUB ------------------------------------

def build_chapter_docx(chapter: models.Chapter) -> str:
    title = _chapter_title(chapter)
    document = docx.Document()
    document.add_heading(title, level=1)
    document.add_paragraph(convert_html_to_plain_text(chapter.content))

    path = None
    try:
        path = _new_temp_path(".docx")
        document.save(path)
        return path
    except Exception as exc:
        if path:
            remove_file(path)
        logger.error("Error generating DOCX for chapter %s: %s", chapter.id, exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate DOCX file. Error: {exc}",
        )


def build_chapter_pdf(chapter: models.Chapter) -> str:
    title = _chapter_title(chapter)
    styled_html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <title>{title}</title>
        <style>
            @page {{ margin: 1in; }}
            body {{ font-family: sans-serif; line-height: 1.5; }}
            h1, h2, h3, h4, h5, h6 {{ font-family: sans-serif; margin-top: 1.5em; margin-bottom: 0.5em; page-break-after: avoid; }}
            h1 {{ font-size: 24pt; text-align: center; margin-bottom: 1em; }}
            p {{ margin-bottom: 1em; text-align: justify; }}
            strong, b {{ font-weight: bold; }}
            em, i {{ font-style: italic; }}
        </style>
    </head>
    <body>
        <h1>{title}</h1>
        {chapter.content or ""}
    </body>
    </html>
    """
    try:
        return _write_temp(_pdf_bytes_from_html(styled_html), ".pdf")
    except Exception as exc:
        logger.error("Error generating PDF for chapter %s: %s", chapter.id, exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate PDF file. Error: {exc}",
        )


def build_chapter_txt(chapter: models.Chapter) -> Tuple[str, str]:
    """Renvoie (contenu texte, nom de fichier)."""
    title = _chapter_title(chapter)
    try:
        content = f"{title}\n\n{convert_html_to_plain_text(chapter.content)}"
        return content, create_safe_filename(title, "txt")
    except Exception as exc:
        logger.error("Error generating TXT for chapter %s: %s", chapter.id, exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate TXT file. Error: {exc}",
        )


def _chapter_epub_html(title: str, content: str, heading_level: int = 1) -> str:
    return f'''<?xml version='1.0' encoding='utf-8'?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" xml:lang="fr" lang="fr">
<head>
    <meta charset="utf-8"/>
    <title>{title}</title>
    <style type="text/css">
        body {{ font-family: sans-serif; line-height: 1.5; margin: 1em; }}
        h1, h2 {{ text-align: center; font-size: 1.5em; margin-bottom: 1em; page-break-before: always; }}
        p {{ margin-bottom: 0.5em; text-align: justify; }}
        strong {{ font-weight: bold; }}
        em {{ font-style: italic; }}
    </style>
</head>
<body>
    <h{heading_level}>{title}</h{heading_level}>
    {content}
</body>
</html>'''


def build_chapter_epub(chapter: models.Chapter) -> str:
    title = _chapter_title(chapter)
    try:
        book = epub.EpubBook()
        book.set_identifier(f"cyberplume-chapter-{chapter.id}-{tempfile.gettempprefix()}")
        book.set_title(title)
        book.set_language("fr")
        book.add_author("CyberPlume User")

        filename = f"chap_{chapter.id}.xhtml"
        item = epub.EpubHtml(title=title, file_name=filename, lang="fr")
        item.content = _chapter_epub_html(title, chapter.content or "").encode("utf-8")
        book.add_item(item)

        book.toc = (epub.Link(filename, title, f"chap-{chapter.id}"),)
        book.spine = ["nav", item]
        book.add_item(epub.EpubNcx())
        book.add_item(epub.EpubNav())

        path = _new_temp_path(".epub")
        epub.write_epub(path, book, {})
        return path
    except Exception as exc:
        logger.error("Error generating EPUB for chapter %s: %s", chapter.id, exc)
        logger.debug("EPUB traceback:\n%s", traceback.format_exc())
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate EPUB file. Error: {exc}",
        )


# --- Projet : DOCX / PDF / TXT / EPUB --------------------------------------

def build_project_docx(project: models.Project) -> str:
    title = _project_title(project)
    document = docx.Document()
    document.add_heading(title, level=0)

    for chapter in project.chapters:
        document.add_heading(_chapter_title(chapter), level=1)
        document.add_paragraph(convert_html_to_plain_text(chapter.content))
        document.add_page_break()

    path = None
    try:
        path = _new_temp_path(".docx")
        document.save(path)
        return path
    except Exception as exc:
        if path:
            remove_file(path)
        logger.error("Error generating DOCX for project %s: %s", project.id, exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate project DOCX file. Error: {exc}",
        )


def build_project_pdf(project: models.Project) -> str:
    title = _project_title(project)
    combined_html = ""
    for chapter in project.chapters:
        combined_html += f"<h2>{_chapter_title(chapter)}</h2>\n"
        combined_html += (chapter.content or "<p><i>(Contenu vide)</i></p>") + "\n<hr />\n"

    styled_html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <title>{title}</title>
        <style>
            @page {{ margin: 1in; }}
            body {{ font-family: sans-serif; line-height: 1.5; }}
            h1 {{ font-size: 24pt; text-align: center; margin-bottom: 1.5em; page-break-after: avoid; }}
            h2 {{ font-size: 18pt; margin-top: 2em; margin-bottom: 1em; page-break-before: always; page-break-after: avoid; }}
            p {{ margin-bottom: 1em; text-align: justify; }}
            strong, b {{ font-weight: bold; }}
            em, i {{ font-style: italic; }}
            hr {{ page-break-after: always; border: 0; }}
        </style>
    </head>
    <body>
        <h1>{title}</h1>
        {combined_html}
    </body>
    </html>
    """
    try:
        return _write_temp(_pdf_bytes_from_html(styled_html), ".pdf")
    except Exception as exc:
        logger.error("Error generating PDF for project %s: %s", project.id, exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate project PDF file. Error: {exc}",
        )


def build_project_txt(project: models.Project) -> Tuple[str, str]:
    title = _project_title(project)
    try:
        full_text = f"{title}\n\n" + ("=" * len(title)) + "\n\n"
        for chapter in project.chapters:
            chapter_title = _chapter_title(chapter)
            full_text += f"{chapter_title}\n"
            full_text += ("-" * len(chapter_title)) + "\n"
            full_text += f"{convert_html_to_plain_text(chapter.content)}\n\n"
        return full_text, create_safe_filename(title, "txt")
    except Exception as exc:
        logger.error("Error generating TXT for project %s: %s", project.id, exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate project TXT file. Error: {exc}",
        )


def _project_epub_items(title: str, chapters: List[models.Chapter]) -> List[epub.EpubHtml]:
    title_page = epub.EpubHtml(title=title, file_name="title.xhtml", lang="fr")
    title_page.content = (
        f'''<?xml version='1.0' encoding='utf-8'?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xml:lang="fr" lang="fr">
<head><title>{title}</title></head>
<body><h1>{title}</h1></body>
</html>'''
    ).encode("utf-8")

    items = [title_page]
    for chapter in chapters:
        chapter_title = _chapter_title(chapter)
        item = epub.EpubHtml(
            title=chapter_title, file_name=f"chap_{chapter.id}.xhtml", lang="fr"
        )
        item.content = _chapter_epub_html(
            chapter_title, chapter.content or "<p><i>(Contenu vide)</i></p>", heading_level=2
        ).encode("utf-8")
        items.append(item)
    return items


def build_project_epub(project: models.Project) -> str:
    title = _project_title(project)
    try:
        book = epub.EpubBook()
        book.set_identifier(f"cyberplume-project-{project.id}-{tempfile.gettempprefix()}")
        book.set_title(title)
        book.set_language("fr")
        book.add_author("CyberPlume User")

        items = _project_epub_items(title, project.chapters)
        for item in items:
            book.add_item(item)

        book.toc = [
            epub.Link(item.file_name, item.title, item.file_name.split(".")[0])
            for item in items
        ]
        book.spine = ["nav"] + items
        book.add_item(epub.EpubNcx())
        book.add_item(epub.EpubNav())

        path = _new_temp_path(".epub")
        epub.write_epub(path, book, {})
        return path
    except Exception as exc:
        logger.error("Error generating EPUB for project %s: %s", project.id, exc)
        logger.debug("EPUB traceback:\n%s", traceback.format_exc())
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate project EPUB file. Error: {exc}",
        )
