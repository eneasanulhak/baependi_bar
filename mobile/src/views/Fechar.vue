<template>
  <Page @navigatedTo="carregarTudo">
    <ActionBar :title="comanda ? `Fechar — ${comanda.cliente.nome}` : 'Fechar comanda'" />
    <GridLayout rows="auto, *, auto">
      <!-- total e quanto falta -->
      <StackLayout row="0">
        <GridLayout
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
        <StackLayout class="faixa">
          <Label
            v-if="resumo && !ehZero(resumo.falta)"
            class="fechar-falta"
            :text="`Falta ${formatarReais(resumo.falta)}`"
          />
          <Label
            v-else-if="resumo && !ehZero(resumo.sobra)"
            class="fechar-sobra"
            :text="`Passou ${formatarReais(resumo.sobra)} do total`"
          />
          <Label
            v-else-if="resumo && partes.length"
            class="fechar-ok"
            text="Valores conferem com o total"
          />
          <Label
            v-if="resumo && !ehZero(resumo.troco)"
            class="fechar-troco"
            :text="`Troco: ${formatarReais(resumo.troco)}`"
          />
        </StackLayout>
      </StackLayout>

      <ScrollView row="1">
        <StackLayout class="lista">
          <!-- partes escolhidas -->
          <StackLayout
            v-for="(parte, i) in partes"
            :key="parte.formaId"
            class="fechar-parte"
          >
            <GridLayout columns="*, 2*, auto">
              <Label
                col="0"
                class="linha-nome"
                :text="parte.forma"
                verticalAlignment="center"
                textWrap="true"
              />
              <TextField
                v-model="parte.valor"
                col="1"
                class="campo"
                hint="Valor"
                keyboardType="number"
              />
              <Button
                col="2"
                class="botao-qtd botao-menos"
                text="✕"
                @tap="remover(i)"
              />
            </GridLayout>
            <GridLayout
              v-if="parte.tipo === 'dinheiro'"
              columns="*, 2*, auto"
            >
              <Label
                col="0"
                class="linha-detalhe"
                text="Entregue"
                verticalAlignment="center"
              />
              <TextField
                v-model="parte.entregue"
                col="1"
                class="campo"
                hint="Opcional, para troco"
                keyboardType="number"
              />
            </GridLayout>
          </StackLayout>

          <!-- formas ainda não usadas -->
          <Label
            class="titulo-grupo"
            :text="partes.length ? 'Dividir com outra forma' : 'Forma de pagamento'"
          />
          <WrapLayout>
            <StackLayout
              v-for="forma in disponiveis"
              :key="forma.id"
              width="50%"
              class="cartao-borda"
              @tap="escolher(forma)"
            >
              <StackLayout class="cartao cartao-produto">
                <Label
                  class="cartao-nome"
                  :text="forma.nome"
                  textWrap="true"
                />
              </StackLayout>
            </StackLayout>
          </WrapLayout>
          <Label
            v-if="carregou && !formas.length"
            class="vazio"
            text="Nenhuma forma de pagamento ativa."
            textWrap="true"
          />
        </StackLayout>
      </ScrollView>

      <StackLayout
        row="2"
        class="rodape"
      >
        <Label
          v-if="erro"
          class="mensagem-erro"
          :text="erro"
          textWrap="true"
        />
        <Label
          v-else-if="resumo?.problema && partes.length"
          class="linha-detalhe"
          :text="resumo.problema"
          textWrap="true"
        />
        <Button
          class="botao botao-principal"
          :text="enviando ? 'Fechando…' : 'Confirmar fechamento'"
          :isEnabled="podeConfirmar"
          @tap="confirmar"
        />
      </StackLayout>
    </GridLayout>
  </Page>
</template>

<script setup lang="ts">
/**
 * Fechamento com uma ou mais formas (FR-011 a FR-013). Cada forma entra uma vez; a primeira já
 * vem com o total e as seguintes com o que falta. O "falta" é recalculado a cada tecla, em
 * centavos inteiros (domain/fechamento.ts). O servidor confere a soma de novo.
 */
