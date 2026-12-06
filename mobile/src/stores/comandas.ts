import { defineStore } from 'pinia';
import { ref } from 'nativescript-vue';

import { api } from '~/api';
import { ApiErro } from '~/api/cliente';
import * as comandasApi from '~/api/comandas';
import type { AbrirComanda, Comanda, ComandaResumo, PagamentoEntrada } from '~/api/tipos';

export const COMANDA_JA_ABERTA = 'COMANDA_JA_ABERTA';
export const COMANDA_FECHADA = 'COMANDA_FECHADA';

/**
 * Comandas abertas e a comanda na tela.
 *
 * O servidor é a fonte da verdade: cada +1/–1 devolve a comanda inteira e a tela mostra essa
 * resposta. Toques rápidos geram requisições em paralelo; uma resposta que chega depois de outra
 * mais nova é descartada, para a quantidade na tela nunca "voltar" (FR-004).
 */
export const useComandas = defineStore('comandas', () => {
  const abertas = ref<ComandaResumo[]>([]);
  const atual = ref<Comanda | null>(null);
  const carregando = ref(false);

  let pedidoMaisNovo = 0;
  let pedidoAplicado = 0;

  function aplicar(comanda: Comanda, pedido: number): Comanda {
    if (pedido >= pedidoAplicado) {
      pedidoAplicado = pedido;
      atual.value = comanda;
    }
    return atual.value ?? comanda;
  }

  async function carregarAbertas(): Promise<void> {
    carregando.value = true;
    try {
      abertas.value = await comandasApi.listarAbertas(api);
    } finally {
      carregando.value = false;
    }
  }

  async function carregar(id: number): Promise<Comanda> {
    if (atual.value?.id !== id) {
      atual.value = null;
    }
    const pedido = ++pedidoMaisNovo;
    return aplicar(await comandasApi.detalhar(api, id), pedido);
  }

  /**
   * Abre comanda para cliente existente ou novo. Se o cliente já tem comanda aberta
   * (inclusive aberta agora pelo outro celular), carrega essa em vez de dar erro.
   */
  async function abrir(dados: AbrirComanda): Promise<Comanda> {
    try {
      const comanda = await comandasApi.abrir(api, dados);
      atual.value = comanda;
      pedidoAplicado = ++pedidoMaisNovo;
      return comanda;
    } catch (erro) {
      const existente = erro instanceof ApiErro ? erro.extras.comanda_id : undefined;
      if (erro instanceof ApiErro && erro.codigo === COMANDA_JA_ABERTA && typeof existente === 'number') {
        return carregar(existente);
      }
      throw erro;
    }
  }

  /**
   * Executa uma mudança de itens na comanda atual. Em COMANDA_FECHADA (o outro celular fechou),
   * recarrega a comanda para a tela mostrar o estado real e repassa o erro para a mensagem.
   */
  async function mudar(acao: (id: number) => Promise<Comanda>): Promise<Comanda> {
    const comanda = atual.value;
    if (!comanda) throw new Error('Nenhuma comanda carregada.');
    const pedido = ++pedidoMaisNovo;
    try {
      return aplicar(await acao(comanda.id), pedido);
    } catch (erro) {
      if (erro instanceof ApiErro && erro.codigo === COMANDA_FECHADA) {
        await carregar(comanda.id).catch(() => undefined);
      }
      throw erro;
    }
  }

  /** +1 a partir da tela de adicionar produto (cria a linha se for o primeiro). */
  function adicionar(produtoId: number): Promise<Comanda> {
    return mudar((id) => comandasApi.adicionarItem(api, id, produtoId));
  }

  function mais(produtoId: number): Promise<Comanda> {
    return mudar((id) => comandasApi.mudarItem(api, id, produtoId, 1));
  }

  function menos(produtoId: number): Promise<Comanda> {
    return mudar((id) => comandasApi.mudarItem(api, id, produtoId, -1));
  }

  /** –1 marcado como "Desfazer" no histórico (FR-009). */
  function desfazer(produtoId: number): Promise<Comanda> {
    return mudar((id) => comandasApi.mudarItem(api, id, produtoId, -1, true));
  }

  /** Troca a comanda da tela pela resposta e invalida respostas de +1/–1 ainda em voo. */
  function substituir(comanda: Comanda): Comanda {
    atual.value = comanda;
    pedidoAplicado = ++pedidoMaisNovo;
    abertas.value = abertas.value.filter((c) => c.id !== comanda.id || comanda.status === 'aberta');
    return comanda;
  }

  /**
   * Fecha a comanda; a resposta traz o `troco`. Em COMANDA_FECHADA (o outro celular fechou antes)
   * recarrega para a tela mostrar quem fechou, e repassa o erro.
   */
  async function fechar(id: number, pagamentos: PagamentoEntrada[]): Promise<Comanda> {
    try {
      return substituir(await comandasApi.fechar(api, id, pagamentos));
    } catch (erro) {
      if (erro instanceof ApiErro && erro.codigo === COMANDA_FECHADA) {
        await carregar(id).catch(() => undefined);
      }
      throw erro;
    }
  }

  /** Só dono: estorna os pagamentos e volta a comanda para aberta. */
  async function reabrir(id: number): Promise<Comanda> {
    return substituir(await comandasApi.reabrir(api, id));
  }

  return {
    abertas,
    atual,
    carregando,
    carregarAbertas,
    carregar,
    abrir,
    adicionar,
    mais,
    menos,
    desfazer,
    fechar,
    reabrir,
  };
});
