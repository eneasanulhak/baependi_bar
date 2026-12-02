/** Formatos de contracts/api.md. Dinheiro é sempre string decimal ("12.50"); instantes em UTC. */

export type Papel = 'dono' | 'atendente';

export interface Usuario {
  id: number;
  nome: string;
  usuario: string;
  papel: Papel;
  ativo: boolean;
}

export interface Tokens {
  access_token: string;
  refresh_token: string;
}

// --- US1: clientes, produtos e comandas ---

export interface Cliente {
  id: number;
  nome: string;
  telefone: string | null;
  ativo: boolean;
  criado_em: string;
  atualizado_em: string;
}

export interface ClienteBusca {
  id: number;
  nome: string;
  telefone: string | null;
  /** Nulo quando o cliente não tem comanda aberta. */
  comanda_aberta_id: number | null;
}

export interface Produto {
  id: number;
  nome: string;
  preco: string;
  categoria: string;
  ativo: boolean;
}

export type StatusComanda = 'aberta' | 'fechada';

export interface ComandaResumo {
  id: number;
  cliente: { id: number; nome: string };
  status: StatusComanda;
  total: string;
  aberta_em: string;
}

export interface ItemComanda {
  produto_id: number;
  nome: string;
  quantidade: number;
  preco_unitario: string;
  subtotal: string;
}

export interface PagamentoComanda {
  forma_pagamento_id: number;
  forma: string;
  tipo: 'dinheiro' | 'fiado' | 'outro';
  valor: string;
  valor_entregue: string | null;
}

export interface Comanda {
  id: number;
  status: StatusComanda;
  cliente: { id: number; nome: string; telefone: string | null };
  itens: ItemComanda[];
  total: string;
  pagamentos: PagamentoComanda[];
  troco: string | null;
  aberta_por: string | null;
  aberta_em: string;
  fechada_por: string | null;
  fechada_em: string | null;
  reaberta_por: string | null;
  reaberta_em: string | null;
  dia_operacional: string | null;
}

/** Corpo de POST /comandas: cliente existente ou cadastrado na hora. */
export type AbrirComanda =
  | { cliente_id: number }
  | { cliente_nome: string; cliente_telefone?: string | null };
