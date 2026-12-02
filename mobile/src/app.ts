import { PullToRefresh } from '@nativescript-community/ui-pulltorefresh';
import { createPinia } from 'pinia';
import { createApp, registerElement } from 'nativescript-vue';

import { api } from './api';
import { irParaLogin } from './navegacao';
import { useAuth } from './stores/auth';
import Inicio from './views/Inicio.vue';

// "Puxar para atualizar" nas listas (FR-010).
registerElement('PullToRefresh', () => PullToRefresh);

const pinia = createPinia();

// Sessão encerrada pelo servidor (renovação falhou, usuário desativado ou senha trocada): volta ao login.
api.aoEncerrarSessao(() => {
  useAuth(pinia).esquecer();
  irParaLogin();
});

createApp(Inicio).use(pinia).start();
