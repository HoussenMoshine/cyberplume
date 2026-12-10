"""drop legacy scene_characters table

Revision ID: 7c1d9f2a4b10
Revises: afb96878a642
Create Date: 2026-11-28

L'application n'utilise plus qu'une seule table d'association,
`scene_character_association`. L'ancienne table `scene_characters`
(vestige d'un modèle précédent, vide) est supprimée si elle existe encore.
"""
from typing import Sequence, Union

from alembic import op


revision: str = "7c1d9f2a4b10"
down_revision: Union[str, None] = "afb96878a642"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # `IF EXISTS` : sur une base créée par la baseline, la table n'existe pas.
    op.execute("DROP TABLE IF EXISTS scene_characters")


def downgrade() -> None:
    # Table héritée et vide : aucune donnée à restaurer. On ne la recrée pas
    # pour éviter de réintroduire deux tables d'association concurrentes.
    pass
