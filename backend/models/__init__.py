"""Modèles SQLAlchemy : persistance uniquement.

Les schémas Pydantic (validation, sérialisation) vivent dans
``backend/schemas``. Aucune classe Pydantic ne doit être définie ici.
"""

from sqlalchemy import Boolean, Column, Integer, String, Text, ForeignKey, Table
from sqlalchemy.orm import relationship

from ..database import Base

# Table d'association unique pour la relation Many-to-Many Scene <-> Character.
# L'ancienne table `scene_characters` est supprimée par la migration Alembic.
scene_character_association = Table(
    "scene_character_association",
    Base.metadata,
    Column("scene_id", Integer, ForeignKey("scenes.id"), primary_key=True),
    Column("character_id", Integer, ForeignKey("characters.id"), primary_key=True),
)


class Project(Base):
    __tablename__ = "projects"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, index=True, nullable=False)
    description = Column(Text, nullable=True)

    chapters = relationship(
        "Chapter",
        back_populates="project",
        cascade="all, delete-orphan",
        order_by="Chapter.order",
    )


class Chapter(Base):
    __tablename__ = "chapters"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, index=True, nullable=False)
    content = Column(Text, nullable=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    pov_character_id = Column(Integer, ForeignKey("characters.id"), nullable=True)
    order = Column(Integer, default=0, nullable=False)
    summary = Column(Text, nullable=True)

    project = relationship("Project", back_populates="chapters")
    pov_character = relationship("Character", foreign_keys=[pov_character_id])
    scenes = relationship(
        "Scene",
        back_populates="chapter",
        cascade="all, delete-orphan",
        order_by="Scene.order",
    )


class Scene(Base):
    __tablename__ = "scenes"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, index=True, nullable=False)
    content = Column(Text, nullable=True)
    order = Column(Integer, default=0, nullable=False)
    chapter_id = Column(Integer, ForeignKey("chapters.id"), nullable=False)

    chapter = relationship("Chapter", back_populates="scenes")
    characters = relationship(
        "Character",
        secondary=scene_character_association,
        back_populates="scenes",
    )


class Character(Base):
    __tablename__ = "characters"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True, nullable=False)
    description = Column(Text, nullable=True)
    backstory = Column(Text, nullable=True)

    scenes = relationship(
        "Scene",
        secondary=scene_character_association,
        back_populates="characters",
    )


class ApiKey(Base):
    __tablename__ = "api_keys"

    id = Column(Integer, primary_key=True, index=True)
    provider_name = Column(String, unique=True, index=True, nullable=False)
    encrypted_api_key = Column(String, nullable=False)


class CustomProvider(Base):
    """Fournisseur IA personnalisé saisi par l'utilisateur (interface).

    Un seul protocole est supporté pour l'instant : OpenAI-compatible
    (``GET /models`` + ``POST /chat/completions``). La clé est chiffrée
    comme celles de ``api_keys`` et peut être absente pour un serveur
    local (Ollama, LM Studio...) : ``requires_api_key`` distingue alors
    « clé manquante » de « pas de clé nécessaire ».
    """

    __tablename__ = "custom_providers"

    id = Column(Integer, primary_key=True, index=True)
    # Identifiant technique (slug) utilisé partout où les routeurs
    # attendent un nom de fournisseur, ex: "ollama", "mon-gateway".
    provider_id = Column(String, unique=True, index=True, nullable=False)
    display_name = Column(String, nullable=False)
    base_url = Column(String, nullable=False)
    encrypted_api_key = Column(String, nullable=True)
    default_model = Column(String, nullable=True)
    requires_api_key = Column(Boolean, nullable=False, default=True)


__all__ = [
    "ApiKey",
    "Chapter",
    "Character",
    "CustomProvider",
    "Project",
    "Scene",
    "scene_character_association",
]
