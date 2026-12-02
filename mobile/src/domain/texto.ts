/** Mesma ideia de `normalizar_nome` do backend: sem espaços nas pontas, minúsculas, sem acentos. */
export function normalizar(texto: string): string {
  return texto
    .normalize('NFD')
    .replace(/[̀-ͯ]/g, '')
    .toLowerCase()
    .replace(/\s+/g, ' ')
    .trim();
}

/** Filtra por trecho do nome sem diferenciar acentos e maiúsculas ("cach" acha "Dose de cachaça"). */
export function filtrarPorNome<T extends { nome: string }>(lista: T[], termo: string): T[] {
  const alvo = normalizar(termo);
  if (!alvo) return lista;
  return lista.filter((item) => normalizar(item.nome).includes(alvo));
}
