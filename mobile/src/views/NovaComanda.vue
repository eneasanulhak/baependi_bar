<template>
  <Page>
    <ActionBar title="Nova comanda" />
    <GridLayout rows="auto, *">
      <StackLayout
        row="0"
        class="formulario-topo"
      >
        <TextField
          v-model="termo"
          class="campo"
          hint="Nome do cliente"
          autocapitalizationType="words"
          autocorrect="false"
          returnKeyType="search"
          @textChange="aoDigitar"
          @loaded="focar"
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
          <!-- resultados da busca -->
          <GridLayout
            v-for="c in resultados"
            :key="c.id"
            columns="*, auto"
            class="linha-cliente"
            :isEnabled="!ocupado"
            @tap="escolher(c)"
          >
            <StackLayout col="0">
              <Label
                class="linha-nome"
                :text="c.nome"
                textWrap="true"
              />
              <Label
                v-if="c.telefone"
                class="linha-detalhe"
                :text="formatarTelefone(c.telefone)"
              />
            </StackLayout>
            <Label
              v-if="c.comanda_aberta_id"
              col="1"
              class="etiqueta-aberta"
              text="comanda aberta"
            />
          </GridLayout>

          <Label
            v-if="buscando"
            class="linha-detalhe centro"
            text="Buscando…"
          />
          <Label
            v-else-if="podeCadastrar && buscou && !resultados.length"
            class="linha-detalhe centro"
            text="Nenhum cliente com esse nome."
          />

          <!-- cadastro na hora -->
          <Button
            v-if="podeCadastrar && !cadastrando"
            class="botao botao-secundario"
            :text="`+ Cadastrar “${termoLimpo}”`"
            @tap="iniciarCadastro"
          />
          <StackLayout
            v-if="cadastrando"
            class="cadastro"
          >
            <Label
              class="rotulo"
              text="Nome"
            />
            <TextField
              v-model="novoNome"
              class="campo"
              autocapitalizationType="words"
              autocorrect="false"
            />
            <Label
              class="rotulo"
              text="Telefone (opcional)"
            />
            <TextField
              v-model="novoTelefone"
              class="campo"
              keyboardType="phone"
              hint="(35) 99999-0000"
              returnKeyType="done"
              @returnPress="cadastrarEAbrir"
            />
            <Button
              class="botao botao-principal"
              :text="ocupado ? 'Abrindo…' : 'Cadastrar e abrir comanda'"
              :isEnabled="!ocupado"
              @tap="cadastrarEAbrir"
            />
            <Button
              class="botao botao-secundario"
              text="Cancelar"
              @tap="cadastrando = false"
            />
          </StackLayout>
        </StackLayout>
      </ScrollView>
    </GridLayout>
  </Page>
</template>

<script setup lang="ts">
/**
 * Abrir comanda: busca o cliente a partir de 2 letras (debounce de 300 ms) ou cadastra na hora.
 * Cliente com comanda aberta leva direto a ela (FR-021); COMANDA_JA_ABERTA abre a existente.
 */
import { computed, onBeforeUnmount, ref } from 'nativescript-vue';
import type { TextField } from '@nativescript/core';

import { api } from '~/api';
import { ApiErro } from '~/api/cliente';
import * as clientesApi from '~/api/clientes';
import type { ClienteBusca } from '~/api/tipos';
import { criarBuscaComDebounce } from '~/domain/debounce';
import { formatarTelefone } from '~/domain/telefone';
import { irParaComanda } from '~/navegacao';
import { useComandas } from '~/stores/comandas';

const loja = useComandas();

const termo = ref('');
const resultados = ref<ClienteBusca[]>([]);
const buscando = ref(false);
const buscou = ref(false);
const erro = ref('');
const ocupado = ref(false);
const cadastrando = ref(false);
const novoNome = ref('');
const novoTelefone = ref('');

const termoLimpo = computed(() => termo.value.trim().replace(/\s+/g, ' '));
const podeCadastrar = computed(() => termoLimpo.value.length >= clientesApi.MINIMO_BUSCA);

const busca = criarBuscaComDebounce<ClienteBusca[]>({
  buscar: (t) => clientesApi.buscar(api, t),
  aoResultado: (lista) => {
    resultados.value = lista;
    buscou.value = true;
    erro.value = '';
  },
  aoErro: (e) => {
    erro.value = mensagem(e, 'Não foi possível buscar os clientes.');
  },
  aoOcupado: (sim) => {
    buscando.value = sim;
  },
});

onBeforeUnmount(() => busca.cancelar());

function focar(args: { object: TextField }) {
  setTimeout(() => args.object.focus(), 100);
}

function aoDigitar() {
  buscou.value = false;
  if (!podeCadastrar.value) {
    busca.cancelar();
    resultados.value = [];
    return;
  }
  busca.agendar(termoLimpo.value);
}

function mensagem(e: unknown, padrao: string): string {
  if (!(e instanceof ApiErro)) return padrao;
  const campos = e.extras.campos as Record<string, string[]> | undefined;
  const detalhe = campos ? Object.values(campos).flat().join(' ') : '';
  return detalhe && e.codigo === 'DADOS_INVALIDOS' ? `${e.message} ${detalhe}` : e.message;
}

async function escolher(cliente: ClienteBusca) {
  if (cliente.comanda_aberta_id) {
    irParaComanda(cliente.comanda_aberta_id);
    return;
  }
  await abrir({ cliente_id: cliente.id });
}

function iniciarCadastro() {
  novoNome.value = termoLimpo.value;
  novoTelefone.value = '';
  erro.value = '';
  cadastrando.value = true;
}

async function cadastrarEAbrir() {
  if (!novoNome.value.trim()) {
    erro.value = 'Informe o nome do cliente.';
    return;
  }
  await abrir({ cliente_nome: novoNome.value.trim(), cliente_telefone: novoTelefone.value.trim() || null });
}

async function abrir(dados: Parameters<typeof loja.abrir>[0]) {
  if (ocupado.value) return;
  ocupado.value = true;
  erro.value = '';
  try {
    const comanda = await loja.abrir(dados);
    irParaComanda(comanda.id);
  } catch (e) {
    erro.value = mensagem(e, 'Não foi possível abrir a comanda.');
  } finally {
    ocupado.value = false;
  }
}
</script>
