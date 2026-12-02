/**
 * Busca com debounce: espera a pessoa parar de digitar (300 ms) antes de chamar o servidor,
 * e cancela a busca anterior: uma resposta que chega depois de um termo mais novo é descartada,
 * para a lista nunca mostrar o resultado de um texto que já não está no campo.
 */

export const ESPERA_PADRAO_MS = 300;

export interface OpcoesBusca<T> {
  buscar: (termo: string) => Promise<T>;
  aoResultado: (resultado: T, termo: string) => void;
  aoErro?: (erro: unknown, termo: string) => void;
  /** Chamado quando uma busca começa (true) e quando termina ou é cancelada (false). */
  aoOcupado?: (ocupado: boolean) => void;
  esperaMs?: number;
}

export interface BuscaComDebounce {
  /** Agenda a busca deste termo, cancelando a que estava agendada ou em andamento. */
  agendar(termo: string): void;
  /** Cancela o que estiver agendado ou em andamento (ex.: ao sair da tela). */
  cancelar(): void;
}

export function criarBuscaComDebounce<T>(opcoes: OpcoesBusca<T>): BuscaComDebounce {
  const espera = opcoes.esperaMs ?? ESPERA_PADRAO_MS;
  let timer: ReturnType<typeof setTimeout> | undefined;
  // Cada agendamento ganha um número; só o mais recente pode entregar resultado.
  let geracao = 0;

  function cancelar(): void {
    clearTimeout(timer);
    timer = undefined;
    geracao += 1;
    opcoes.aoOcupado?.(false);
  }

  function agendar(termo: string): void {
    cancelar();
    const minha = geracao;
    timer = setTimeout(async () => {
      timer = undefined;
      opcoes.aoOcupado?.(true);
      try {
        const resultado = await opcoes.buscar(termo);
        if (minha === geracao) opcoes.aoResultado(resultado, termo);
      } catch (erro) {
        if (minha === geracao) opcoes.aoErro?.(erro, termo);
      } finally {
        if (minha === geracao) opcoes.aoOcupado?.(false);
      }
    }, espera);
  }

  return { agendar, cancelar };
}
