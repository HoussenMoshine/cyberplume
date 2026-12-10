# backend/routers/export.py

"""Endpoints d'export DOCX / PDF / TXT / EPUB.

La génération des fichiers est dans ``services/export_service.py``.
"""

from fastapi import APIRouter, BackgroundTasks, Depends
from fastapi.responses import FileResponse, PlainTextResponse
from sqlalchemy.orm import Session

from ..database import get_db
from ..services import export_service

router = APIRouter(
    tags=["Export"],
    responses={404: {"description": "Not found"}},
)

DOCX_MEDIA_TYPE = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
PDF_MEDIA_TYPE = "application/pdf"
EPUB_MEDIA_TYPE = "application/epub+zip"


def _file_response(
    path: str,
    filename: str,
    media_type: str,
    background_tasks: BackgroundTasks,
) -> FileResponse:
    background_tasks.add_task(export_service.remove_file, path)
    return FileResponse(
        path=path,
        media_type=media_type,
        filename=filename,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


# --- Chapitre --------------------------------------------------------------

@router.get("/chapters/{chapter_id}/export/docx", response_class=FileResponse)
async def export_chapter_docx(
    chapter_id: int, background_tasks: BackgroundTasks, db: Session = Depends(get_db)
):
    chapter = export_service.get_chapter_or_404(db, chapter_id)
    path = export_service.build_chapter_docx(chapter)
    filename = export_service.create_safe_filename(
        chapter.title or f"Chapitre_{chapter.id}", "docx"
    )
    return _file_response(path, filename, DOCX_MEDIA_TYPE, background_tasks)


@router.get("/chapters/{chapter_id}/export/pdf", response_class=FileResponse)
async def export_chapter_pdf(
    chapter_id: int, background_tasks: BackgroundTasks, db: Session = Depends(get_db)
):
    chapter = export_service.get_chapter_or_404(db, chapter_id)
    path = export_service.build_chapter_pdf(chapter)
    filename = export_service.create_safe_filename(
        chapter.title or f"Chapitre_{chapter.id}", "pdf"
    )
    return _file_response(path, filename, PDF_MEDIA_TYPE, background_tasks)


@router.get("/chapters/{chapter_id}/export/txt", response_class=PlainTextResponse)
async def export_chapter_txt(chapter_id: int, db: Session = Depends(get_db)):
    chapter = export_service.get_chapter_or_404(db, chapter_id)
    content, filename = export_service.build_chapter_txt(chapter)
    return PlainTextResponse(
        content=content,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        media_type="text/plain; charset=utf-8",
    )


@router.get("/chapters/{chapter_id}/export/epub", response_class=FileResponse)
async def export_chapter_epub(
    chapter_id: int, background_tasks: BackgroundTasks, db: Session = Depends(get_db)
):
    chapter = export_service.get_chapter_or_404(db, chapter_id)
    path = export_service.build_chapter_epub(chapter)
    filename = export_service.create_safe_filename(
        chapter.title or f"Chapitre_{chapter.id}", "epub"
    )
    return _file_response(path, filename, EPUB_MEDIA_TYPE, background_tasks)


# --- Projet ----------------------------------------------------------------

@router.get("/projects/{project_id}/export/docx", response_class=FileResponse)
async def export_project_docx(
    project_id: int, background_tasks: BackgroundTasks, db: Session = Depends(get_db)
):
    project = export_service.get_project_with_chapters_or_404(db, project_id)
    path = export_service.build_project_docx(project)
    filename = export_service.create_safe_filename(
        project.title or f"Projet_{project.id}", "docx"
    )
    return _file_response(path, filename, DOCX_MEDIA_TYPE, background_tasks)


@router.get("/projects/{project_id}/export/pdf", response_class=FileResponse)
async def export_project_pdf(
    project_id: int, background_tasks: BackgroundTasks, db: Session = Depends(get_db)
):
    project = export_service.get_project_with_chapters_or_404(db, project_id)
    path = export_service.build_project_pdf(project)
    filename = export_service.create_safe_filename(
        project.title or f"Projet_{project.id}", "pdf"
    )
    return _file_response(path, filename, PDF_MEDIA_TYPE, background_tasks)


@router.get("/projects/{project_id}/export/txt", response_class=PlainTextResponse)
async def export_project_txt(project_id: int, db: Session = Depends(get_db)):
    project = export_service.get_project_with_chapters_or_404(db, project_id)
    content, filename = export_service.build_project_txt(project)
    return PlainTextResponse(
        content=content,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        media_type="text/plain; charset=utf-8",
    )


@router.get("/projects/{project_id}/export/epub", response_class=FileResponse)
async def export_project_epub(
    project_id: int, background_tasks: BackgroundTasks, db: Session = Depends(get_db)
):
    project = export_service.get_project_with_chapters_or_404(db, project_id)
    path = export_service.build_project_epub(project)
    filename = export_service.create_safe_filename(
        project.title or f"Projet_{project.id}", "epub"
    )
    return _file_response(path, filename, EPUB_MEDIA_TYPE, background_tasks)
