<template>
  <Page @navigatedTo="atualizar">
    <ActionBar title="Comandas">
      <ActionItem
        text="Atualizar"
        android.position="popup"
        @tap="atualizar"
      />
      <ActionItem
        text="Configurações"
        android.position="popup"
        @tap="irParaConfiguracoes()"
      />
      <ActionItem
        text="Sair"
        android.position="popup"
        @tap="sair"
      />
    </ActionBar>
    <GridLayout rows="auto, *, auto">
      <Label
        v-if="erro"
        row="0"
        class="mensagem-erro faixa"
        :text="erro"
        textWrap="true"
      />
      <PullToRefresh
        row="1"
        :refreshing="puxando"
        @refresh="aoPuxar"
      >
        <ScrollView>
          <StackLayout class="lista">
            <Label
              v-if="!loja.abertas.length && carregou"
              class="vazio"
              text="Nenhuma comanda aberta."
              textWrap="true"
            />
            <WrapLayout>
              <StackLayout
                v-for="c in loja.abertas"
                :key="c.id"
                width="50%"
                class="cartao-borda"
                @tap="irParaComanda(c.id)"
              >
                <StackLayout class="cartao">
                  <Label
                    class="cartao-nome"
                    :text="c.cliente.nome"
                    textWrap="true"
                    maxLines="2"
                  />
                  <Label
                    class="cartao-total"
                    :text="formatarReais(c.total)"
                  />
                  <Label
                    class="cartao-detalhe"
                    :text="`desde ${formatarHora(c.aberta_em)}`"
                  />
                </StackLayout>
              </StackLayout>
            </WrapLayout>
          </StackLayout>
        </ScrollView>
      </PullToRefresh>
      <Button
        row="2"
        class="botao botao-principal botao-rodape"
        text="+ Nova comanda"
        @tap="irParaNovaComanda"
      />
    </GridLayout>
  </Page>
</template>

<script setup lang="ts">
/** Comandas abertas em cartões grandes; recarrega ao voltar à tela e ao puxar (FR-010). */
import { ref } from 'nativescript-vue';

import { ApiErro } from '~/api/cliente';
import { formatarHora } from '~/domain/datas';
import { formatarReais } from '~/domain/dinheiro';
import { irParaComanda, irParaConfiguracoes, irParaLogin, irParaNovaComanda } from '~/navegacao';
import { useAuth } from '~/stores/auth';
import { useComandas } from '~/stores/comandas';

const auth = useAuth();
const loja = useComandas();
const erro = ref('');
const puxando = ref(false);
const carregou = ref(false);

async function atualizar() {
  try {
    await loja.carregarAbertas();
    erro.value = '';
    carregou.value = true;
  } catch (e) {
    erro.value = e instanceof ApiErro ? e.message : 'Não foi possível carregar as comandas.';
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

async function sair() {
  await auth.sair();
  irParaLogin();
}
</script>
