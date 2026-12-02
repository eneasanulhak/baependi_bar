/** "35999990000" → "(35) 99999-0000"; "3532221111" → "(35) 3222-1111"; outros formatos voltam como vieram. */
export function formatarTelefone(telefone: string | null | undefined): string {
  if (!telefone) return '';
  const d = telefone.replace(/\D/g, '');
  if (d.length === 11) return `(${d.slice(0, 2)}) ${d.slice(2, 7)}-${d.slice(7)}`;
  if (d.length === 10) return `(${d.slice(0, 2)}) ${d.slice(2, 6)}-${d.slice(6)}`;
  return telefone;
}
