import type { ApiCliente } from './cliente';
import type { Cliente, ClienteBusca } from './tipos';

export const MINIMO_BUSCA = 2;

/** Até 15 clientes ativos; menos de 2 letras não vai ao servidor (a API devolveria []). */
export function buscar(api: ApiCliente, termo: string): Promise<ClienteBusca[]> {
  const q = termo.trim();
  if (q.length < MINIMO_BUSCA) return Promise.resolve([]);
  return api.get<ClienteBusca[]>(`/clientes/busca?q=${encodeURIComponent(q)}`);
}

export function criar(api: ApiCliente, nome: string, telefone?: string | null): Promise<Cliente> {
  return api.post<Cliente>('/clientes', { nome, telefone: telefone || null });
}
