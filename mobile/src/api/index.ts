import type { Armazenamento } from './armazenamento';
import { ArmazenamentoPreview } from './armazenamentoPreview';
import { ArmazenamentoSeguro } from './armazenamentoSeguro';
import { ApiCliente } from './cliente';

/** API de produção (Traefik → nginx → Gunicorn, ver backend/deploy). Configurações pode trocar. */
export const SERVIDOR_PADRAO = 'https://baependi.api.edasolutions.com.br';

/**
 * Keystore quando a biblioteca nativa existe (APK). No NativeScript Preview ela não vem
 * no app, o construtor lança e o app cairia ao abrir; aí usa o armazenamento sem criptografia.
 */
function criarArmazenamento(): Armazenamento {
  try {
    return new ArmazenamentoSeguro();
  } catch (erro) {
    console.warn('[armazenamento] secure-storage indisponível, usando ApplicationSettings (só Preview):', erro);
    return new ArmazenamentoPreview();
  }
}

/** Instância única do cliente HTTP do app, com o Keystore e o fetch do runtime. */
export const api = new ApiCliente({
  armazenamento: criarArmazenamento(),
  fetch: (url, init) => fetch(url, init),
  servidorPadrao: SERVIDOR_PADRAO,
});
