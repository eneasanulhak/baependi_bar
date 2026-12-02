<template>
  <Page actionBarHidden="true">
    <ScrollView>
      <StackLayout class="formulario login">
        <Label
          class="titulo-app"
          text="Bar Baependi"
        />
        <Label
          class="rotulo"
          text="Usuário"
        />
        <TextField
          v-model="usuario"
          class="campo"
          autocapitalizationType="none"
          autocorrect="false"
          returnKeyType="next"
        />
        <Label
          class="rotulo"
          text="Senha"
        />
        <TextField
          v-model="senha"
          class="campo"
          secure="true"
          returnKeyType="go"
          @returnPress="entrar"
        />
        <Label
          v-if="erro"
          class="mensagem-erro"
          :text="erro"
          textWrap="true"
        />
        <Button
          class="botao botao-principal"
          :text="ocupado ? 'Entrando…' : 'Entrar'"
          :isEnabled="!ocupado"
          @tap="entrar"
        />
        <Button
          class="botao botao-secundario"
          text="Configurar servidor"
          @tap="irParaConfiguracoes()"
        />
      </StackLayout>
    </ScrollView>
  </Page>
</template>

<script setup lang="ts">
import { ref } from 'nativescript-vue';

import { ApiErro } from '~/api/cliente';
import { irParaComandas, irParaConfiguracoes } from '~/navegacao';
import { useAuth } from '~/stores/auth';

const auth = useAuth();
const usuario = ref('');
const senha = ref('');
const erro = ref('');
const ocupado = ref(false);

async function entrar() {
  if (!usuario.value.trim() || !senha.value) {
    erro.value = 'Informe usuário e senha.';
    return;
  }
  ocupado.value = true;
  erro.value = '';
  try {
    await auth.entrar(usuario.value, senha.value);
    senha.value = '';
    irParaComandas();
  } catch (e) {
    erro.value = e instanceof ApiErro ? e.message : 'Não foi possível entrar. Tente de novo.';
  } finally {
    ocupado.value = false;
  }
}
</script>
