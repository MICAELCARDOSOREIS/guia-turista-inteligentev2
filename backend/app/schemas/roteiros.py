"""Contratos Pydantic v2 estritos para roteiros turísticos, rotas e custos."""

from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.core.catalogo import ESTADOS_BRASIL, ESTADOS_NOMES


def _normalizar_uf(uf_valor: str) -> str:
    uf_clean = uf_valor.strip().lower()
    if uf_clean in ESTADOS_NOMES:
        return ESTADOS_NOMES[uf_clean]
    uf_upper = uf_valor.strip().upper()
    if uf_upper in ESTADOS_BRASIL:
        return uf_upper
    raise ValueError(f"Sigla ou estado '{uf_valor}' é inválido no Brasil.")


def _sanitizar_texto(texto: str) -> str:
    texto_clean = texto.strip()
    if not texto_clean:
        raise ValueError("O campo de texto não pode ser vazio.")
    return texto_clean


class RoteiroRequest(BaseModel):
    """Payload de entrada para o planejamento concorrente de viagem."""

    origem_cidade: Annotated[
        str, Field(..., min_length=2, max_length=100, description="Município de partida")
    ]
    origem_uf: Annotated[
        str, Field(..., min_length=2, max_length=30, description="Sigla da UF de partida (ex: PI)")
    ]
    destino_cidade: Annotated[
        str, Field(..., min_length=2, max_length=100, description="Município de destino")
    ]
    destino_uf: Annotated[
        str, Field(..., min_length=2, max_length=30, description="Sigla da UF de destino (ex: PI)")
    ]
    tipo_propulsao: Annotated[
        Literal["combustao", "ev"], Field(default="combustao", description="Tipo do motor")
    ] = "combustao"
    consumo_medio: Annotated[
        float, Field(default=12.0, gt=0, le=50, description="Km/l ou Km/kWh")
    ] = 12.0
    capacidade_tanque_bateria: Annotated[
        float, Field(default=50.0, gt=0, le=200, description="Litros ou kWh")
    ] = 50.0
    preco_unidade_energia: Annotated[
        float, Field(default=5.89, gt=0, description="Preço por litro ou kWh")
    ] = 5.89
    dias_estadia: Annotated[
        int, Field(default=3, ge=1, le=5, description="Dias planejados (1 a 5)")
    ] = 3
    estilo_viagem: Annotated[
        Literal["Cultural", "Gastronômico", "Ecoturismo", "Família", "Romântico"],
        Field(default="Cultural", description="Perfil do viajante"),
    ] = "Cultural"
    preferencia_rota: Annotated[
        Literal["tempo", "economia"], Field(default="tempo", description="Critério de rota")
    ] = "tempo"
    idioma: Annotated[
        str | None,
        Field(default=None, max_length=30, description="Idioma preferido (ex: pt-BR, en, es)"),
    ] = None

    @field_validator("origem_uf", "destino_uf", mode="before")
    @classmethod
    def validar_uf(cls, v: Any) -> str:
        if not isinstance(v, str):
            raise ValueError("UF deve ser uma string.")
        return _normalizar_uf(v)

    @field_validator("origem_cidade", "destino_cidade", mode="before")
    @classmethod
    def validar_cidade(cls, v: Any) -> str:
        if not isinstance(v, str):
            raise ValueError("Cidade deve ser uma string.")
        return _sanitizar_texto(v)


class MapaRotaRequest(BaseModel):
    origem_lat: Annotated[float, Field(..., ge=-90, le=90)]
    origem_lon: Annotated[float, Field(..., ge=-180, le=180)]
    destino_lat: Annotated[float, Field(..., ge=-90, le=90)]
    destino_lon: Annotated[float, Field(..., ge=-180, le=180)]
    tipo_propulsao: Literal["combustao", "ev"] = "combustao"
    autonomia_nominal_km: Annotated[float, Field(default=500.0, gt=0)] = 500.0
    origem_municipio: Annotated[str | None, Field(default=None, max_length=100)] = None
    origem_uf: Annotated[str | None, Field(default=None, min_length=2, max_length=2)] = None
    destino_municipio: Annotated[str | None, Field(default=None, max_length=100)] = None
    destino_uf: Annotated[str | None, Field(default=None, min_length=2, max_length=2)] = None


class GuiaStreamRequest(BaseModel):
    roteiro_id: str | None = None
    destino: Annotated[str, Field(..., min_length=2)]
    dias_estadia: Annotated[int, Field(default=3, ge=1, le=5)] = 3
    estilo_viagem: str = "Cultural"
    clima_info: Annotated[dict[str, Any], Field(default_factory=dict)]
    atrativos: Annotated[list[str], Field(default_factory=list)]
    gastronomia: Annotated[list[str], Field(default_factory=list)]
    idioma: Annotated[str | None, Field(default=None, max_length=30)] = None


