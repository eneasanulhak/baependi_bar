<template>
  <Page @navigatedTo="atualizar">
    <ActionBar :title="comanda ? comanda.cliente.nome : 'Comanda'" />
    <GridLayout rows="auto, *, auto, auto">
      <!-- cabeçalho -->
      <StackLayout
        row="0"
        class="faixa"
      >
        <Label
          v-if="comanda?.cliente.telefone"
          class="linha-detalhe"
          :text="formatarTelefone(comanda.cliente.telefone)"
        />
        <Label
          v-if="comanda"
          class="linha-detalhe"
          :text="`Aberta às ${formatarHora(comanda.aberta_em)}${comanda.aberta_por ? ` por ${comanda.aberta_por}` : ''}`"
        />
        <Label
          v-if="fechada"
          class="etiqueta-fechada"
          :text="textoFechada"
          textWrap="true"
        />
        <Label
          v-if="textoReaberta"
          class="linha-detalhe"
          :text="textoReaberta"
          textWrap="true"
        />
        <Label
          v-if="erro"
          class="mensagem-erro"
          :text="erro"
          textWrap="true"
        />
      </StackLayout>

      <!-- itens -->
      <PullToRefresh
        row="1"
        :refreshing="puxando"
        @refresh="aoPuxar"
      >
        <ScrollView>
          <StackLayout class="lista">
            <Label
              v-if="comanda && !comanda.itens.length"
              class="vazio"
              text="Nenhum item ainda. Toque em Adicionar."
              textWrap="true"
            />
            <GridLayout
              v-for="item in comanda?.itens ?? []"
              :key="item.produto_id"
              columns="*, auto, auto, auto"
              class="linha-item"
            >
              <StackLayout
                col="0"
                verticalAlignment="center"
              >
                <Label
                  class="linha-nome"
                  :text="item.nome"
                  textWrap="true"
                />
                <Label
                  class="linha-detalhe"
                  :text="`${item.quantidade} × ${formatarReais(item.preco_unitario)} = ${formatarReais(item.subtotal)}`"
                />
              </StackLayout>
              <Button
                v-if="!fechada"
                col="1"
                class="botao-qtd botao-menos"
                text="–"
                @tap="menos(item.produto_id)"
              />
              <Label
                col="2"
                class="qtd"
                :text="String(item.quantidade)"
              />
              <Button
                v-if="!fechada"
                col="3"
                class="botao-qtd botao-mais"
                text="+"
                @tap="mais(item.produto_id)"
              />
            </GridLayout>
            <template v-if="fechada && comanda?.pagamentos.length">
              <Label
                class="titulo-grupo"
                text="Pagamentos"
              />
              <GridLayout
                v-for="p in comanda.pagamentos"
                :key="p.forma_pagamento_id"
                columns="*, auto"
                class="linha-pagamento"
              >
                <Label
                  col="0"
                  class="linha-detalhe"
                  :text="p.valor_entregue ? `${p.forma} (entregue ${formatarReais(p.valor_entregue)})` : p.forma"
                  textWrap="true"
                />
                <Label
                  col="1"
                  class="linha-nome"
                  :text="formatarReais(p.valor)"
                />
              </GridLayout>
            </template>
          </StackLayout>
        </ScrollView>
      </PullToRefresh>

      <!-- total fixo -->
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

      <GridLayout
        v-if="comanda && !fechada"
        row="3"
        columns="*, *"
        class="rodape"
      >
        <Button
          col="0"
          class="botao botao-principal"
          text="Adicionar"
          @tap="irParaAdicionarProduto(comanda.id)"
        />
        <Button
          col="1"
          class="botao botao-secundario"
          text="Fechar"
          @tap="irParaFechar(comanda.id)"
        />
      </GridLayout>
      <StackLayout
        v-else-if="comanda && auth.ehDono"
        row="3"
        class="rodape"
      >
        <Button
          class="botao botao-perigo"
          :text="reabrindo ? 'Reabrindo…' : 'Reabrir comanda'"
          :isEnabled="!reabrindo"
          @tap="reabrir"
        />
      </StackLayout>
    </GridLayout>
  </Page>
</template>

<script setup lang="ts">
/**
 * Uma comanda: itens com + e –, total sempre visível. Se o outro celular fechou a comanda,
 * o servidor responde COMANDA_FECHADA e a tela é recarregada com o estado real.
 */
import { computed, ref } from 'nativescript-vue';
import { Dialogs } from '@nativescript/core';

import { ApiErro } from '~/api/cliente';
import { formatarHora } from '~/domain/datas';
import { formatarReais } from '~/domain/dinheiro';
import { formatarTelefone } from '~/domain/telefone';
import { irParaAdicionarProduto, irParaFechar } from '~/navegacao';
import { useAuth } from '~/stores/auth';
import { useComandas } from '~/stores/comandas';

const props = defineProps<{ comandaId: number }>();

const loja = useComandas();
const auth = useAuth();
const erro = ref('');
const puxando = ref(false);
const reabrindo = ref(false);

// A loja guarda a comanda da tela; só mostra se for esta (evita piscar a anterior).
const comanda = computed(() => (loja.atual?.id === props.comandaId ? loja.atual : null));
const fechada = computed(() => comanda.value?.status === 'fechada');
const textoFechada = computed(() => {
  const c = comanda.value;
  if (!c?.fechada_em) return 'Comanda fechada';
  return `Fechada às ${formatarHora(c.fechada_em)}${c.fechada_por ? ` por ${c.fechada_por}` : ''}`;
});
const textoReaberta = computed(() => {
  const c = comanda.value;
  if (!c?.reaberta_em || fechada.value) return '';
  return `Reaberta às ${formatarHora(c.reaberta_em)}${c.reaberta_por ? ` por ${c.reaberta_por}` : ''}`;
});

function mostrarErro(e: unknown, padrao: string) {
  erro.value = e instanceof ApiErro ? e.message : padrao;
}

async function atualizar() {
  try {
    await loja.carregar(props.comandaId);
    erro.value = '';
  } catch (e) {
    mostrarErro(e, 'Não foi possível carregar a comanda.');
  }
}

async function aoPuxar() {
  puxando.value = true;
  try {
    await atualizar();
  } finally {
    puxando.value = false;
  }
}

async function mais(produtoId: number) {
  try {
    await loja.mais(produtoId);
    erro.value = '';
  } catch (e) {
    mostrarErro(e, 'Não foi possível somar o item.');
  }
}

async function menos(produtoId: number) {
  try {
    await loja.menos(produtoId);
    erro.value = '';
  } catch (e) {
    mostrarErro(e, 'Não foi possível tirar o item.');
  }
}

/** Só dono (FR-014): estorna os pagamentos e volta a aceitar itens. */
async function reabrir() {
  const c = comanda.value;
  if (!c) return;
  const ok = await Dialogs.confirm({
    title: 'Reabrir comanda',
    message: `Reabrir a comanda de ${c.cliente.nome}? Os pagamentos registrados serão estornados.`,
    okButtonText: 'Reabrir',
    cancelButtonText: 'Cancelar',
  });
  if (!ok) return;
  reabrindo.value = true;
  try {
    await loja.reabrir(c.id);
    erro.value = '';
  } catch (e) {
    mostrarErro(e, 'Não foi possível reabrir a comanda.');
    await loja.carregar(c.id).catch(() => undefined);
  } finally {
    reabrindo.value = false;
  }
}
</script>
