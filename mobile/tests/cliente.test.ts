import { beforeEach, describe, expect, it, vi } from 'vitest';

import { ArmazenamentoMemoria, CHAVES } from '../src/api/armazenamento';
import {
  ApiCliente,
  ApiErro,
  normalizarServidor,
  type FuncaoFetch,
  type RespostaHttp,
} from '../src/api/cliente';

type Chamada = { url: string; method: string; headers: Record<string, string>; body?: string };

function resposta(status: number, corpo?: unknown): RespostaHttp {
  return {
    status,
    text: async () => (corpo === undefined ? '' : typeof corpo === 'string' ? corpo : JSON.stringify(corpo)),
  };
}

let armazenamento: ArmazenamentoMemoria;
let chamadas: Chamada[];

function montar(responder: (c: Chamada) => RespostaHttp | Promise<RespostaHttp>, timeoutMs = 1000) {
  const fetch: FuncaoFetch = async (url, init) => {
    const chamada = { url, ...init };
    chamadas.push(chamada);
    return responder(chamada);
  };
  return new ApiCliente({ armazenamento, fetch, timeoutMs });
}

beforeEach(async () => {
  armazenamento = new ArmazenamentoMemoria();
  chamadas = [];
  await armazenamento.gravar(CHAVES.servidor, 'https://bar.exemplo');
  await armazenamento.gravar(CHAVES.access, 'access-1');
  await armazenamento.gravar(CHAVES.refresh, 'refresh-1');
});