import { computed, ref } from 'nativescript-vue';
import { Dialogs } from '@nativescript/core';

import { api } from '~/api';
import { ApiErro } from '~/api/cliente';
import * as formasApi from '~/api/formasPagamento';
import type { Forma } from '~/api/tipos';
import { ehZero, formatarReais } from '~/domain/dinheiro';
import { montarPagamentos, type Parte, resumir, valorSugerido } from '~/domain/fechamento';
import { voltar } from '~/navegacao';
import { COMANDA_FECHADA, useComandas } from '~/stores/comandas';

const props = defineProps<{ comandaId: number }>();

const loja = useComandas();
const formas = ref<Forma[]>([]);
const partes = ref<Parte[]>([]);
const erro = ref('');
const carregou = ref(false);
const enviando = ref(false);

const comanda = computed(() => (loja.atual?.id === props.comandaId ? loja.atual : null));
const disponiveis = computed(() => formas.value.filter((f) => !partes.value.some((p) => p.formaId === f.id)));
const resumo = computed(() => (comanda.value ? resumir(comanda.value.total, partes.value) : null));
const podeConfirmar = computed(
  () => !!comanda.value && comanda.value.status === 'aberta' && !resumo.value?.problema && !enviando.value,
);

async function carregarTudo() {
  try {
    const [, ativas] = await Promise.all([loja.carregar(props.comandaId), formasApi.listar(api)]);
    formas.value = ativas;
    // Forma desativada enquanto a tela estava aberta sai da divisão.
    partes.value = partes.value.filter((p) => ativas.some((f) => f.id === p.formaId));
    erro.value = '';
  } catch (e) {
    erro.value = e instanceof ApiErro ? e.message : 'Não foi possível carregar o fechamento.';
  } finally {
    carregou.value = true;
  }
  if (comanda.value?.status === 'fechada') {
    await avisarJaFechada();
  }
}

function escolher(forma: Forma) {
  if (!comanda.value) return;
  partes.value.push({
    formaId: forma.id,
    forma: forma.nome,
    tipo: forma.tipo,
    valor: valorSugerido(comanda.value.total, partes.value),
    entregue: '',
  });
  erro.value = '';
}

function remover(indice: number) {
  partes.value.splice(indice, 1);
  erro.value = '';
}

async function avisarJaFechada() {
  const c = comanda.value;
  await Dialogs.alert({
    title: 'Comanda já fechada',
    message: c?.fechada_por ? `Esta comanda já foi fechada por ${c.fechada_por}.` : 'Esta comanda já foi fechada.',
    okButtonText: 'OK',
  });
  voltar();
}

async function confirmar() {
  if (!podeConfirmar.value) return;
  enviando.value = true;
  try {
    const fechada = await loja.fechar(props.comandaId, montarPagamentos(partes.value));
    if (fechada.troco && !ehZero(fechada.troco)) {
      await Dialogs.alert({
        title: 'Troco',
        message: `Devolver ${formatarReais(fechada.troco)} ao cliente.`,
        okButtonText: 'OK',
      });
    }
    voltar();
  } catch (e) {
    if (e instanceof ApiErro && e.codigo === COMANDA_FECHADA) {
      await avisarJaFechada();
      return;
    }
    erro.value = e instanceof ApiErro ? e.message : 'Não foi possível fechar a comanda.';
    if (e instanceof ApiErro && ['PAGAMENTO_DIFERENTE_DO_TOTAL', 'FORMA_INATIVA'].includes(e.codigo)) {
      // O total mudou (outro celular lançou item) ou uma forma foi desativada: atualiza a tela.
      const mensagem = erro.value;
      await carregarTudo();
      erro.value = mensagem;
    }
  } finally {
    enviando.value = false;
  }
}
</script>
