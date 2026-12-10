/**
 * Client HTTP unique de CyberPlume.
 *
 * Toutes les requêtes passent par `/api` (proxy Vite en développement).
 * L'authentification repose sur le cookie de session HttpOnly posé par
 * `POST /api/auth/login` : aucune clé n'est stockée dans le bundle.
 */

const BASE_URL = import.meta.env.VITE_API_URL || '/api';

export function buildUrl(path) {
  if (/^https?:\/\//.test(path)) return path;
  return `${BASE_URL}${path.startsWith('/') ? path : `/${path}`}`;
}

async function parseError(response) {
  let data = null;
  try {
    data = await response.json();
  } catch {
    try {
      data = await response.text();
    } catch {
      data = null;
    }
  }
  const detail = data && typeof data === 'object' ? data.detail : data;
  const error = new Error(detail || `Erreur HTTP ${response.status}`);
  error.response = { status: response.status, data };
  error.status = response.status;
  return error;
}

/**
 * Requête brute. `responseType` vaut 'json' (défaut), 'blob' ou 'text'.
 */
export async function request(path, options = {}) {
  const {
    method = 'GET',
    body,
    headers = {},
    signal,
    responseType = 'json',
  } = options;

  const finalHeaders = { ...headers };
  const init = { method, headers: finalHeaders, credentials: 'same-origin', signal };

  if (body instanceof FormData) {
    init.body = body; // Ne pas fixer Content-Type : le navigateur ajoute la boundary.
  } else if (body !== undefined && body !== null) {
    finalHeaders['Content-Type'] = 'application/json';
    init.body = JSON.stringify(body);
  }

  const response = await fetch(buildUrl(path), init);

  if (response.status === 401) {
    window.dispatchEvent(new CustomEvent('cyberplume:unauthorized'));
  }

  if (!response.ok) {
    throw await parseError(response);
  }

  if (response.status === 204) return null;
  if (responseType === 'blob') return response;
  if (responseType === 'text') return response.text();
  return response.json();
}

/** Télécharge un fichier et déclenche l'enregistrement navigateur. */
export async function download(path, fallbackFilename = 'export') {
  const response = await request(path, { responseType: 'blob' });

  let filename = fallbackFilename;
  const disposition = response.headers.get('content-disposition');
  if (disposition && disposition.includes('attachment')) {
    const match = /filename[^;=\n]*=((['"]).*?\2|[^;\n]*)/.exec(disposition);
    if (match && match[1]) filename = match[1].replace(/['"]/g, '');
  }

  const blob = await response.blob();
  const url = window.URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  window.URL.revokeObjectURL(url);
  return filename;
}

export const api = {
  request,
  get: (path, options = {}) => request(path, { ...options, method: 'GET' }),
  post: (path, body, options = {}) => request(path, { ...options, method: 'POST', body }),
  put: (path, body, options = {}) => request(path, { ...options, method: 'PUT', body }),
  delete: (path, options = {}) => request(path, { ...options, method: 'DELETE' }),
  download,
};
