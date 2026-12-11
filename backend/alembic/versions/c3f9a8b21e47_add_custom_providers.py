"""add custom_providers table

Revision ID: c3f9a8b21e47
Revises: 7c1d9f2a4b10
Create Date: 2026-12-10

Fournisseurs IA personnalisés (OpenAI-compatibles) saisis depuis
l'interface : identifiant, nom affiché, URL de base, clé chiffrée
éventuelle, modèle par défaut éventuel.
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "c3f9a8b21e47"
down_revision: Union[str, None] = "7c1d9f2a4b10"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Garde-fou : create_tables() (create_all) a pu déjà créer la table
    # au démarrage sur une base existante.
    bind = op.get_bind()
    if "custom_providers" in sa.inspect(bind).get_table_names():
        return
    op.create_table(
        "custom_providers",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("provider_id", sa.String(), nullable=False),
        sa.Column("display_name", sa.String(), nullable=False),
        sa.Column("base_url", sa.String(), nullable=False),
        sa.Column("encrypted_api_key", sa.String(), nullable=True),
        sa.Column("default_model", sa.String(), nullable=True),
        sa.Column(
            "requires_api_key", sa.Boolean(), nullable=False, server_default=sa.true()
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_custom_providers_id"), "custom_providers", ["id"], unique=False
    )
    op.create_index(
        op.f("ix_custom_providers_provider_id"),
        "custom_providers",
        ["provider_id"],
        unique=True,
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_custom_providers_provider_id"), table_name="custom_providers")
    op.drop_index(op.f("ix_custom_providers_id"), table_name="custom_providers")
    op.drop_table("custom_providers")
