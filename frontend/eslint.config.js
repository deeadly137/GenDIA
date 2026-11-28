import js from '@eslint/js';
import globals from 'globals';

export default [
  { ignores: ['node_modules/**', '../web/dist/**'] },
  js.configs.recommended,
  {
    files: ['src/**/*.js'],
    languageOptions: { ecmaVersion: 2023, sourceType: 'module', globals: { ...globals.browser } },
    rules: {
      'no-unused-vars': ['warn', { argsIgnorePattern: '^_', caughtErrors: 'none' }],
      eqeqeq: ['error', 'always', { null: 'ignore' }],
      // cores só em src/styles/variables.css (tokens); no JS use classes e variáveis CSS
      'no-restricted-syntax': ['error', {
        selector: 'Literal[value=/^#[0-9a-fA-F]{3,8}$/]',
        message: 'Cor literal no JS: use um token de src/styles/variables.css.'
      }]
    }
  },
  { files: ['vite.config.js', 'eslint.config.js', 'scripts/**/*.mjs'], languageOptions: { globals: { ...globals.node } } }
];
