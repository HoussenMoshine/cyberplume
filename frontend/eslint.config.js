// Configuration ESLint minimale (phase 5) : erreurs = problèmes réels,
// style = warnings. `npm run lint` doit rester vert (exit 0).
import js from '@eslint/js';
import pluginVue from 'eslint-plugin-vue';
import globals from 'globals';

export default [
  { ignores: ['dist/**', 'node_modules/**'] },
  js.configs.recommended,
  ...pluginVue.configs['flat/essential'],
  {
    files: ['**/*.{js,vue}'],
    languageOptions: {
      globals: { ...globals.browser, ...globals.es2021 },
    },
    rules: {
      // console.log direct interdit (passer par utils/logger.js) ;
      // warn/error restent autorisés, ce sont des erreurs réelles.
      'no-console': ['warn', { allow: ['warn', 'error'] }],
      'no-unused-vars': ['warn', { argsIgnorePattern: '^_', varsIgnorePattern: '^_' }],
      // Composants historiques à nom d'un mot (App, etc.) : on ne renomme pas.
      'vue/multi-word-component-names': 'off',
    },
  },
];