class CustosRequest(BaseModel):
    distancia_km: Annotated[float, Field(..., gt=0)]
    tipo_propulsao: Literal["combustao", "ev"]
    consumo_medio: Annotated[float, Field(..., gt=0)]
    preco_unidade: Annotated[float, Field(..., gt=0)]
    uf_origem: Annotated[str, Field(..., min_length=2)]
    uf_destino: Annotated[str, Field(..., min_length=2)]
    num_passageiros: Annotated[int, Field(default=1, ge=1, le=8)] = 1

    @field_validator("uf_origem", "uf_destino", mode="before")
    @classmethod
    def validar_uf_custos(cls, v: Any) -> str:
        return _normalizar_uf(str(v))


class ParadaRecarga(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    km_parada: float
    nome: str
    tipo: str
    lat: float
    lon: float
    tempo_estimado_min: int


class AltimetriaInfo(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    ganho_elevacao_m: float
    perda_elevacao_m: float
    altitude_maxima_m: float
    altitude_minima_m: float
    desnivel_liquido_m: float
    penalizacao_consumo_pct: float
    perfil: Annotated[list[dict[str, float]], Field(default_factory=list)]


class VisitaPatchRequest(BaseModel):
    atrativo: Annotated[str, Field(..., min_length=1)]
    visitado: bool


class CompartilharRequest(BaseModel):
    canal: Literal["whatsapp", "email", "maps"] = "whatsapp"
    destinatario: str | None = None


class GuiaChatRequest(BaseModel):
    """Payload para diálogo interativo multilíngue com o Guia IA."""

    destino: Annotated[str, Field(..., min_length=2, max_length=120)]
    mensagem: Annotated[str, Field(..., min_length=1, max_length=2000)]
    historico: Annotated[list[dict[str, str]], Field(default_factory=list)]
    ritmo_viagem: Annotated[str, Field(default="Equilibrado", max_length=60)] = "Equilibrado"
    acompanhantes: Annotated[str, Field(default="Solo", max_length=80)] = "Solo"
    gastronomia: Annotated[list[str], Field(default_factory=list)]
    idioma: Annotated[str | None, Field(default=None, max_length=30)] = None

    @field_validator("destino", "mensagem", mode="before")
    @classmethod
    def validar_campos_texto_chat(cls, v: Any) -> str:
        if not isinstance(v, str):
            raise ValueError("Campo deve ser uma string.")
        return _sanitizar_texto(v)


class DespachoRoteiroRequest(BaseModel):
    """Payload para despacho multicanal de roteiro (email ou whatsapp)."""

    roteiro_id: Annotated[str, Field(..., min_length=1, max_length=100)]
    canal: Literal["email", "whatsapp"]
    destinatario: Annotated[str, Field(..., min_length=3, max_length=200)]
    destino: Annotated[str, Field(..., min_length=2, max_length=120)]
    guia_texto: Annotated[str, Field(..., min_length=1)]
    idioma: Annotated[str, Field(default="pt-BR", max_length=30)] = "pt-BR"

    @field_validator("roteiro_id", "destinatario", "destino", "guia_texto", mode="before")
    @classmethod
    def validar_campos_texto_despacho(cls, v: Any) -> str:
        if not isinstance(v, str):
            raise ValueError("Campo deve ser uma string.")
        return _sanitizar_texto(v)


class PostoANPItem(BaseModel):
    """Cadastro público de revendedor obtido da API oficial da ANP."""

    model_config = ConfigDict(from_attributes=True)

    codigo_simp: str | None = None
    nome: str
    tipo: str
    lat: float | None = None
    lon: float | None = None
    cnpj: str | None = None
    razao_social: str | None = None
    combustiveis: list[str] = Field(default_factory=list)
    municipio: str | None = None
    uf: str | None = None
    endereco: str | None = None
    distribuidora: str | None = None
    data_publicacao: str | None = None
    status_sigaf: str | None = None
    data_obtencao: str | None = None
    origem_informacao: str | None = None
    fonte: str = "ANP"
    distancia_rota_km: float | None = None
    km_parada: float | None = None


class PostosRecomendadosResponse(BaseModel):
    """Resposta da consulta de revendedores oficiais da ANP por município."""

    municipio: str
    uf: str | None = None
    total: int
    fonte: str = "ANP"
    postos: list[PostoANPItem]


class ChatRoteiroRequest(GuiaChatRequest):
    """Alias semântico do contrato de entrada do chat conversacional com Gemini."""


class ChatRoteiroResponse(BaseModel):
    """Resposta estruturada do chat interativo multilíngue."""

    resposta: str
    idioma: str
    diagnostico_ia: dict[str, Any] = Field(default_factory=dict)


class DespacharRoteiroN8NRequest(DespachoRoteiroRequest):
    """Alias semântico do contrato de despacho multicanal para o n8n."""


class DespacharRoteiroN8NResponse(BaseModel):
    """Aceite da solicitação assíncrona; não confirma a entrega ao destinatário."""

    status: str = "solicitado"
    canal: Literal["email", "whatsapp"]
    entrega_confirmada: bool = False
