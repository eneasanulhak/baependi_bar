<template>
  <GridLayout
    v-if="visivel"
    class="aviso"
    columns="*, auto"
    verticalAlignment="bottom"
  >
    <Label
      col="0"
      class="aviso-texto"
      :text="texto"
      textWrap="true"
    />
    <Button
      v-if="acao"
      col="1"
      class="aviso-acao"
      :text="acao"
      @tap="executar"
    />
  </GridLayout>
</template>

<script setup lang="ts">
/**
 * Aviso temporário no rodapé da tela, com uma ação opcional (ex.: "Desfazer", FR-009).
 * Use dentro de um GridLayout que ocupa a página, na mesma célula do conteúdo.
 */
import { onBeforeUnmount, ref, watch } from 'nativescript-vue';

const props = withDefaults(
  defineProps<{ texto: string; acao?: string; duracaoMs?: number; chave?: number }>(),
  { acao: '', duracaoMs: 5000, chave: 0 },
);
const emit = defineEmits<{ acao: []; fechou: [] }>();

const visivel = ref(false);
let timer: ReturnType<typeof setTimeout> | undefined;

function mostrar() {
  clearTimeout(timer);
  visivel.value = Boolean(props.texto);
  if (visivel.value) {
    timer = setTimeout(fechar, props.duracaoMs);
  }
}

function fechar() {
  clearTimeout(timer);
  visivel.value = false;
  emit('fechou');
}

function executar() {
  emit('acao');
  fechar();
}

// `chave` muda a cada aviso novo, mesmo com o mesmo texto: reinicia o prazo.
watch(() => [props.texto, props.chave], mostrar, { immediate: true });
onBeforeUnmount(() => clearTimeout(timer));
</script>
