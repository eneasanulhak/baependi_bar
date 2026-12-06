/**
 * Navegação central: as telas importam daqui em vez de importar umas às outras.
 */
import { $navigateBack, $navigateTo } from 'nativescript-vue';

import AdicionarProduto from './views/AdicionarProduto.vue';
import Comanda from './views/Comanda.vue';
import Comandas from './views/Comandas.vue';
import Configuracoes from './views/Configuracoes.vue';
import Fechar from './views/Fechar.vue';
import Login from './views/Login.vue';
import NovaComanda from './views/NovaComanda.vue';

const raiz = { clearHistory: true, animated: false } as const;

export function irParaLogin(): void {
  $navigateTo(Login, raiz);
}

export function irParaComandas(): void {
  $navigateTo(Comandas, raiz);
}

export function irParaConfiguracoes(primeiraVez = false): void {
  $navigateTo(Configuracoes, primeiraVez ? { ...raiz, props: { primeiraVez } } : { props: { primeiraVez } });
}

/** A busca de cliente sai do histórico: o "voltar" da comanda aberta leva à lista. */
export function irParaNovaComanda(): void {
  $navigateTo(NovaComanda, { backstackVisible: false });
}

export function irParaComanda(comandaId: number): void {
  $navigateTo(Comanda, { props: { comandaId } });
}

export function irParaAdicionarProduto(comandaId: number): void {
  $navigateTo(AdicionarProduto, { props: { comandaId } });
}

export function irParaFechar(comandaId: number): void {
  $navigateTo(Fechar, { props: { comandaId } });
}

export function voltar(): void {
  $navigateBack();
}
