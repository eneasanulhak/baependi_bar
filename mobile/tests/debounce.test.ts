import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import { criarBuscaComDebounce } from '../src/domain/debounce';
import { filtrarPorNome, normalizar } from '../src/domain/texto';

beforeEach(() => {
  vi.useFakeTimers();
});

afterEach(() => {
  vi.useRealTimers();
});

function adiado<T>() {
  let resolver!: (v: T) => void;
  let rejeitar!: (e: unknown) => void;
  const promessa = new Promise<T>((res, rej) => {
    resolver = res;
    rejeitar = rej;
  });
  return { promessa, resolver, rejeitar };
}

describe('criarBuscaComDebounce', () => {
  it('espera 300 ms sem digitação antes de buscar', async () => {
    const buscar = vi.fn(async (t: string) => [t]);
    const aoResultado = vi.fn();
    const busca = criarBuscaComDebounce({ buscar, aoResultado });

    busca.agendar('jo');
    await vi.advanceTimersByTimeAsync(299);
    expect(buscar).not.toHaveBeenCalled();
    await vi.advanceTimersByTimeAsync(1);
    expect(buscar).toHaveBeenCalledWith('jo');
    expect(aoResultado).toHaveBeenCalledWith(['jo'], 'jo');
  });

  it('digitação rápida gera uma busca só, com o último termo', async () => {
    const buscar = vi.fn(async (t: string) => t);
    const aoResultado = vi.fn();
    const busca = criarBuscaComDebounce({ buscar, aoResultado });

    busca.agendar('j');
    await vi.advanceTimersByTimeAsync(100);
    busca.agendar('jo');
    await vi.advanceTimersByTimeAsync(100);
    busca.agendar('jos');
    await vi.advanceTimersByTimeAsync(300);

    expect(buscar).toHaveBeenCalledTimes(1);
    expect(buscar).toHaveBeenCalledWith('jos');
    expect(aoResultado).toHaveBeenCalledTimes(1);
  });

  it('descarta a resposta de uma busca anterior que chega atrasada', async () => {
    const lenta = adiado<string>();
    const rapida = adiado<string>();
    const buscar = vi.fn().mockReturnValueOnce(lenta.promessa).mockReturnValueOnce(rapida.promessa);
    const aoResultado = vi.fn();
    const busca = criarBuscaComDebounce({ buscar, aoResultado });

    busca.agendar('jo');
    await vi.advanceTimersByTimeAsync(300);
    busca.agendar('jose');
    await vi.advanceTimersByTimeAsync(300);

    rapida.resolver('resultado jose');
    await vi.advanceTimersByTimeAsync(0);
    lenta.resolver('resultado jo');
    await vi.advanceTimersByTimeAsync(0);

    expect(aoResultado).toHaveBeenCalledTimes(1);
    expect(aoResultado).toHaveBeenCalledWith('resultado jose', 'jose');
  });

  it('cancelar impede a busca agendada e ignora a que está em andamento', async () => {
    const pendente = adiado<string>();
    const buscar = vi.fn().mockReturnValueOnce(pendente.promessa);
    const aoResultado = vi.fn();
    const busca = criarBuscaComDebounce({ buscar, aoResultado });

    busca.agendar('ma');
    busca.cancelar();
    await vi.advanceTimersByTimeAsync(500);
    expect(buscar).not.toHaveBeenCalled();

    busca.agendar('mar');
    await vi.advanceTimersByTimeAsync(300);
    busca.cancelar();
    pendente.resolver('tarde demais');
    await vi.advanceTimersByTimeAsync(0);
    expect(aoResultado).not.toHaveBeenCalled();
  });

  it('erro da busca atual vai para aoErro; o de uma busca antiga é ignorado', async () => {
    const antiga = adiado<string>();
    const atual = adiado<string>();
    const buscar = vi.fn().mockReturnValueOnce(antiga.promessa).mockReturnValueOnce(atual.promessa);
    const aoErro = vi.fn();
    const busca = criarBuscaComDebounce({ buscar, aoResultado: vi.fn(), aoErro });

    busca.agendar('an');
    await vi.advanceTimersByTimeAsync(300);
    busca.agendar('ana');
    await vi.advanceTimersByTimeAsync(300);

    antiga.rejeitar(new Error('antigo'));
    await vi.advanceTimersByTimeAsync(0);
    expect(aoErro).not.toHaveBeenCalled();

    atual.rejeitar(new Error('sem rede'));
    await vi.advanceTimersByTimeAsync(0);
    expect(aoErro).toHaveBeenCalledTimes(1);
    expect(aoErro.mock.calls[0][1]).toBe('ana');
  });

  it('avisa quando está ocupada', async () => {
    const aoOcupado = vi.fn();
    const busca = criarBuscaComDebounce({ buscar: async () => 1, aoResultado: vi.fn(), aoOcupado });
    busca.agendar('xx');
    await vi.advanceTimersByTimeAsync(300);
    expect(aoOcupado).toHaveBeenCalledWith(true);
    expect(aoOcupado).toHaveBeenLastCalledWith(false);
  });
});

describe('texto', () => {
  it('normaliza acentos, maiúsculas e espaços', () => {
    expect(normalizar('  JOSÉ   da  Silva ')).toBe('jose da silva');
  });

  it('filtra por trecho do nome sem acento', () => {
    const lista = [{ nome: 'Dose de cachaça' }, { nome: 'Água' }, { nome: 'Brahma 600' }];
    expect(filtrarPorNome(lista, 'CACHA').map((p) => p.nome)).toEqual(['Dose de cachaça']);
    expect(filtrarPorNome(lista, 'agua').map((p) => p.nome)).toEqual(['Água']);
    expect(filtrarPorNome(lista, '  ')).toHaveLength(3);
  });
});
