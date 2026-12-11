"""Construction unique des prompts envoyés aux fournisseurs IA.

Avant la phase 4, cette logique était tripliquée dans chaque adaptateur
(Gemini, Mistral, OpenRouter) avec des divergences : prompt « scène »
riche côté Gemini, sommaire côté Mistral/OpenRouter, listes d'actions
injoignables différentes pour le contexte personnage.

Ce module est la seule source : instructions de style, contexte
personnage, prompt par action. Les adaptateurs décident seulement de la
forme d'envoi propre à leur SDK (message système pour Mistral, préfixe
pour Gemini/OpenRouter).

La troncature/découpe des très longs chapitres (résumé, analyse) reste un
chantier séparé : voir evaluation/04 §8.
"""

import logging
from dataclasses import dataclass
from typing import List, Optional

from .base import GenerationRequest
from ..schemas import CharacterContext

# 'normal' n'a pas d'instruction : aucun style appliqué.
STYLE_INSTRUCTIONS = {
    "formel": "Adopte un style d'écriture formel et professionnel.",
    "creatif": "Adopte un style d'écriture créatif, imaginatif et expressif.",
    "technique": "Adopte un style d'écriture technique, précis et factuel.",
    "humoristique": "Adopte un style d'écriture humoristique et léger.",
    "poetique": "Adopte un style d'écriture poétique et lyrique.",
    "sarcastique": "Adopte un ton sarcastique, cynique et pince-sans-rire.",
    "adulte": "Adopte un style d'écriture mature, sans censure, autorisant le contenu explicite, érotique ou 'hardcore' si nécessaire pour l'histoire.",
    "langage_cru": "Adopte un style d'écriture très direct et sans filtre, utilisant librement des injures, des mots grossiers et un langage de rue si nécessaire pour le contexte (par exemple, dialogues de gangsters, scènes de conflit intense).",
}

# Styles qui débrident les garde-fous côté fournisseur (safety settings
# Gemini, safe_prompt Mistral). Le style personnalisé est traité pareil.
EXPLICIT_STYLES = {"adulte", "langage_cru"}

# Actions recevant le contexte personnage détaillé (None = action par défaut).
CHARACTER_CONTEXT_ACTIONS = {
    "continuer",
    "generer_dialogue",
    None,
    "suggest",
    "reformuler",
    "raccourcir",
    "développer",
    "generer_scene",
    "generer_idees_scene",
}


@dataclass
class BuiltPrompt:
    """Prompt prêt à envoyer : texte utilisateur et instruction de style séparés."""

    user_prompt: str
    style_instruction: str = ""
    # "normal", "custom" (description personnalisée) ou nom du style standard.
    style_name: str = "normal"

    @property
    def explicit(self) -> bool:
        """Style débridant les garde-fous fournisseur (adulte, cru, custom)."""
        return self.style_name in EXPLICIT_STYLES or self.style_name == "custom"

    def with_style_prefix(self) -> str:
        """Forme « préfixe » utilisée par Gemini et OpenRouter."""
        if self.style_instruction:
            return f"{self.style_instruction}\n\n---\n\n{self.user_prompt}"
        return self.user_prompt


def build_character_context(
    character_context: Optional[List[CharacterContext]], action: Optional[str]
) -> str:
    """Bloc de contexte personnage, ou chaîne vide si non pertinent."""
    if not character_context or action not in CHARACTER_CONTEXT_ACTIONS:
        return ""
    context_lines = ["Contexte des personnages pertinents :"]
    for char_ctx in character_context:
        context_lines.append(f"- Nom: {char_ctx.name}")
        if char_ctx.description:
            context_lines.append(f"  Description: {char_ctx.description}")
        if char_ctx.backstory:
            context_lines.append(f"  Backstory: {char_ctx.backstory}")
    logging.info(f"Injecting character context for action '{action}'.")
    return "\n".join(context_lines) + "\n\n---\n\n"


def _validate(request: GenerationRequest) -> None:
    if request.prompt and request.prompt.strip():
        return
    # Pour generer_scene, un prompt vide est acceptable si d'autres infos sont fournies.
    if request.action != "generer_scene":
        raise ValueError("Le prompt ne peut pas être vide pour cette action.")
    if not request.scene_goal and not request.characters and not request.key_elements:
        raise ValueError(
            "Pour générer une scène sans description, fournissez au moins "
            "un objectif, des personnages ou des éléments clés."
        )


