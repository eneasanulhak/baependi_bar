import { beforeEach, describe, expect, it } from 'vitest';

import { ArmazenamentoMemoria, CHAVES } from '../src/api/armazenamento';
import { ApiCliente, ApiErro, type FuncaoFetch } from '../src/api/cliente';
import * as clientes from '../src/api/clientes';
import * as comandas from '../src/api/comandas';
import * as produtos from '../src/api/produtos';

type Chamada = { url: string; method: string; body?: string };

let chamadas: Chamada[];
let api: ApiCliente;
let proxima: { status: number; corpo: unknown };

beforeEach(async () => {
  chamadas = [];
  proxima = { status: 200, corpo: [] };
  const armazenamento = new ArmazenamentoMemoria();
  await armazenamento.gravar(CHAVES.servidor, 'https://bar.exemplo');
  await armazenamento.gravar(CHAVES.access, 'a');
  await armazenamento.gravar(CHAVES.refresh, 'r');
  const fetch: FuncaoFetch = async (url, init) => {
    chamadas.push({ url, method: init.method, body: init.body });
    return { status: proxima.status, text: async () => JSON.stringify(proxima.corpo) };
  };
  api = new ApiCliente({ armazenamento, fetch });
});

const base = 'https://bar.exemplo/api';

describe('api de clientes', () => {
  it('não vai ao servidor com menos de 2 letras', async () => {
    await expect(clientes.buscar(api, ' j ')).resolves.toEqual([]);
    expect(chamadas).toHaveLength(0);
  });

  it('codifica o termo da busca', async () => {
    await clientes.buscar(api, 'José & Cia');
    expect(chamadas[0].url).toBe(`${base}/clientes/busca?q=Jos%C3%A9%20%26%20Cia`);
  });

  it('cadastra com telefone vazio como null', async () => {
    await clientes.criar(api, 'Maria', '');
    expect(JSON.parse(chamadas[0].body!)).toEqual({ nome: 'Maria', telefone: null });
  });
});

describe('api de produtos', () => {
  it('lista só ativos, com busca opcional', async () => {
    await produtos.listar(api);
    await produtos.listar(api, 'brah');
    await produtos.maisVendidos(api);
    expect(chamadas.map((c) => c.url)).toEqual([
      `${base}/produtos?ativos=1`,
      `${base}/produtos?ativos=1&q=brah`,
      `${base}/produtos/mais-vendidos?limite=12`,
    ]);
  });
});

describe('api de comandas', () => {
  it('monta as rotas e os corpos do contrato', async () => {
    proxima.corpo = {};
    await comandas.listarAbertas(api);
    await comandas.abrir(api, { cliente_nome: 'Zé', cliente_telefone: null });
    await comandas.detalhar(api, 42);
    await comandas.adicionarItem(api, 42, 3);
    await comandas.mudarItem(api, 42, 3, 1);
    await comandas.mudarItem(api, 42, 3, -1, true);

    expect(chamadas.map((c) => `${c.method} ${c.url.replace(base, '')} ${c.body ?? ''}`)).toEqual([
      'GET /comandas?status=aberta ',
      'POST /comandas {"cliente_nome":"Zé","cliente_telefone":null}',
      'GET /comandas/42 ',
      'POST /comandas/42/itens {"produto_id":3}',
      'PATCH /comandas/42/itens/3 {"delta":1}',
      'PATCH /comandas/42/itens/3 {"delta":-1,"desfazer":true}',
    ]);
  });

  it('COMANDA_JA_ABERTA chega com comanda_id nos extras', async () => {
    proxima = {
      status: 409,
      corpo: { erro: 'Este cliente já tem uma comanda aberta.', codigo: 'COMANDA_JA_ABERTA', comanda_id: 9 },
    };
    const erro = await comandas.abrir(api, { cliente_id: 7 }).catch((e) => e);
    expect(erro).toBeInstanceOf(ApiErro);
    expect(erro.codigo).toBe('COMANDA_JA_ABERTA');
    expect(erro.extras.comanda_id).toBe(9);
  });
});
