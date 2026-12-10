"""Endpoints d'analyse : cohérence de projet et contenu de chapitre.

La logique est dans ``services/analysis_service.py``.
"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..database import get_db
from ..schemas import (
    ChapterAnalysisRequest,
    ChapterAnalysisResponse,
    ConsistencyAnalysisRequest,
    ConsistencyAnalysisResponse,
)
from ..services import analysis_service

router = APIRouter(
    tags=["analysis"],
    responses={500: {"description": "Internal Server Error"}},
)


@router.post("/analyze/consistency", response_model=ConsistencyAnalysisResponse)
async def analyze_project_consistency(
    request: ConsistencyAnalysisRequest, db: Session = Depends(get_db)
):
    """Analyse la cohérence d'un projet (entités nommées, etc.)."""
    return analysis_service.analyze_project_consistency(db, request.project_id)


@router.post("/chapters/{chapter_id}/analyze-content", response_model=ChapterAnalysisResponse)
async def analyze_chapter_content(
    chapter_id: int,
    request: ChapterAnalysisRequest,
    db: Session = Depends(get_db),
):
    """Analyse un chapitre et propose des corrections via IA."""
    return await analysis_service.analyze_chapter_content(
        db, chapter_id, request.provider, request.model
    )
