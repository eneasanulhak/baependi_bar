<template>
  <Frame>
    <Page actionBarHidden="true">
      <GridLayout>
        <ErroConexao
          v-if="semConexao"
          @tentar="iniciar"
        />
        <ActivityIndicator
          v-else
          busy="true"
        />
      </GridLayout>
    </Page>
  </Frame>
</template>

<script setup lang="ts">
/** Tela de abertura: restaura a sessão e leva a Comandas, ao Login ou às Configurações. */
import { onMounted, ref } from 'nativescript-vue';

import ErroConexao from '~/components/ErroConexao.vue';
import { irParaComandas, irParaConfiguracoes, irParaLogin } from '~/navegacao';
import { useAuth } from '~/stores/auth';

const auth = useAuth();
const semConexao = ref(false);

async function iniciar() {
  semConexao.value = false;
  const resultado = await auth.restaurar();
  if (resultado === 'ok') irParaComandas();
  else if (resultado === 'login') irParaLogin();
  else if (resultado === 'configurar') irParaConfiguracoes(true);
  else semConexao.value = true;
}

onMounted(iniciar);
</script>
