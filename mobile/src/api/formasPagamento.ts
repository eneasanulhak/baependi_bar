import type { ApiCliente } from './cliente';
import type { Forma } from './tipos';

/** Formas em `ordem`; `ativas` (padrão) traz só as que aceitam pagamento novo. */
export function listar(api: ApiCliente, ativas = true): Promise<Forma[]> {
  return api.get<Forma[]>(ativas ? '/formas-pagamento?ativas=1' : '/formas-pagamento');
}

/** Só dono. Formas criadas são sempre `tipo = outro`. */
export function criar(api: ApiCliente, nome: string, ordem?: number): Promise<Forma> {
  return api.post<Forma>('/formas-pagamento', ordem === undefined ? { nome } : { nome, ordem });
}

/** Só dono. Desativar Dinheiro ou Fiado → 409 FORMA_ESPECIAL. */
export function alterar(
  api: ApiCliente,
  id: number,
  dados: { nome?: string; ordem?: number; ativo?: boolean },
): Promise<Forma> {
  return api.patch<Forma>(`/formas-pagamento/${id}`, dados);
}
