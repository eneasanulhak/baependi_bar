/**
 * Onde o app guarda a sessão e o endereço do servidor (FR-036).
 * A interface permite testar o cliente HTTP sem o runtime do NativeScript; a versão real,
 * com o Android Keystore, está em armazenamentoSeguro.ts.
 */

export interface Armazenamento {
  ler(chave: string): Promise<string | null>;
  gravar(chave: string, valor: string): Promise<void>;
  apagar(chave: string): Promise<void>;
}

export const CHAVES = {
  servidor: 'servidor_url',
  access: 'access_token',
  refresh: 'refresh_token',
} as const;

/** Armazenamento em memória, para testes. */
export class ArmazenamentoMemoria implements Armazenamento {
  readonly dados = new Map<string, string>();

  async ler(chave: string): Promise<string | null> {
    return this.dados.get(chave) ?? null;
  }

  async gravar(chave: string, valor: string): Promise<void> {
    this.dados.set(chave, valor);
  }

  async apagar(chave: string): Promise<void> {
    this.dados.delete(chave);
  }
}
