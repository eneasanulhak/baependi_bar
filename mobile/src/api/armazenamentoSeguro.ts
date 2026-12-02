import { SecureStorage } from '@nativescript/secure-storage';

import type { Armazenamento } from './armazenamento';

/** Armazenamento no Android Keystore, via @nativescript/secure-storage. */
export class ArmazenamentoSeguro implements Armazenamento {
  private readonly storage = new SecureStorage();

  async ler(chave: string): Promise<string | null> {
    const valor = await this.storage.get({ key: chave });
    return typeof valor === 'string' && valor !== '' ? valor : null;
  }

  async gravar(chave: string, valor: string): Promise<void> {
    await this.storage.set({ key: chave, value: valor });
  }

  async apagar(chave: string): Promise<void> {
    await this.storage.remove({ key: chave });
  }
}
