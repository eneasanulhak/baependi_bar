import js from '@eslint/js';
import pluginVue from 'eslint-plugin-vue';
import globals from 'globals';
import tseslint from 'typescript-eslint';

export default tseslint.config(
  { ignores: ['node_modules/', 'platforms/', 'hooks/', 'dist/', 'App_Resources/', 'types/', 'webpack.config.js'] },
  js.configs.recommended,
  ...tseslint.configs.recommended,
  ...pluginVue.configs['flat/recommended'],
  {
    files: ['**/*.vue'],
    languageOptions: { parserOptions: { parser: tseslint.parser } },
  },
  {
    languageOptions: { globals: { ...globals.node, ...globals.es2022 } },
    rules: {
      // NativeScript usa elementos com nome em PascalCase (StackLayout, Label...) e atributos próprios.
      'vue/multi-word-component-names': 'off',
      'vue/no-deprecated-v-on-native-modifier': 'off',
      'vue/attribute-hyphenation': 'off',
      'vue/v-on-event-hyphenation': 'off',
    },
  },
);
