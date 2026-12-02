/**
 * Cliente HTTP do app (TS puro, sem dependência de UI).
 *
 * - Bearer em toda chamada autenticada;
 * - erros sempre como ApiErro {codigo, mensagem, extras}, no formato da API (contracts/api.md);
 * - sem rede ou sem resposta no prazo → SEM_CONEXAO: nada é dado como concluído (FR-043);
 * - access expirado (TOKEN_EXPIRADO) → chama /auth/refresh uma vez, com trava para requisições
 *   simultâneas, e repete; se a renovação falhar, limpa a sessão e avisa quem ouve `aoEncerrarSessao`.
 */

import { CHAVES, type Armazenamento } from './armazenamento';

export const SEM_CONEXAO = 'SEM_CONEXAO';
export const SESSAO_ENCERRADA = 'SESSAO_ENCERRADA';
export const SERVIDOR_NAO_CONFIGURADO = 'SERVIDOR_NAO_CONFIGURADO';
export const RESPOSTA_INVALIDA = 'RESPOSTA_INVALIDA';

export class ApiErro extends Error {
  constructor(
    readonly codigo: string,
    mensagem: string,
    readonly status = 0,
    readonly extras: Record<string, unknown> = {},
  ) {
    super(mensagem);
    this.name = 'ApiErro';
  }
}

export interface RespostaHttp {
  status: number;
  text(): Promise<string>;
}

export type FuncaoFetch = (
  url: string,
  init: { method: string; headers: Record<string, string>; body?: string },
) => Promise<RespostaHttp>;

export interface OpcoesCliente {
  armazenamento: Armazenamento;
  fetch: FuncaoFetch;
  timeoutMs?: number;
  /** Endereço usado enquanto ninguém configurou outro no aparelho. */
  servidorPadrao?: string;
}

type Metodo = 'GET' | 'POST' | 'PATCH' | 'DELETE';

interface OpcoesRequisicao {
  autenticado?: boolean;
  /** Token a usar em vez do access (o refresh, na rota /auth/refresh). */
  token?: string;
}

const MENSAGEM_SEM_CONEXAO =
  'Sem conexão com o servidor. Confira a internet e tente de novo. Nada foi registrado.';

export function normalizarServidor(url: string): string {
  let limpo = url.trim().replace(/\/+$/, '').replace(/\/api$/, '');
  if (limpo && !/^https?:\/\//i.test(limpo)) {
    limpo = `https://${limpo}`;
  }
  return limpo;
}

export class ApiCliente {
  private readonly armazenamento: Armazenamento;
  private readonly fetch: FuncaoFetch;
  private readonly timeoutMs: number;
  private readonly servidorPadrao: string | null;
  private renovacao: Promise<boolean> | null = null;
  private ouvintesSaida: Array<() => void> = [];

  constructor(opcoes: OpcoesCliente) {
    this.armazenamento = opcoes.armazenamento;
    this.fetch = opcoes.fetch;
    this.timeoutMs = opcoes.timeoutMs ?? 15000;
    this.servidorPadrao = opcoes.servidorPadrao ? normalizarServidor(opcoes.servidorPadrao) : null;
  }

  /** Chamado quando a sessão acaba sem o usuário pedir (renovação falhou, usuário desativado). */
  aoEncerrarSessao(ouvinte: () => void): () => void {
    this.ouvintesSaida.push(ouvinte);
    return () => {
      this.ouvintesSaida = this.ouvintesSaida.filter((o) => o !== ouvinte);
    };
  }

  // --- configuração e sessão ---

  /** O endereço configurado no aparelho ou, sem ele, o padrão do app. */
  async servidor(): Promise<string | null> {
    return (await this.armazenamento.ler(CHAVES.servidor)) ?? this.servidorPadrao;
  }

  async definirServidor(url: string): Promise<void> {
    await this.armazenamento.gravar(CHAVES.servidor, normalizarServidor(url));
  }

  async temSessao(): Promise<boolean> {
    return (await this.armazenamento.ler(CHAVES.refresh)) !== null;
  }

  async guardarTokens(tokens: { access_token: string; refresh_token: string }): Promise<void> {
    await this.armazenamento.gravar(CHAVES.access, tokens.access_token);
    await this.armazenamento.gravar(CHAVES.refresh, tokens.refresh_token);
  }

  async limparSessao(): Promise<void> {
    await this.armazenamento.apagar(CHAVES.access);
    await this.armazenamento.apagar(CHAVES.refresh);
  }

  async refreshToken(): Promise<string | null> {
    return this.armazenamento.ler(CHAVES.refresh);
  }

  // --- requisições ---

  get<T>(caminho: string, opcoes?: OpcoesRequisicao): Promise<T> {
    return this.requisitar<T>('GET', caminho, undefined, opcoes);
  }

  post<T>(caminho: string, corpo?: unknown, opcoes?: OpcoesRequisicao): Promise<T> {
    return this.requisitar<T>('POST', caminho, corpo, opcoes);
  }

