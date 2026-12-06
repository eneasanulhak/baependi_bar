import { ApplicationSettings } from '@nativescript/core';

import type { Armazenamento } from './armazenamento';

/**
 * Armazenamento SEM criptografia (SharedPreferences), só para o NativeScript Preview.
 * O app Preview não traz a biblioteca nativa (Hawk) do @nativescript/secure-storage;
 * num APK de verdade ela existe e este fallback nunca é usado.
 */
export class ArmazenamentoPreview implements Armazenamento {
  async ler(chave: string): Promise<string | null> {
    const valor = ApplicationSettings.getString(chave);
    return valor ? valor : null;
  }

  async gravar(chave: string, valor: string): Promise<void> {
    ApplicationSettings.setString(chave, valor);
  }

  async apagar(chave: string): Promise<void> {
    ApplicationSettings.remove(chave);
  }
}
