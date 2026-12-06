/**
 * Conta do fechamento na tela (FR-011 a FR-013): quanto falta, quanto sobra, troco e se já
 * dá para confirmar. O servidor confere tudo de novo; aqui é só para a pessoa ver em tempo real.
 * Valores digitados chegam como texto livre ("12,50") e passam por `lerEntrada`.
 */
import type { PagamentoEntrada, TipoForma } from '~/api/tipos';

import { comparar, deCentavos, lerEntrada, paraCentavos } from './dinheiro';

export interface Parte {
  formaId: number;
  forma: string;
  tipo: TipoForma;
  /** Texto digitado no campo de valor. */
  valor: string;
  /** Só dinheiro: texto digitado em "valor entregue" (vazio = sem troco). */
  entregue: string;
}

export interface Resumo {
  /** Soma das partes com valor válido ("0.00" se nenhuma). */
  pago: string;
  /** Quanto ainda falta (nunca negativo). */
  falta: string;
  /** Quanto passou do total (nunca negativo). */
  sobra: string;
  /** Troco da parte em dinheiro ("0.00" se não houver). */
  troco: string;
  /** Motivo para não confirmar, ou null quando está pronto. */
  problema: string | null;
}

/** Valor da parte em string da API, ou null se o texto não for um valor positivo válido. */
export function valorDe(parte: Parte): string | null {
  const valor = lerEntrada(parte.valor);
  return valor !== null && paraCentavos(valor) > 0 ? valor : null;
}

/** Valor entregue em string da API; null se vazio, se inválido ou se a forma não for dinheiro. */
export function entregueDe(parte: Parte): string | null {
  if (parte.tipo !== 'dinheiro' || !parte.entregue.trim()) return null;
  return lerEntrada(parte.entregue);
}

export function resumir(total: string, partes: Parte[]): Resumo {
  const totalC = paraCentavos(total);
  let pagoC = 0;
  let trocoC = 0;
  let problema: string | null = null;

  for (const parte of partes) {
    const valor = valorDe(parte);
    if (valor === null) {
      problema ??= `Informe o valor em ${parte.forma}.`;
      continue;
    }
    pagoC += paraCentavos(valor);
    if (parte.tipo !== 'dinheiro' || !parte.entregue.trim()) continue;
    const entregue = entregueDe(parte);
    if (entregue === null) {
      problema ??= 'Valor entregue inválido.';
    } else if (comparar(entregue, valor) < 0) {
      problema ??= 'O valor entregue é menor que o valor em dinheiro.';
    } else {
      trocoC += paraCentavos(entregue) - paraCentavos(valor);
    }
  }

  if (!partes.length) problema ??= 'Escolha a forma de pagamento.';
  else if (pagoC < totalC) problema ??= 'A soma ainda não chega ao total.';
  else if (pagoC > totalC) problema ??= 'A soma passou do total.';

  return {
    pago: deCentavos(pagoC),
    falta: deCentavos(Math.max(totalC - pagoC, 0)),
    sobra: deCentavos(Math.max(pagoC - totalC, 0)),
    troco: deCentavos(trocoC),
    problema,
  };
}

/**
 * Valor inicial de uma forma recém-escolhida: o que falta (a primeira forma já vem com o total).
 * Vazio se nada falta, para a pessoa digitar.
 */
export function valorSugerido(total: string, partes: Parte[]): string {
  const { falta } = resumir(total, partes);
  return paraCentavos(falta) > 0 ? falta.replace('.', ',') : '';
}

/** Corpo de POST /comandas/<id>/fechar. Chamar só quando `resumir(...).problema` for null. */
export function montarPagamentos(partes: Parte[]): PagamentoEntrada[] {
  return partes.map((parte) => {
    const valor = valorDe(parte);
    if (valor === null) throw new Error(`Parte sem valor válido: ${parte.forma}`);
    const entregue = entregueDe(parte);
    return entregue === null
      ? { forma_pagamento_id: parte.formaId, valor }
      : { forma_pagamento_id: parte.formaId, valor, valor_entregue: entregue };
  });
}
