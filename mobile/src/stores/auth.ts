import { defineStore } from 'pinia';
import { computed, ref } from 'nativescript-vue';

import { api } from '~/api';
import * as authApi from '~/api/auth';
import { ApiErro, SEM_CONEXAO } from '~/api/cliente';
import type { Usuario } from '~/api/tipos';

export type Restauracao = 'ok' | 'login' | 'configurar' | 'sem_conexao';

export const useAuth = defineStore('auth', () => {
  const usuario = ref<Usuario | null>(null);
  const ehDono = computed(() => usuario.value?.papel === 'dono');

  async function entrar(login: string, senha: string): Promise<void> {
    usuario.value = await authApi.entrar(api, login.trim(), senha);
  }

  /** Na abertura do app: decide entre a tela de comandas, o login e a configuração do servidor. */
  async function restaurar(): Promise<Restauracao> {
    if (!(await api.servidor())) return 'configurar';
    if (!(await api.temSessao())) return 'login';
    try {
      usuario.value = await authApi.eu(api);
      return 'ok';
    } catch (erro) {
      if (erro instanceof ApiErro && erro.codigo === SEM_CONEXAO) return 'sem_conexao';
      return 'login';
    }
  }

  async function sair(): Promise<void> {
    await authApi.sair(api);
    usuario.value = null;
  }

  /** Sessão encerrada pelo servidor (renovação falhou, usuário desativado). */
  function esquecer(): void {
    usuario.value = null;
  }

  return { usuario, ehDono, entrar, restaurar, sair, esquecer };
});
