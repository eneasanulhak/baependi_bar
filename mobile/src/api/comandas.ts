import type { ApiCliente } from './cliente';
import type { AbrirComanda, Comanda, ComandaResumo, PagamentoEntrada } from './tipos';

export function listarAbertas(api: ApiCliente): Promise<ComandaResumo[]> {
  return api.get<ComandaResumo[]>('/comandas?status=aberta');
}

/** 409 COMANDA_JA_ABERTA traz `comanda_id` nos extras do ApiErro. */
export function abrir(api: ApiCliente, dados: AbrirComanda): Promise<Comanda> {
  return api.post<Comanda>('/comandas', dados);
}

export function detalhar(api: ApiCliente, id: number): Promise<Comanda> {
  return api.get<Comanda>(`/comandas/${id}`);
}

/** +1 unidade do produto (cria a linha se for o primeiro). */
export function adicionarItem(api: ApiCliente, id: number, produtoId: number): Promise<Comanda> {
  return api.post<Comanda>(`/comandas/${id}/itens`, { produto_id: produtoId });
}

/** +1 ou –1 num item; `desfazer` marca o –1 vindo do botão "Desfazer" (FR-009). */
export function mudarItem(
  api: ApiCliente,
  id: number,
  produtoId: number,
  delta: 1 | -1,
  desfazer = false,
): Promise<Comanda> {
  return api.patch<Comanda>(`/comandas/${id}/itens/${produtoId}`, desfazer ? { delta, desfazer } : { delta });
}

/**
 * Fecha com uma ou mais formas; a resposta traz `troco`. 422 PAGAMENTO_DIFERENTE_DO_TOTAL traz
 * `total`, `soma` e `falta` ou `sobra` nos extras.
 */
export function fechar(api: ApiCliente, id: number, pagamentos: PagamentoEntrada[]): Promise<Comanda> {
  return api.post<Comanda>(`/comandas/${id}/fechar`, { pagamentos });
}

/** Só dono: estorna os pagamentos e reabre. 409 COMANDA_JA_ABERTA se o cliente já abriu outra. */
export function reabrir(api: ApiCliente, id: number): Promise<Comanda> {
  return api.post<Comanda>(`/comandas/${id}/reabrir`);
}
