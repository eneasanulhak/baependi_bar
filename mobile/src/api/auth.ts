import type { ApiCliente } from './cliente';
import type { Tokens, Usuario } from './tipos';

export async function entrar(api: ApiCliente, usuario: string, senha: string): Promise<Usuario> {
  const resposta = await api.post<Tokens & { usuario: Usuario }>(
    '/auth/login',
    { usuario, senha },
    { autenticado: false },
  );
  await api.guardarTokens(resposta);
  return resposta.usuario;
}

export function eu(api: ApiCliente): Promise<Usuario> {
  return api.get<Usuario>('/auth/me');
}

/** Revoga a sessão no servidor (se houver rede) e apaga os tokens do aparelho de qualquer forma. */
export async function sair(api: ApiCliente): Promise<void> {
  try {
    const refresh = await api.refreshToken();
    await api.post('/auth/logout', refresh ? { refresh_token: refresh } : {});
  } catch {
    // Sem rede ou sessão já vencida: o importante é apagar os tokens deste aparelho.
  } finally {
    await api.limparSessao();
  }
}
