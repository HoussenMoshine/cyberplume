import { ref, reactive, computed } from 'vue';
import { providersApi } from '@/api/providers.js';
import { config } from '@/config.js';
import { logger } from '@/utils/logger.js';

/**
 * Catalogue des fournisseurs IA sélectionnables : natifs (Gemini, Mistral,
 * OpenRouter) + personnalisés OpenAI-compatibles enregistrés depuis
 * l'onglet Configuration. Source unique pour tous les sélecteurs IA
 * (barre d'outils, génération de personnage, idées de scènes).
 *
 * État au niveau module : un seul catalogue partagé, rechargé après
 * l'ajout/la modification d'un fournisseur personnalisé.
 */
const FALLBACK_PROVIDERS = [
  { value: 'gemini', title: 'Google Gemini', description: 'Modèle avancé de Google' },
  { value: 'mistral', title: 'Mistral AI', description: 'Modèles open-source performants' },
  { value: 'openrouter', title: 'OpenRouter', description: 'Accès unifié à plusieurs modèles' },
];

/**
 * Raccourcis d'ajout d'un fournisseur personnalisé (inspirés du catalogue
 * OpenCode) : choisir le raccourci pré-remplit URL et identifiant ; il ne
 * reste que la clé à coller — ou rien, pour un serveur local.
 */
export const PROVIDER_PRESETS = [
  {
    presetId: 'openai', providerId: 'openai', displayName: 'OpenAI',
    baseUrl: 'https://api.openai.com/v1', requiresApiKey: true,
    hint: 'Clé API OpenAI (plateforme OpenAI).',
  },
  {
    presetId: 'deepseek', providerId: 'deepseek', displayName: 'DeepSeek',
    baseUrl: 'https://api.deepseek.com/v1', requiresApiKey: true,
    hint: 'Clé API DeepSeek.',
  },
  {
    presetId: 'groq', providerId: 'groq', displayName: 'Groq',
    baseUrl: 'https://api.groq.com/openai/v1', requiresApiKey: true,
    hint: 'Clé API Groq (console Groq). Inférence rapide.',
  },
  {
    presetId: 'together', providerId: 'together', displayName: 'Together AI',
    baseUrl: 'https://api.together.xyz/v1', requiresApiKey: true,
    hint: 'Clé API Together AI.',
  },
  {
    presetId: 'xai', providerId: 'xai', displayName: 'xAI (Grok)',
    baseUrl: 'https://api.xai.com/v1', requiresApiKey: true,
    hint: 'Clé API xAI.',
  },
  {
    presetId: 'ollama', providerId: 'ollama', displayName: 'Ollama (local)',
    baseUrl: 'http://127.0.0.1:11434/v1', requiresApiKey: false,
    hint: 'Serveur Ollama sur cette machine (ollama serve), aucun coût. Modèle à tirer avec : ollama pull <modèle>.',
  },
  {
    presetId: 'lmstudio', providerId: 'lmstudio', displayName: 'LM Studio (local)',
    baseUrl: 'http://127.0.0.1:1234/v1', requiresApiKey: false,
    hint: 'LM Studio démarré avec le serveur local activé, aucun coût.',
  },
  {
    presetId: 'vllm', providerId: 'vllm', displayName: 'vLLM (local)',
    baseUrl: 'http://127.0.0.1:8000/v1', requiresApiKey: false,
    hint: 'Serveur vLLM local (API OpenAI-compatible), aucun coût.',
  },
  {
    presetId: 'personnalise', providerId: '', displayName: '',
    baseUrl: '', requiresApiKey: true,
    hint: 'Tout fournisseur exposant une API compatible OpenAI (/v1/chat/completions) ou une gateway.',
  },
];

const catalog = ref([]);
const providerInfo = reactive(
  Object.fromEntries(
    FALLBACK_PROVIDERS.map((p) => [p.value, { title: p.title, description: p.description }])
  )
);
let catalogLoaded = false;
let catalogPromise = null;

function normalizeEntry(entry) {
  return {
    value: entry.value,
    title: entry.title || entry.value,
    description: entry.description || '',
    kind: entry.kind || 'native',
    baseUrl: entry.base_url || '',
    hasKeySet: !!entry.has_key_set,
    requiresApiKey: entry.requires_api_key !== false,
    configured: entry.configured !== false ? !!entry.configured : false,
    defaultModel: entry.default_model || null,
    isCustom: !!entry.is_custom,
  };
}

function fallbackCatalog() {
  return FALLBACK_PROVIDERS.map((p) => ({
    ...p,
    kind: 'native',
    baseUrl: '',
    hasKeySet: false,
    requiresApiKey: true,
    // Inconnu hors catalogue : on ne bloque pas le repli historique.
    configured: true,
    defaultModel: config.providers[p.value]?.defaultModel || null,
    isCustom: false,
  }));
}

function syncProviderInfo(entries) {
  for (const key of Object.keys(providerInfo)) {
    if (!entries.some((e) => e.value === key)) delete providerInfo[key];
  }
  for (const entry of entries) {
    providerInfo[entry.value] = { title: entry.title, description: entry.description };
  }
}

export function useProviders() {
  const providers = computed(() =>
    catalog.value.length > 0 ? catalog.value : fallbackCatalog()
  );

  async function fetchProviders(force = false) {
    if (catalogLoaded && !force) return providers.value;
    if (catalogPromise) return catalogPromise;
    catalogPromise = (async () => {
      try {
        const data = await providersApi.catalog();
        const entries = (Array.isArray(data) ? data : []).map(normalizeEntry);
        if (entries.length > 0) {
          catalog.value = entries;
          syncProviderInfo(entries);
          catalogLoaded = true;
        }
      } catch (error) {
        // Repli sur les natifs historiques : les sélecteurs restent utilisables.
        logger.log('useProviders: catalogue indisponible, repli natifs.', error?.message);
        catalog.value = [];
      } finally {
        catalogPromise = null;
      }
      return providers.value;
    })();
    return catalogPromise;
  }

  function getProvider(value) {
    return providers.value.find((p) => p.value === value) || null;
  }

  function providerTitle(value) {
    return providerInfo[value]?.title || getProvider(value)?.title || value;
  }

  function isConfigured(value) {
    const entry = getProvider(value);
    return entry ? entry.configured : false;
  }

  /** Premier fournisseur utilisable du catalogue, ou la valeur courante. */
  function firstConfiguredProvider(current) {
    if (current && isConfigured(current)) return current;
    return providers.value.find((p) => p.configured)?.value || current;
  }

  /** Modèle par défaut d'un fournisseur : catalogue, sinon config statique. */
  function defaultModelFor(value) {
    return getProvider(value)?.defaultModel || config.providers[value]?.defaultModel || null;
  }

  function invalidateProviders() {
    catalogLoaded = false;
    catalog.value = [];
    catalogPromise = null;
    syncProviderInfo(fallbackCatalog());
  }

  return {
    providers,
    providerInfo,
    catalog,
    fetchProviders,
    getProvider,
    providerTitle,
    isConfigured,
    firstConfiguredProvider,
    defaultModelFor,
    invalidateProviders,
  };
}
