// Logger conditionnel (phase 6) : les journaux de debug ne sortent qu'en
// développement. warn/error restent visibles partout (erreurs réelles).
const isDev = import.meta.env.DEV;

export const logger = {
  log: (...args) => {
    // eslint-disable-next-line no-console -- wrapper logger, c'est son rôle
    if (isDev) console.log(...args);
  },
  warn: (...args) => console.warn(...args),
  error: (...args) => console.error(...args),
};

export default logger;
