/**
 * Datas: a API manda instantes em UTC ("2026-12-01T23:10:00Z"); a tela mostra o horário de Brasília.
 *
 * Brasília está em UTC-3 o ano todo desde 2019 (sem horário de verão). Usamos o deslocamento fixo
 * em vez de Intl/timeZone porque o suporte a fusos do runtime Android não é garantido.
 */

const BRASILIA_MS = -3 * 60 * 60 * 1000;

function emBrasilia(instanteUtc: string): Date {
  const data = new Date(instanteUtc);
  if (Number.isNaN(data.getTime())) {
    throw new Error(`Data inválida: ${instanteUtc}`);
  }
  // Os getters UTC desta data devolvem a hora local de Brasília.
  return new Date(data.getTime() + BRASILIA_MS);
}

const dois = (n: number) => String(n).padStart(2, '0');

/** "2026-12-02T01:10:00Z" → "01/12 22:10" */
export function formatarDataHora(instanteUtc: string): string {
  const d = emBrasilia(instanteUtc);
  return `${dois(d.getUTCDate())}/${dois(d.getUTCMonth() + 1)} ${dois(d.getUTCHours())}:${dois(d.getUTCMinutes())}`;
}

/** "2026-12-02T01:10:00Z" → "22:10" */
export function formatarHora(instanteUtc: string): string {
  const d = emBrasilia(instanteUtc);
  return `${dois(d.getUTCHours())}:${dois(d.getUTCMinutes())}`;
}

/** Dia operacional da API ("2026-12-01") → "01/12/2026" (sem conversão de fuso: já é um dia). */
export function formatarDia(dia: string): string {
  const [ano, mes, d] = dia.split('-');
  return `${d}/${mes}/${ano}`;
}