  patch<T>(caminho: string, corpo?: unknown, opcoes?: OpcoesRequisicao): Promise<T> {
    return this.requisitar<T>('PATCH', caminho, corpo, opcoes);
  }

  async requisitar<T>(
    metodo: Metodo,
    caminho: string,
    corpo?: unknown,
    opcoes: OpcoesRequisicao = {},
  ): Promise<T> {
    const autenticado = opcoes.autenticado ?? true;
    try {
      return await this.enviar<T>(metodo, caminho, corpo, autenticado, opcoes.token);
    } catch (erro) {
      if (!(erro instanceof ApiErro) || !autenticado || opcoes.token) {
        throw erro;
      }
      if (erro.codigo === 'TOKEN_EXPIRADO') {
        if (await this.renovarUmaVez()) {
          return this.enviar<T>(metodo, caminho, corpo, true);
        }
        throw new ApiErro(SESSAO_ENCERRADA, 'Sua sessão terminou. Entre novamente.', 401);
      }
      if (erro.codigo === 'USUARIO_INATIVO' || erro.codigo === 'NAO_AUTENTICADO') {
        await this.encerrarSessao();
      }
      throw erro;
    }
  }

  /** Várias requisições com access vencido ao mesmo tempo compartilham uma única renovação. */
  renovarUmaVez(): Promise<boolean> {
    if (!this.renovacao) {
      this.renovacao = this.renovar().finally(() => {
        this.renovacao = null;
      });
    }
    return this.renovacao;
  }

  private async renovar(): Promise<boolean> {
    const refresh = await this.armazenamento.ler(CHAVES.refresh);
    if (!refresh) {
      await this.encerrarSessao();
      return false;
    }
    try {
      const tokens = await this.enviar<{ access_token: string; refresh_token: string }>(
        'POST',
        '/auth/refresh',
        undefined,
        true,
        refresh,
      );
      await this.guardarTokens(tokens);
      return true;
    } catch (erro) {
      if (erro instanceof ApiErro && erro.codigo === SEM_CONEXAO) {
        // Sem rede não é sessão encerrada: mantém os tokens para tentar depois.
        throw erro;
      }
      await this.encerrarSessao();
      return false;
    }
  }

  private async encerrarSessao(): Promise<void> {
    await this.limparSessao();
    for (const ouvinte of this.ouvintesSaida) {
      ouvinte();
    }
  }

  private async enviar<T>(
    metodo: Metodo,
    caminho: string,
    corpo: unknown,
    autenticado: boolean,
    tokenExplicito?: string,
  ): Promise<T> {
    const servidor = await this.servidor();
    if (!servidor) {
      throw new ApiErro(SERVIDOR_NAO_CONFIGURADO, 'Configure o endereço do servidor.');
    }
    const headers: Record<string, string> = { Accept: 'application/json' };
    if (corpo !== undefined) {
      headers['Content-Type'] = 'application/json';
    }
    if (autenticado) {
      const token = tokenExplicito ?? (await this.armazenamento.ler(CHAVES.access));
      if (token) {
        headers.Authorization = `Bearer ${token}`;
      }
    }

    let resposta: RespostaHttp;
    let texto: string;
    try {
      [resposta, texto] = await this.comPrazo(async () => {
        const r = await this.fetch(`${servidor}/api${caminho}`, {
          method: metodo,
          headers,
          body: corpo === undefined ? undefined : JSON.stringify(corpo),
        });
        return [r, await r.text()] as const;
      });
    } catch (erro) {
      if (erro instanceof ApiErro) throw erro;
      throw new ApiErro(SEM_CONEXAO, MENSAGEM_SEM_CONEXAO);
    }

    let dados: unknown = undefined;
    if (texto) {
      try {
        dados = JSON.parse(texto);
      } catch {
        throw new ApiErro(
          RESPOSTA_INVALIDA,
          `O servidor respondeu de forma inesperada (HTTP ${resposta.status}). Tente de novo.`,
          resposta.status,
        );
      }
    }

    if (resposta.status >= 200 && resposta.status < 300) {
      return dados as T;
    }
    const erro = (dados ?? {}) as { erro?: string; codigo?: string } & Record<string, unknown>;
    const { erro: mensagem, codigo, ...extras } = erro;
    throw new ApiErro(
      codigo ?? `HTTP_${resposta.status}`,
      mensagem ?? `Erro no servidor (HTTP ${resposta.status}).`,
      resposta.status,
      extras,
    );
  }

  private comPrazo<R>(acao: () => Promise<R>): Promise<R> {
    return new Promise<R>((resolve, reject) => {
      const timer = setTimeout(
        () => reject(new ApiErro(SEM_CONEXAO, MENSAGEM_SEM_CONEXAO)),
        this.timeoutMs,
      );
      acao().then(
        (valor) => {
          clearTimeout(timer);
          resolve(valor);
        },
        (erro) => {
          clearTimeout(timer);
          reject(erro);
        },
      );
    });
  }
}
