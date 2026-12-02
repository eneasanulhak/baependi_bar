<template>
  <Page actionBarHidden="false">
    <ActionBar title="Configurações" />
    <ScrollView>
      <StackLayout class="formulario">
        <Label
          class="rotulo"
          text="Endereço do servidor"
        />
        <TextField
          v-model="endereco"
          class="campo"
          hint="baependi.api.edasolutions.com.br"
          keyboardType="url"
          autocapitalizationType="none"
          autocorrect="false"
          returnKeyType="done"
          @returnPress="salvar"
        />
        <Label
          v-if="mensagem"
          :class="ok ? 'mensagem-ok' : 'mensagem-erro'"
          :text="mensagem"
          textWrap="true"
        />
        <Button
          class="botao botao-principal"
          text="Salvar e testar"
          :isEnabled="!ocupado"
          @tap="salvar"
        />
      </StackLayout>
    </ScrollView>
  </Page>
</template>

<script setup lang="ts">
/** Endereço do servidor da API, guardado no armazenamento seguro (FR-036). */
import { onMounted, ref } from 'nativescript-vue';

import { api } from '~/api';
import { ApiErro } from '~/api/cliente';
import { irParaLogin } from '~/navegacao';

const props = withDefaults(defineProps<{ primeiraVez?: boolean }>(), { primeiraVez: false });

const endereco = ref('');
const mensagem = ref('');
const ok = ref(false);
const ocupado = ref(false);

onMounted(async () => {
  endereco.value = (await api.servidor()) ?? '';
});

async function salvar() {
  if (!endereco.value.trim()) {
    ok.value = false;
    mensagem.value = 'Informe o endereço do servidor.';
    return;
  }
  ocupado.value = true;
  mensagem.value = '';
  try {
    await api.definirServidor(endereco.value);
    endereco.value = (await api.servidor()) ?? '';
    await api.get('/health', { autenticado: false });
    ok.value = true;
    mensagem.value = 'Servidor encontrado.';
    if (props.primeiraVez || !(await api.temSessao())) {
      irParaLogin();
    }
  } catch (erro) {
    ok.value = false;
    mensagem.value =
      erro instanceof ApiErro ? erro.message : 'Não foi possível falar com esse endereço.';
  } finally {
    ocupado.value = false;
  }
}
</script>
