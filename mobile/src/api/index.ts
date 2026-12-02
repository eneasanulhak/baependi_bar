import { ArmazenamentoSeguro } from './armazenamentoSeguro';
import { ApiCliente } from './cliente';

/** API de produção (Traefik → nginx → Gunicorn, ver backend/deploy). Configurações pode trocar. */
export const SERVIDOR_PADRAO = 'https://baependi.api.edasolutions.com.br';

/** Instância única do cliente HTTP do app, com o Keystore e o fetch do runtime. */
export const api = new ApiCliente({
  armazenamento: new ArmazenamentoSeguro(),
  fetch: (url, init) => fetch(url, init),
  servidorPadrao: SERVIDOR_PADRAO,
});