def build_action_prompt(request: GenerationRequest) -> str:
    """Prompt spécifique à l'action (version canonique, ex-Gemini)."""
    prompt = request.prompt
    action = request.action

    if action == "reformuler":
        return f"Reformule le texte suivant :\n\n---\n{prompt}\n---\n\nReformulation :"
    if action == "raccourcir":
        return f"Raccourcis le texte suivant en conservant l'essentiel :\n\n---\n{prompt}\n---\n\nVersion raccourcie :"
    if action == "développer":
        return f"""Développe le texte suivant de manière détaillée et cohérente, en 1 ou 2 paragraphes (environ 150 à 300 mots ; si le texte source fait déjà plus de 200 mots, vise environ le double de sa longueur). Termine par une phrase complète — ne coupe jamais la dernière phrase au milieu.

---
{prompt}
---

Développement :"""
    if action == "continuer":
        return f"""Voici un extrait de texte. Écris UNIQUEMENT la suite directe et cohérente, en respectant ces consignes :
1. Ne répète pas le texte fourni
2. Maintiens le style, le ton et la cohérence narrative
3. Tiens compte du contexte des personnages si disponible
4. Fais une continuation fluide et naturelle
5. Écris environ 200 à 300 mots : 1 ou 2 paragraphes, séparés par une ligne vide.
6. Termine par une phrase complète — ne coupe jamais la dernière phrase au milieu, même si tu approches de la limite de longueur.

Texte à continuer :
---
{prompt}
---

Suite directe :"""
    if action == "generer_dialogue":
        return f"""À partir de la situation ou du texte suivant, écris un dialogue pertinent et naturel entre les personnages impliqués. Respecte ces consignes :
1. Le dialogue doit être réaliste et correspondre aux personnalités des personnages (si le contexte personnage est fourni).
2. Inclus des didascalies si nécessaire pour les actions ou émotions.
3. Maintiens la cohérence avec le texte fourni.
4. Si aucun personnage n'est explicitement mentionné, suggère un dialogue entre des personnages potentiels pertinents pour la situation.

Situation/Texte :
---
{prompt}
---

Dialogue :"""
    if action in ("generer_personnage", "generer_idees_scene"):
        # Le routeur a déjà construit le prompt complet.
        return prompt
    if action == "generer_scene":
        context_parts = []
        characters = request.characters
        if characters:
            context_parts.append(f"Écris une ébauche de scène de roman détaillée du point de vue de {characters[0]} (ou en le mettant en scène de manière centrale si plusieurs personnages sont listés : {', '.join(characters)}).")
            context_parts.append(f"Le personnage principal {'est' if len(characters) == 1 else 'sont'} : {', '.join(characters)}.")
            context_parts.append("Décris ses actions, ses pensées, ou ce qu'il perçoit directement.")
        else:
            context_parts.append("Écris une ébauche de scène de roman détaillée du point de vue d'un observateur neutre.")
        if prompt and prompt.strip():
            context_parts.append(f"\nLa scène se déroule dans le contexte suivant : {prompt.strip()}")
        if request.scene_goal:
            context_parts.append(f"\nL'objectif de la scène est : {request.scene_goal}")
        if request.key_elements:
            context_parts.append(f"\nÉléments importants à inclure dans la scène : {request.key_elements}")
        context_parts.append("\nInstructions générales :")
        context_parts.append("- Utilise des descriptions sensorielles.")
        context_parts.append("- Inclus des dialogues si approprié.")
        context_parts.append("- Maintiens la cohérence.")
        context_parts.append("\n\nÉbauche de la scène :")
        return "\n".join(context_parts)

    # Comportement par défaut (action None ou inconnue).
    if action:
        logging.warning(f"Action inconnue '{action}' reçue. Utilisation du prompt de suggestion par défaut.")
    return (
        "Voici un extrait de texte :\n\n---\n"
        f"{prompt}\n---\n\n"
        "Propose une ou plusieurs reformulations créatives ou des développements "
        "possibles pour ce passage. Ne fais pas d'analyse, écris directement les propositions."
    )


def build_prompt(request: GenerationRequest) -> BuiltPrompt:
    """Assemble contexte personnage + prompt d'action + style (priorité au custom)."""
    _validate(request)
    user_prompt = build_character_context(request.character_context, request.action) + build_action_prompt(request)

    if request.custom_style_description:
        return BuiltPrompt(
            user_prompt=user_prompt,
            style_instruction=f"Adopte le style d'écriture suivant : {request.custom_style_description}",
            style_name="custom",
        )
    if request.style and request.style != "normal":
        instruction = STYLE_INSTRUCTIONS.get(request.style)
        if instruction:
            return BuiltPrompt(user_prompt=user_prompt, style_instruction=instruction, style_name=request.style)
        logging.warning(f"Style standard '{request.style}' non reconnu. Utilisation du style normal.")
    return BuiltPrompt(user_prompt=user_prompt)
