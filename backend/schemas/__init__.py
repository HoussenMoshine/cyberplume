"""Schémas Pydantic : validation des entrées et sérialisation des réponses.

Les modèles SQLAlchemy vivent dans ``backend/models``. Ce module ne contient
que des schémas, sans accès à la base.
"""

from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field


class _ORMBase(BaseModel):
    """Base commune : lecture directe depuis les objets SQLAlchemy."""

    model_config = ConfigDict(from_attributes=True)


# --- Projets ---------------------------------------------------------------

class ProjectCreate(BaseModel):
    title: str
    description: Optional[str] = None


class ProjectUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None


# --- Chapitres -------------------------------------------------------------

class ChapterBase(BaseModel):
    title: str
    content: Optional[str] = None
    pov_character_id: Optional[int] = None
    order: Optional[int] = None
    summary: Optional[str] = None


class ChapterCreate(ChapterBase):
    project_id: int


class ChapterCreateNoProjectId(ChapterBase):
    pass


class ChapterUpdate(BaseModel):
    title: Optional[str] = None
    content: Optional[str] = None
    pov_character_id: Optional[int] = None
    order: Optional[int] = None
    summary: Optional[str] = None


# --- Scènes ----------------------------------------------------------------

class SceneBase(BaseModel):
    title: str
    content: Optional[str] = None
    order: Optional[int] = None


class SceneCreate(SceneBase):
    pass


class SceneUpdate(BaseModel):
    title: Optional[str] = None
    content: Optional[str] = None
    order: Optional[int] = None


# --- Personnages -----------------------------------------------------------

class CharacterBase(BaseModel):
    name: str
    description: Optional[str] = None
    backstory: Optional[str] = None


class CharacterCreate(CharacterBase):
    pass


class CharacterUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    backstory: Optional[str] = None


# --- Lectures (relations croisées) ----------------------------------------
# CharacterRead <-> SceneRead : les références sont résolues par model_rebuild()
# en fin de module, sans le bricolage `model_fields.update` d'avant.

