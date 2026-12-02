<template>
  <Page @navigatedTo="carregarProdutos">
    <ActionBar :title="comanda ? `Adicionar — ${comanda.cliente.nome}` : 'Adicionar'" />
    <GridLayout rows="auto, *, auto">
      <StackLayout
        row="0"
        class="formulario-topo"
      >
        <TextField
          v-model="termo"
          class="campo"
          hint="Buscar produto"
          autocorrect="false"
          returnKeyType="search"
        />
        <Label
          v-if="erro"
          class="mensagem-erro"
          :text="erro"
          textWrap="true"
        />
      </StackLayout>

      <ScrollView row="1">
        <StackLayout class="lista">
          <template
            v-for="grupo in grupos"
            :key="grupo.titulo"
          >
            <Label
              class="titulo-grupo"
              :text="grupo.titulo"
            />
            <WrapLayout>
              <StackLayout
                v-for="p in grupo.produtos"
                :key="`${grupo.titulo}-${p.id}`"
                width="50%"
                class="cartao-borda"
                @tap="adicionar(p)"
              >
                <StackLayout class="cartao cartao-produto">
                  <Label
                    class="cartao-nome"
                    :text="p.nome"
                    textWrap="true"
                    maxLines="2"
                  />
                  <Label
                    class="cartao-detalhe"
                    :text="formatarReais(p.preco)"
                  />
                  <Label
                    v-if="quantidadeNaComanda(p.id)"
                    class="cartao-qtd"
                    :text="`na comanda: ${quantidadeNaComanda(p.id)}`"
                  />
                </StackLayout>
              </StackLayout>
            </WrapLayout>
          </template>
          <Label
            v-if="carregou && !grupos.length"
            class="vazio"
            :text="termo.trim() ? 'Nenhum produto com esse nome.' : 'Nenhum produto cadastrado.'"
            textWrap="true"
          />
        </StackLayout>
      </ScrollView>

      <GridLayout
        row="2"
        columns="*, auto"
        class="barra-total"
      >
        <Label
          col="0"
          class="barra-total-rotulo"
          text="Total"
        />
        <Label
          col="1"
          class="barra-total-valor"
          :text="comanda ? formatarReais(comanda.total) : '—'"
        />
      </GridLayout>

      <Aviso
        row="0"
        rowSpan="3"
        :texto="aviso.texto"
        :acao="aviso.acao"
        :chave="aviso.chave"
        @acao="desfazer"
      />
    </GridLayout>
  </Page>
</template>

<script setup lang="ts">
/**
 * Lançar consumo: cada toque soma 1 unidade e mostra "Desfazer" por 5 s (FR-009, SC-001).
 * Mais vendidos no topo; a busca filtra no aparelho todos os produtos ativos, sem esperar a rede.
 */
import { computed, reactive, ref } from 'nativescript-vue';

import { api } from '~/api';
import { ApiErro } from '~/api/cliente';
import * as produtosApi from '~/api/produtos';
import type { Produto } from '~/api/tipos';
import Aviso from '~/components/Aviso.vue';
import { formatarReais } from '~/domain/dinheiro';
import { filtrarPorNome } from '~/domain/texto';
import { useComandas } from '~/stores/comandas';

const props = defineProps<{ comandaId: number }>();

const loja = useComandas();
const termo = ref('');
const erro = ref('');
const carregou = ref(false);
const todos = ref<Produto[]>([]);
const maisVendidos = ref<Produto[]>([]);
const aviso = reactive({ texto: '', acao: '', chave: 0, produtoId: 0 });

const comanda = computed(() => (loja.atual?.id === props.comandaId ? loja.atual : null));

const grupos = computed(() => {
  if (termo.value.trim()) {
    const achados = filtrarPorNome(todos.value, termo.value);
    return achados.length ? [{ titulo: 'Resultado', produtos: achados }] : [];
  }
  const lista: { titulo: string; produtos: Produto[] }[] = [];
  if (maisVendidos.value.length) {
    lista.push({ titulo: 'Mais vendidos', produtos: maisVendidos.value });
  }
  const porCategoria = new Map<string, Produto[]>();
  for (const p of todos.value) {
    const grupo = porCategoria.get(p.categoria) ?? [];
    grupo.push(p);
    porCategoria.set(p.categoria, grupo);
  }
  for (const [categoria, produtos] of porCategoria) {
    lista.push({ titulo: categoria, produtos });
  }
  return lista;
});

function quantidadeNaComanda(produtoId: number): number {
  return comanda.value?.itens.find((i) => i.produto_id === produtoId)?.quantidade ?? 0;
}

function mostrarErro(e: unknown, padrao: string) {
  erro.value = e instanceof ApiErro ? e.message : padrao;
}

async function carregarProdutos() {
  try {
    const [lista, vendidos] = await Promise.all([produtosApi.listar(api), produtosApi.maisVendidos(api)]);
    todos.value = lista;
    maisVendidos.value = vendidos;
    carregou.value = true;
    erro.value = '';
    if (!comanda.value) await loja.carregar(props.comandaId);
  } catch (e) {
    mostrarErro(e, 'Não foi possível carregar os produtos.');
  }
}

function avisar(texto: string, produtoId = 0) {
  aviso.texto = texto;
  aviso.acao = produtoId ? 'Desfazer' : '';
  aviso.produtoId = produtoId;
  aviso.chave += 1;
}

async function adicionar(produto: Produto) {
  try {
    await loja.adicionar(produto.id);
    erro.value = '';
    avisar(`+1 ${produto.nome}`, produto.id);
  } catch (e) {
    mostrarErro(e, `Não foi possível adicionar ${produto.nome}.`);
  }
}

async function desfazer() {
  const produtoId = aviso.produtoId;
  if (!produtoId) return;
  try {
    await loja.desfazer(produtoId);
    erro.value = '';
    avisar('Desfeito.');
  } catch (e) {
    mostrarErro(e, 'Não foi possível desfazer.');
  }
}
</script>
