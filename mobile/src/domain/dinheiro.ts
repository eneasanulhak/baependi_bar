/**
 * Dinheiro no app: a API manda e recebe strings decimais ("12.50").
 * Toda conta é feita em centavos inteiros; nunca em float (research.md D4).
 */

const FORMATO_API = /^-?\d+(\.\d{1,2})?$/;

export function paraCentavos(valor: string): number {
  const texto = valor.trim();
  if (!FORMATO_API.test(texto)) {
    throw new Error(`Valor em formato inválido: ${valor}`);
  }
  const negativo = texto.startsWith('-');
  const [inteiro, fracao = ''] = texto.replace('-', '').split('.');
  const centavos = Number(inteiro) * 100 + Number(fracao.padEnd(2, '0'));
  return negativo ? -centavos : centavos;
}

export function deCentavos(centavos: number): string {
  if (!Number.isSafeInteger(centavos)) {
    throw new Error(`Centavos precisam ser inteiros: ${centavos}`);
  }
  const negativo = centavos < 0;
  const absoluto = Math.abs(centavos);
  const reais = Math.floor(absoluto / 100);
  const resto = String(absoluto % 100).padStart(2, '0');
  return `${negativo ? '-' : ''}${reais}.${resto}`;
}

export function somar(...valores: string[]): string {
  return deCentavos(valores.reduce((total, v) => total + paraCentavos(v), 0));
}

export function subtrair(a: string, b: string): string {
  return deCentavos(paraCentavos(a) - paraCentavos(b));
}

export function comparar(a: string, b: string): -1 | 0 | 1 {
  const diferenca = paraCentavos(a) - paraCentavos(b);
  return diferenca === 0 ? 0 : diferenca < 0 ? -1 : 1;
}

export function ehZero(valor: string): boolean {
  return paraCentavos(valor) === 0;
}

/** "1234.50" → "R$ 1.234,50"; "-5.00" → "-R$ 5,00". */
export function formatarReais(valor: string): string {
  const [inteiro, fracao] = deCentavos(Math.abs(paraCentavos(valor))).split('.');
  const milhares = inteiro.replace(/\B(?=(\d{3})+(?!\d))/g, '.');
  return `${paraCentavos(valor) < 0 ? '-' : ''}R$ ${milhares},${fracao}`;
}

/**
 * Lê o que a pessoa digitou ("12", "12,5", "12.50", "1.234,50", "R$ 8,00") e devolve
 * a string da API ("12.50"). Devolve null se não for um valor válido com até duas casas.
 */
export function lerEntrada(texto: string): string | null {
  let limpo = texto.replace(/R\$|\s/g, '');
  if (!limpo) return null;
  if (limpo.includes(',')) {
    // formato brasileiro: ponto é milhar, vírgula é decimal
    limpo = limpo.replace(/\./g, '').replace(',', '.');
  } else if (/^\d{1,3}(\.\d{3})+$/.test(limpo)) {
    // "1.234" sem vírgula: ponto de milhar
    limpo = limpo.replace(/\./g, '');
  }
  if (!/^\d+(\.\d{1,2})?$/.test(limpo)) return null;
  return deCentavos(paraCentavos(limpo));
}