describe('ApiCliente', () => {
  it('envia Bearer e devolve o JSON', async () => {
    const api = montar(() => resposta(200, { id: 1 }));
    await expect(api.get('/comandas/1')).resolves.toEqual({ id: 1 });
    expect(chamadas[0].url).toBe('https://bar.exemplo/api/comandas/1');
    expect(chamadas[0].headers.Authorization).toBe('Bearer access-1');
  });

  it('envia corpo em JSON', async () => {
    const api = montar(() => resposta(201, {}));
    await api.post('/comandas', { cliente_id: 7 });
    expect(chamadas[0].method).toBe('POST');
    expect(chamadas[0].headers['Content-Type']).toBe('application/json');
    expect(chamadas[0].body).toBe('{"cliente_id":7}');
  });

  it('resposta 204 vira undefined', async () => {
    const api = montar(() => resposta(204));
    await expect(api.post('/auth/logout')).resolves.toBeUndefined();
  });

  it('erro da API vira ApiErro com código e extras', async () => {
    const api = montar(() =>
      resposta(409, { erro: 'Já tem comanda aberta.', codigo: 'COMANDA_JA_ABERTA', comanda_id: 42 }),
    );
    const erro = (await api.post('/comandas', {}).catch((e: unknown) => e)) as ApiErro;
    expect(erro).toBeInstanceOf(ApiErro);
    expect(erro.codigo).toBe('COMANDA_JA_ABERTA');
    expect(erro.message).toBe('Já tem comanda aberta.');
    expect(erro.status).toBe(409);
    expect(erro.extras).toEqual({ comanda_id: 42 });
  });

  it('falha de rede vira SEM_CONEXAO', async () => {
    const api = montar(() => {
      throw new TypeError('Network request failed');
    });
    await expect(api.get('/comandas')).rejects.toMatchObject({ codigo: 'SEM_CONEXAO' });
  });

  it('servidor que não responde no prazo vira SEM_CONEXAO', async () => {
    const api = montar(() => new Promise<RespostaHttp>(() => {}), 20);
    await expect(api.get('/comandas')).rejects.toMatchObject({ codigo: 'SEM_CONEXAO' });
  });

  it('resposta que não é JSON (ex.: página de erro do Nginx)', async () => {
    const api = montar(() => resposta(502, '<html>Bad Gateway</html>'));
    await expect(api.get('/comandas')).rejects.toMatchObject({ codigo: 'RESPOSTA_INVALIDA', status: 502 });
  });

  it('sem servidor configurado', async () => {
    await armazenamento.apagar(CHAVES.servidor);
    const api = montar(() => resposta(200, {}));
    await expect(api.get('/comandas')).rejects.toMatchObject({ codigo: 'SERVIDOR_NAO_CONFIGURADO' });
    expect(chamadas).toHaveLength(0);
  });

  it('sem servidor configurado usa o padrão do app', async () => {
    await armazenamento.apagar(CHAVES.servidor);
    const api = new ApiCliente({
      armazenamento,
      fetch: async (url, init) => {
        chamadas.push({ url, ...init });
        return resposta(200, { status: 'ok' });
      },
      servidorPadrao: 'baependi.api.edasolutions.com.br/',
    });
    expect(await api.servidor()).toBe('https://baependi.api.edasolutions.com.br');
    await api.get('/health', { autenticado: false });
    expect(chamadas[0].url).toBe('https://baependi.api.edasolutions.com.br/api/health');

    await api.definirServidor('outro.exemplo');
    expect(await api.servidor()).toBe('https://outro.exemplo');
  });

  it('renova o access expirado e repete a requisição', async () => {
    const api = montar((c) => {
      if (c.url.endsWith('/auth/refresh')) {
        expect(c.headers.Authorization).toBe('Bearer refresh-1');
        return resposta(200, { access_token: 'access-2', refresh_token: 'refresh-2' });
      }
      if (c.headers.Authorization === 'Bearer access-1') {
        return resposta(401, { erro: 'Sessão expirada.', codigo: 'TOKEN_EXPIRADO' });
      }
      return resposta(200, { ok: true });
    });
    await expect(api.get('/comandas')).resolves.toEqual({ ok: true });
    expect(chamadas.map((c) => c.url.replace('https://bar.exemplo/api', ''))).toEqual([
      '/comandas',
      '/auth/refresh',
      '/comandas',
    ]);
    expect(await armazenamento.ler(CHAVES.access)).toBe('access-2');
    expect(await armazenamento.ler(CHAVES.refresh)).toBe('refresh-2');
  });

  it('requisições simultâneas com access vencido fazem uma única renovação', async () => {
    const api = montar(async (c) => {
      if (c.url.endsWith('/auth/refresh')) {
        await new Promise((r) => setTimeout(r, 10));
        return resposta(200, { access_token: 'access-2', refresh_token: 'refresh-2' });
      }
      if (c.headers.Authorization === 'Bearer access-1') {
        return resposta(401, { erro: 'Sessão expirada.', codigo: 'TOKEN_EXPIRADO' });
      }
      return resposta(200, { url: c.url });
    });
    await Promise.all([api.get('/a'), api.get('/b'), api.get('/c')]);
    expect(chamadas.filter((c) => c.url.endsWith('/auth/refresh'))).toHaveLength(1);
  });

  it('se a renovação falha, limpa a sessão e avisa', async () => {
    const api = montar((c) =>
      c.url.endsWith('/auth/refresh')
        ? resposta(401, { erro: 'Sessão encerrada.', codigo: 'NAO_AUTENTICADO' })
        : resposta(401, { erro: 'Sessão expirada.', codigo: 'TOKEN_EXPIRADO' }),
    );
    const saiu = vi.fn();
    api.aoEncerrarSessao(saiu);
    await expect(api.get('/comandas')).rejects.toMatchObject({ codigo: 'SESSAO_ENCERRADA' });
    expect(saiu).toHaveBeenCalledOnce();
    expect(await armazenamento.ler(CHAVES.access)).toBeNull();
    expect(await armazenamento.ler(CHAVES.refresh)).toBeNull();
    expect(await armazenamento.ler(CHAVES.servidor)).toBe('https://bar.exemplo');
  });

  it('sem rede na renovação mantém a sessão', async () => {
    const api = montar((c) => {
      if (c.url.endsWith('/auth/refresh')) throw new TypeError('offline');
      return resposta(401, { erro: 'Sessão expirada.', codigo: 'TOKEN_EXPIRADO' });
    });
    await expect(api.get('/comandas')).rejects.toMatchObject({ codigo: 'SEM_CONEXAO' });
    expect(await armazenamento.ler(CHAVES.refresh)).toBe('refresh-1');
  });

  it('usuário desativado encerra a sessão', async () => {
    const api = montar(() => resposta(401, { erro: 'Sessão encerrada.', codigo: 'USUARIO_INATIVO' }));
    const saiu = vi.fn();
    api.aoEncerrarSessao(saiu);
    await expect(api.get('/comandas')).rejects.toMatchObject({ codigo: 'USUARIO_INATIVO' });
    expect(saiu).toHaveBeenCalledOnce();
    expect(await api.temSessao()).toBe(false);
  });

  it('login (não autenticado) não manda Bearer nem tenta renovar', async () => {
    const api = montar(() =>
      resposta(401, { erro: 'Usuário ou senha incorretos.', codigo: 'CREDENCIAIS_INVALIDAS' }),
    );
    await expect(
      api.post('/auth/login', { usuario: 'ana', senha: 'x' }, { autenticado: false }),
    ).rejects.toMatchObject({ codigo: 'CREDENCIAIS_INVALIDAS' });
    expect(chamadas).toHaveLength(1);
    expect(chamadas[0].headers.Authorization).toBeUndefined();
  });
});

describe('normalizarServidor', () => {
  it('aceita o endereço como a pessoa digita', () => {
    expect(normalizarServidor('baependi.edasolutions.com.br')).toBe('https://baependi.edasolutions.com.br');
    expect(normalizarServidor(' https://bar.exemplo/api/ ')).toBe('https://bar.exemplo');
    expect(normalizarServidor('http://192.168.0.10:5000')).toBe('http://192.168.0.10:5000');
  });
});
