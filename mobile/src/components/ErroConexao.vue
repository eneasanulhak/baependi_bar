<template>
  <StackLayout class="erro-conexao">
    <Label
      class="erro-conexao-titulo"
      text="Sem conexão"
    />
    <Label
      class="erro-conexao-texto"
      :text="mensagem"
      textWrap="true"
    />
    <Button
      class="botao botao-principal"
      text="Tentar de novo"
      @tap="emit('tentar')"
    />
  </StackLayout>
</template>

<script setup lang="ts">
/** Mensagem clara de falta de conexão; nada é dado como concluído (FR-043). */
withDefaults(defineProps<{ mensagem?: string }>(), {
  mensagem: 'Não foi possível falar com o servidor. Confira a internet do celular. Nada foi registrado.',
});
const emit = defineEmits<{ tentar: [] }>();
</script>
