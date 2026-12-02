import type { ApiCliente } from './cliente';
import type { Produto } from './tipos';

/** Produtos ativos, opcionalmente filtrados por trecho do nome. */
export function listar(api: ApiCliente, q?: string): Promise<Produto[]> {
  const termo = q?.trim();
  const busca = termo ? `&q=${encodeURIComponent(termo)}` : '';
  return api.get<Produto[]>(`/produtos?ativos=1${busca}`);
}

export function maisVendidos(api: ApiCliente, limite = 12): Promise<Produto[]> {
  return api.get<Produto[]>(`/produtos/mais-vendidos?limite=${limite}`);
}