class CharacterRead(CharacterBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    scenes: List["SceneRead"] = []


class SceneRead(SceneBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    chapter_id: int
    characters: List[CharacterRead] = []


class ChapterReadBasic(_ORMBase):
    id: int
    title: str
    project_id: int
    order: int
    summary: Optional[str] = None
    scenes: List[SceneRead] = []


class ChapterRead(_ORMBase):
    id: int
    title: str
    content: Optional[str] = None
    project_id: int
    pov_character_id: Optional[int] = None
    order: int
    summary: Optional[str] = None
    scenes: List[SceneRead] = []


class ProjectRead(_ORMBase):
    id: int
    title: str
    description: Optional[str] = None
    chapters: List[ChapterReadBasic] = []


# --- Clés API --------------------------------------------------------------

class ApiKeyBase(BaseModel):
    provider_name: str = Field(..., description="Nom du fournisseur (ex: gemini, mistral, openrouter)")


class ApiKeyCreate(ApiKeyBase):
    api_key: str = Field(..., description="Clé API en clair")


class ApiKeyUpdate(BaseModel):
    api_key: str = Field(..., description="Nouvelle clé API en clair")


class ApiKeyRead(ApiKeyBase):
    id: int
    has_key_set: bool = Field(..., description="Indique si une clé est configurée pour ce fournisseur")


# --- Fournisseurs personnalisés (OpenAI-compatibles) -----------------------
# L'identifiant (provider_id) est le slug utilisé par les sélecteurs IA :
# il doit donc être unique et ne pas entrer en collision avec un
# fournisseur natif (gemini, mistral, openrouter). La clé n'est jamais
# renvoyée en lecture : seul ``has_key_set`` est exposé.

class CustomProviderCreate(BaseModel):
    provider_id: str = Field(..., description="Identifiant technique, ex: ollama, deepseek, mon-gateway")
    display_name: str = Field(..., description="Nom affiché, ex: Ollama (local)")
    base_url: str = Field(..., description="URL de base, ex: https://api.deepseek.com/v1 ou http://127.0.0.1:11434/v1")
    api_key: Optional[str] = Field(None, description="Clé API en clair ; vide/absent = aucune clé (serveur local)")
    default_model: Optional[str] = Field(None, description="Modèle par défaut si l'interface n'en sélectionne aucun")
    requires_api_key: bool = Field(True, description="Faux pour un serveur local sans clé")


class CustomProviderUpdate(BaseModel):
    display_name: Optional[str] = None
    base_url: Optional[str] = None
    # None ou chaîne vide = conserver la clé actuelle. Pour retirer la
    # clé d'un fournisseur existant, supprimer puis recréer le fournisseur.
    api_key: Optional[str] = None
    default_model: Optional[str] = None
    requires_api_key: Optional[bool] = None


class CustomProviderRead(BaseModel):
    id: int
    provider_id: str
    display_name: str
    base_url: str
    default_model: Optional[str] = None
    requires_api_key: bool = True
    has_key_set: bool = Field(..., description="Indique si une clé est configurée")
    is_custom: bool = True
    kind: str = "openai-compatible"


class ProviderCatalogEntry(BaseModel):
    """Un fournisseur sélectionnable, natif ou personnalisé (GET /providers)."""

    value: str = Field(..., description="Identifiant utilisé comme provider dans les appels IA")
    title: str
    description: str = ""
    kind: str = Field(..., description="'native' ou 'openai-compatible'")
    base_url: str = ""
    has_key_set: bool = False
    requires_api_key: bool = True
    configured: bool = Field(..., description="Utilisable tel quel : clé présente, ou aucune clé requise")
    default_model: Optional[str] = None
    is_custom: bool = False


# --- Génération de personnage ---------------------------------------------

class CharacterGenerateRequest(BaseModel):
    provider: str
    model: Optional[str] = None
    style: Optional[str] = None
    prompt_details: Optional[str] = None
    ethnicity: Optional[str] = None
    gender: Optional[str] = None
    approx_age: Optional[str] = None
    nationality: Optional[str] = None
    job: Optional[str] = None
    clothing: Optional[str] = None


class CharacterGenerateResponse(BaseModel):
    name: str
    description: Optional[str] = None
    backstory: Optional[str] = None
    raw_response: str


# --- Génération de scène ---------------------------------------------------

class SceneGenerateRequest(BaseModel):
    provider: str
    model: Optional[str] = None
    style: Optional[str] = None
    prompt_details: Optional[str] = None
    chapter_context: Optional[str] = None


class SceneGenerateResponse(BaseModel):
    generated_text: str
    raw_response: str


class SummaryGenerateRequest(BaseModel):
    provider: str
    model: Optional[str] = None


# --- Idées de scènes -------------------------------------------------------

class SceneIdeaRequest(BaseModel):
    ai_provider: str = Field(..., description="Fournisseur IA à utiliser (ex: gemini, mistral)")
    model: Optional[str] = Field(None, description="Modèle IA spécifique à utiliser")
    genre: str = Field(..., description="Genre de l'histoire")
    main_theme: str = Field(..., description="Thème principal de l'histoire ou de la scène")
    key_elements: List[str] = Field(default_factory=list, description="Éléments clés à inclure dans les idées de scènes")
    writing_style: Optional[str] = Field(None, description="Style d'écriture souhaité pour les idées")
    tone: Optional[str] = Field(None, description="Ton souhaité pour les idées de scènes")
    number_of_ideas: int = Field(default=3, ge=1, le=10, description="Nombre de scènes complètes à écrire")
    story_context: Optional[str] = Field(None, description="Contexte général de l'histoire pour aider à la génération")
    scene_type: Optional[str] = Field(None, description="Type de scène souhaité (action, dialogue, introspection…)")
    involved_characters: List[str] = Field(default_factory=list, description="Personnages à mettre en scène")
    temperature: Optional[float] = Field(default=0.7, ge=0.0, le=1.0, description="Température pour la génération IA")


class SceneIdeaResponse(BaseModel):
    ideas: List[str] = Field(..., description="Liste des idées de scènes générées")


# --- Suppression / réordonnancement ---------------------------------------

class DeleteBatchSchema(BaseModel):
    ids: List[int]


class ReorderItemsSchema(BaseModel):
    ordered_ids: List[int]


# --- Analyse de style ------------------------------------------------------

class StyleAnalysisRequest(BaseModel):
    text_to_analyze: str


class StyleAnalysisResponse(BaseModel):
    analysis_id: str
    raw_response: Optional[str] = None


# --- Génération de texte ---------------------------------------------------

class CharacterContext(BaseModel):
    name: str
    description: Optional[str] = None
    # Lu par prompt_builder ; son absence dans ce schéma (jusqu'à la phase 4)
    # faisait planter toute génération avec contexte personnage.
    backstory: Optional[str] = None


class GenerationRequest(BaseModel):
    provider: str
    model: Optional[str] = None
    style: Optional[str] = None
    prompt: str
    action: str
    current_text: Optional[str] = None
    custom_style_description: Optional[str] = None
    character_context: Optional[List[CharacterContext]] = None
    scene_goal: Optional[str] = None
    characters: Optional[List[str]] = None
    key_elements: Optional[str] = None
    plot_context: Optional[str] = None
    previous_summary: Optional[str] = None


class GenerationResponse(BaseModel):
    generated_text: str
    raw_response: Optional[str] = None


# --- Analyses de cohérence et de chapitre ----------------------------------

class EntityInfo(BaseModel):
    text: str
    label: str
    count: int


class ConsistencyAnalysisRequest(BaseModel):
    project_id: int = Field(..., description="ID du projet à analyser")


class ChapterAnalysisRequest(BaseModel):
    provider: str = Field(..., description="Fournisseur IA à utiliser (ex: 'gemini', 'mistral')")
    model: Optional[str] = Field(None, description="Modèle spécifique à utiliser (si non fourni, utilise le défaut du fournisseur)")


class ConsistencyAnalysisResponse(BaseModel):
    project_id: int
    total_chapters: int
    total_words: int
    entities: List[EntityInfo] = []
    warnings: List[str] = []


class Suggestion(BaseModel):
    original_text: str
    suggested_text: str
    start_index: int
    end_index: int
    comment: Optional[str] = None


class ChapterAnalysisStats(BaseModel):
    word_count: int


class ChapterAnalysisResponse(BaseModel):
    chapter_id: int
    stats: ChapterAnalysisStats
    suggestions: List[Suggestion] = []
    raw_response: Optional[str] = None


# Résolution des références croisées, une fois toutes les classes définies.
CharacterRead.model_rebuild()
SceneRead.model_rebuild()
ChapterReadBasic.model_rebuild()
ChapterRead.model_rebuild()
ProjectRead.model_rebuild()
