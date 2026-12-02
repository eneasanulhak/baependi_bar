"""Erro de negócio com código estável (contracts/api.md, "Códigos de erro").

Toda resposta de erro da API tem o formato {"erro": "mensagem em português", "codigo": "CODIGO"},
com campos extras quando úteis (ex.: comanda_id, falta, campos).
"""

from typing import Any

# 401
NAO_AUTENTICADO = "NAO_AUTENTICADO"
TOKEN_EXPIRADO = "TOKEN_EXPIRADO"
CREDENCIAIS_INVALIDAS = "CREDENCIAIS_INVALIDAS"
USUARIO_INATIVO = "USUARIO_INATIVO"
# 403
SEM_PERMISSAO = "SEM_PERMISSAO"
# 404 / 405
NAO_ENCONTRADO = "NAO_ENCONTRADO"
METODO_NAO_PERMITIDO = "METODO_NAO_PERMITIDO"
# 409
COMANDA_JA_ABERTA = "COMANDA_JA_ABERTA"
COMANDA_FECHADA = "COMANDA_FECHADA"
COMANDA_ABERTA = "COMANDA_ABERTA"
FIADO_JA_PAGO = "FIADO_JA_PAGO"
TELEFONE_DUPLICADO = "TELEFONE_DUPLICADO"
NOME_DUPLICADO = "NOME_DUPLICADO"
CAIXA_JA_ABERTO = "CAIXA_JA_ABERTO"
CAIXA_FECHADO = "CAIXA_FECHADO"
CAIXA_NAO_FECHADO = "CAIXA_NAO_FECHADO"
FORMA_ESPECIAL = "FORMA_ESPECIAL"
ULTIMO_DONO = "ULTIMO_DONO"
# 422
DADOS_INVALIDOS = "DADOS_INVALIDOS"
VALOR_INVALIDO = "VALOR_INVALIDO"
COMANDA_VAZIA = "COMANDA_VAZIA"
PAGAMENTO_DIFERENTE_DO_TOTAL = "PAGAMENTO_DIFERENTE_DO_TOTAL"
PRODUTO_INATIVO = "PRODUTO_INATIVO"
FORMA_INATIVA = "FORMA_INATIVA"
CLIENTE_INATIVO = "CLIENTE_INATIVO"
FORMA_INVALIDA = "FORMA_INVALIDA"
VALOR_ACIMA_DO_SALDO = "VALOR_ACIMA_DO_SALDO"
# 429
MUITAS_TENTATIVAS = "MUITAS_TENTATIVAS"
# 500
ERRO_INTERNO = "ERRO_INTERNO"

HTTP_POR_CODIGO: dict[str, int] = {
    NAO_AUTENTICADO: 401,
    TOKEN_EXPIRADO: 401,
    CREDENCIAIS_INVALIDAS: 401,
    USUARIO_INATIVO: 401,
    SEM_PERMISSAO: 403,
    NAO_ENCONTRADO: 404,
    METODO_NAO_PERMITIDO: 405,
    COMANDA_JA_ABERTA: 409,
    COMANDA_FECHADA: 409,
    COMANDA_ABERTA: 409,
    FIADO_JA_PAGO: 409,
    TELEFONE_DUPLICADO: 409,
    NOME_DUPLICADO: 409,
    CAIXA_JA_ABERTO: 409,
    CAIXA_FECHADO: 409,
    CAIXA_NAO_FECHADO: 409,
    FORMA_ESPECIAL: 409,
    ULTIMO_DONO: 409,
    DADOS_INVALIDOS: 422,
    VALOR_INVALIDO: 422,
    COMANDA_VAZIA: 422,
    PAGAMENTO_DIFERENTE_DO_TOTAL: 422,
    PRODUTO_INATIVO: 422,
    FORMA_INATIVA: 422,
    CLIENTE_INATIVO: 422,
    FORMA_INVALIDA: 422,
    VALOR_ACIMA_DO_SALDO: 422,
    MUITAS_TENTATIVAS: 429,
    ERRO_INTERNO: 500,
}


class ErroNegocio(Exception):
    """Erro esperado, com código estável. O HTTP vem da tabela acima, salvo se informado."""

    def __init__(self, codigo: str, mensagem: str, http: int | None = None, **extras: Any) -> None:
        super().__init__(mensagem)
        self.codigo = codigo
        self.mensagem = mensagem
        self.http = http or HTTP_POR_CODIGO.get(codigo, 422)
        self.extras = extras

    def corpo(self) -> dict[str, Any]:
        return {"erro": self.mensagem, "codigo": self.codigo, **self.extras}


def nao_encontrado(o_que: str = "Registro") -> ErroNegocio:
    return ErroNegocio(NAO_ENCONTRADO, f"{o_que} não encontrado.")
