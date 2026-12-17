"""Serviço de geração e streaming de guia turístico com IA (Google Gemini)."""

import asyncio
import json
import logging
from typing import Any, AsyncGenerator

import httpx

from app.core.catalogo import DESTINOS_CATALOGO
from app.core.config import get_settings

logger = logging.getLogger("app.services.gemini")
settings = get_settings()

SYSTEM_PROMPT = """Você é o Guia do Turista Inteligente, assistente de bordo ultra-objetivo e minimalista.
Diretrizes inegociáveis de concisão:
1. Identidade Local: Exatamente 1 frase direta (máximo 20 palavras) resumindo a essência cultural do destino.
2. Roteiro Prático: Dividido pelos três turnos do dia (manhã, tarde e noite — sempre traduzindo os rótulos dos turnos para o idioma solicitado) para cada dia (máximo 15 palavras por turno).
3. Gastronomia: Exatamente 1 frase citando 2 a 3 sabores emblemáticos e onde saboreá-los.
4. Orientações e Clima: Exatamente 1 frase conectando a temperatura informada ao vestuário e hidratação.
Sem enrolação, sem clichês e sem introduções prolixas."""

IDIOMAS_NOMES = {
    "pt-BR": "Português (Brasil)",
    "en": "English",
    "es": "Español",
    "fr": "Français",
    "de": "Deutsch",
    "it": "Italiano",
    "zh": "中文 (Mandarim)",
    "hi": "हिन्दी (Hindi)",
    "ar": "العربية (Árabe)",
    "bn": "বাংলা (Bengali)",
    "ru": "Русский (Russo)",
    "ur": "اردو (Urdu)",
    "id": "Bahasa Indonesia",
}

_PREFIXOS_IDIOMA = {
    "pt": "pt-BR",
    "en": "en",
    "es": "es",
    "fr": "fr",
    "de": "de",
    "it": "it",
    "zh": "zh",
    "hi": "hi",
    "ar": "ar",
    "bn": "bn",
    "ru": "ru",
    "ur": "ur",
    "id": "id",
}


def normalizar_idioma(idioma: str | None) -> str:
    """Normaliza cabeçalhos Accept-Language (ex: 'en-US,en;q=0.9') para código canônico."""
    if not idioma or not idioma.strip():
        return "pt-BR"
    primeiro = idioma.split(",")[0].split(";")[0].strip().lower()
    if primeiro == "*":
        return "pt-BR"
    prefixo = primeiro.split("-")[0].split("_")[0]
    return _PREFIXOS_IDIOMA.get(prefixo, primeiro)


def _extrair_texto_candidato(data: dict[str, Any]) -> str:
    """Extrai somente os trechos de texto da resposta JSON do Gemini."""
    candidates = data.get("candidates") or []
    if not candidates:
        return ""
    parts = candidates[0].get("content", {}).get("parts") or []
    return "".join(
        part.get("text", "")
        for part in parts
        if isinstance(part, dict) and not part.get("thought") and part.get("text")
    )


def _instrucao_idioma(codigo: str) -> str:
    nome = IDIOMAS_NOMES.get(codigo, codigo)
    if codigo == "pt-BR":
        return f"Idioma obrigatório da resposta: {nome} ({codigo})."
    return (
        f"Idioma obrigatório da resposta: {nome} ({codigo}). "
        "Responda 100% nesse idioma, traduzindo TODOS os títulos, cabeçalhos e rótulos de turnos "
        "(por exemplo: Morning/Afternoon/Evening em inglês, Mañana/Tarde/Noche em espanhol, "
        "Matin/Après-midi/Soir em francês; nunca deixe 'Manhã', 'Tarde' ou 'Noite' em português), "
        "MAS preserve exatamente os nomes próprios de patrimônios locais, "
        "atrativos históricos/naturais e pratos típicos regionais."
    )


def _montar_guia_deterministico(
    destino: str,
    dias_estadia: int,
    estilo_viagem: str,
    clima_info: dict[str, Any],
    atrativos: list[str],
    gastronomia: list[str],
    idioma: str = "pt-BR",
) -> list[str]:
    """Fallback determinístico calibrado caso a chave do Gemini não esteja ativa."""
    temp = clima_info.get("temperatura", 29.0)
    cond = clima_info.get("condicao", "Ensolarado")
    codigo = normalizar_idioma(idioma)

    atr1 = atrativos[0] if atrativos else f"centro histórico de {destino}"
    atr2 = atrativos[1] if len(atrativos) > 1 else f"mirantes de {destino}"
    pratos = ", ".join(gastronomia[:3]) if gastronomia else "pratos regionais e doces típicos"

    if codigo == "en":
        return [
            f"🏛️ **Identity & Atmosphere:** {destino} blends rich local heritage, striking nature, and warm hospitality for a {estilo_viagem.lower()} traveler.\n\n",
            f"🗓️ **Suggested Itinerary ({dias_estadia} day{'s' if dias_estadia > 1 else ''}):**\n",
            f"• **Morning:** Start by exploring {atr1} during the cooler early hours.\n",
            f"• **Afternoon:** Visit {atr2} with a scenic break along the route.\n",
            f"• **Evening:** Enjoy regional cuisine and illuminated cultural spots in {destino}.\n\n",
            f"🍲 **Local Gastronomy:** Taste {pratos} at traditional local restaurants.\n\n",
            f"☀️ **Weather & Tips ({temp}°C, {cond}):** Wear light clothes with sun protection and stay hydrated on the road.\n",
        ]

    if codigo == "es":
        return [
            f"🏛️ **Identidad y Atmósfera:** {destino} combina patrimonio cultural, naturaleza singular y hospitalidad para el viajero {estilo_viagem.lower()}.\n\n",
            f"🗓️ **Itinerario Sugerido ({dias_estadia} día{'s' if dias_estadia > 1 else ''}):**\n",
            f"• **Mañana:** Comienza explorando {atr1} aprovechando las horas más frescas.\n",
            f"• **Tarde:** Visita {atr2} con una pausa panorámica en el recorrido.\n",
            f"• **Noche:** Disfruta de la gastronomía local y los paseos culturales de {destino}.\n\n",
            f"🍲 **Gastronomía Local:** Prueba {pratos} en los restaurantes tradicionales de la región.\n\n",
            f"☀️ **Clima y Consejos ({temp}°C, {cond}):** Usa ropa ligera con protección solar e hidrátate durante el viaje.\n",
        ]

    if codigo == "fr":
        return [
            f"🏛️ **Identité & Atmosphère:** {destino} allie patrimoine local, nature préservée et accueil chaleureux pour un voyage {estilo_viagem.lower()}.\n\n",
            f"🗓️ **Itinéraire Suggéré ({dias_estadia} jour{'s' if dias_estadia > 1 else ''}):**\n",
            f"• **Matin:** Découvrez {atr1} aux heures les plus fraîches.\n",
            f"• **Après-midi:** Visitez {atr2} avec une pause panoramique.\n",
            f"• **Soir:** Savourez la cuisine locale dans les quartiers culturels de {destino}.\n\n",
            f"🍲 **Gastronomie Locale:** Dégustez {pratos} dans les restaurants traditionnels.\n\n",
            f"☀️ **Météo & Conseils ({temp}°C, {cond}):** Portez des vêtements légers, protégez-vous du soleil et hydratez-vous régulièrement.\n",
        ]

    return [
        f"🏛️ **Identidade & Atmosfera:** {destino} combina tradição cultural marcante, natureza exuberante e acolhimento singular para o viajante {estilo_viagem.lower()}.\n\n",
        f"🗓️ **Roteiro Sugerido ({dias_estadia} dia{'s' if dias_estadia > 1 else ''}):**\n",
        f"• **Manhã:** Inicie explorando com calma {atr1} aproveitando a temperatura mais fresca da alvorada.\n",
        f"• **Tarde:** Visite {atr2} com parada estratégica para sombra e fotos panorâmicas do percurso.\n",
        "• **Noite:** Desfrute da culinária boêmia e passeios iluminados nos pólos culturais da cidade.\n\n",
        f"🍲 **Tradições Gastronômicas:** Saboreie {pratos} nos restaurantes tradicionais da região.\n\n",
        f"☀️ **Orientações & Clima ({temp}°C, {cond}):** Vista roupas leves com proteção solar e hidrate-se com frequência durante os deslocamentos rodoviários.\n",
    ]


async def gerar_guia_ia_stream_async(
    destino: str,
    dias_estadia: int = 3,
    estilo_viagem: str = "Cultural",
    clima_info: dict[str, Any] | None = None,
    atrativos: list[str] | None = None,
    gastronomia: list[str] | None = None,
    idioma: str | None = None,
    diagnostico_out: dict[str, Any] | None = None,
) -> AsyncGenerator[str, None]:
    """Gera o guia em blocos progressivos assíncronos para consumo via Server-Sent Events (SSE)."""
    clima = clima_info or {"temperatura": 28.0, "condicao": "Céu claro"}
    atr = atrativos or []
    gas = gastronomia or []
    codigo_idioma = normalizar_idioma(idioma)

    diagnostico = diagnostico_out if diagnostico_out is not None else {}
    motivo_fallback = "chave_nao_configurada"

    if settings.GEMINI_API_KEY:
        emitiu_texto = False
        try:
            url = (
                f"https://generativelanguage.googleapis.com/v1beta/models/"
                f"{settings.GEMINI_MODEL}:streamGenerateContent?alt=sse&key={settings.GEMINI_API_KEY}"
            )
            prompt_usuario = (
                f"{_instrucao_idioma(codigo_idioma)}\n"
                f"Destino: {destino}\nDias: {dias_estadia}\nPerfil: {estilo_viagem}\n"
                f"Clima Atual: {clima.get('temperatura')}°C, {clima.get('condicao')}\n"
                f"Atrativos Sugeridos: {', '.join(atr)}\nGastronomia: {', '.join(gas)}"
            )
            payload = {
                "contents": [{"parts": [{"text": f"{SYSTEM_PROMPT}\n\n{prompt_usuario}"}]}],
                "generationConfig": {"temperature": 0.4, "maxOutputTokens": 600},
            }
            async with httpx.AsyncClient(timeout=15.0) as client:
                async with client.stream("POST", url, json=payload) as response:
                    if response.status_code == 200:
                        async for linha in response.aiter_lines():
                            linha_limpa = linha.strip()
                            if not linha_limpa.startswith("data:"):
                                continue
                            payload_str = linha_limpa[5:].strip()
                            if not payload_str or payload_str == "[DONE]":
                                continue
                            try:
                                chunk_json = json.loads(payload_str)
                            except json.JSONDecodeError:
                                continue
                            texto_chunk = _extrair_texto_candidato(chunk_json)
                            if texto_chunk:
                                emitiu_texto = True
                                yield texto_chunk
                        if emitiu_texto:
                            diagnostico.update(
                                {
                                    "provedor": "gemini",
                                    "modelo": settings.GEMINI_MODEL,
                                    "status": "online",
                                    "idioma": codigo_idioma,
                                }
                            )
                            return
                    else:
                        motivo_fallback = f"http_{response.status_code}"
                        logger.warning(
                            "Gemini stream retornou status HTTP %s.", response.status_code
                        )
        except (httpx.HTTPError, ValueError) as exc:
            motivo_fallback = "falha_de_rede_ou_resposta"
            logger.warning("Falha no stream Gemini (%s).", type(exc).__name__)

        if emitiu_texto:
            diagnostico.update(
                {
                    "provedor": "gemini",
                    "modelo": settings.GEMINI_MODEL,
                    "status": "resposta_parcial",
                    "motivo": motivo_fallback,
                    "idioma": codigo_idioma,
                }
            )
            return
        if motivo_fallback == "chave_nao_configurada":
            motivo_fallback = "resposta_vazia"

    diagnostico.update(
        {
            "provedor": "local",
            "modelo": "gerador_local",
            "status": "contingencia",
            "motivo": motivo_fallback,
            "idioma": codigo_idioma,
        }
    )
    paragrafos = _montar_guia_deterministico(
        destino, dias_estadia, estilo_viagem, clima, atr, gas, idioma=codigo_idioma
    )
    for bloco in paragrafos:
        yield bloco
        await asyncio.sleep(0.02)


async def gerar_guia_ia_async(
    destino: str,
    dias_estadia: int = 3,
    estilo_viagem: str = "Cultural",
    clima_info: dict[str, Any] | None = None,
    atrativos: list[str] | None = None,
    gastronomia: list[str] | None = None,
    idioma: str | None = None,
) -> tuple[str, dict[str, Any]]:
    """Geração direta não-streaming para compor a resposta consolidada de /planejar."""
    codigo_idioma = normalizar_idioma(idioma)
    chunks = []
    diagnostico: dict[str, Any] = {}
    async for chunk in gerar_guia_ia_stream_async(
        destino,
        dias_estadia,
        estilo_viagem,
        clima_info,
        atrativos,
        gastronomia,
        idioma=codigo_idioma,
        diagnostico_out=diagnostico,
    ):
        chunks.append(chunk)

    texto = "".join(chunks)
    diagnostico.update(
        {
            "tokens_estimados": len(texto.split()),
            "idioma": codigo_idioma,
        }
    )
    return texto, diagnostico


_PREFERENCIAS_GENERICAS = {
    "regional",
    "local",
    "locais",
    "frutos do mar",
    "vegetariana",
    "econômica",
    "alta gastronomia",
}

_COMPANHIA_POR_IDIOMA = {
    "pt-BR": {
        "casal": "a dois",
        "sozinho": "sozinho",
        "sozinha": "sozinha",
        "família": "em família",
        "amigos": "com amigos",
    },
    "en": {
        "casal": "as a couple",
        "sozinho": "solo",
        "sozinha": "solo",
        "família": "with the family",
        "amigos": "with friends",
    },
    "es": {
        "casal": "en pareja",
        "sozinho": "solo",
        "sozinha": "sola",
        "família": "con la familia",
        "amigos": "con amigos",
    },
    "fr": {
        "casal": "en couple",
        "sozinho": "seul",
        "sozinha": "seule",
        "família": "en famille",
        "amigos": "entre amis",
    },
}


def _obter_curadoria_destino(destino: str) -> tuple[list[str], list[str]]:
    """Retorna atrativos e sabores reais do catálogo quando o destino é conhecido."""
    alvo = destino.split(" - ", maxsplit=1)[0].strip().lower()
    if not alvo:
        return [], []
    for entrada in DESTINOS_CATALOGO:
        cidade = entrada["cidade"].lower()
        if alvo in cidade or cidade in alvo:
            return entrada["atrativos"], entrada["gastronomia"]
    return [], []


def _selecionar_sabores(gastronomia: list[str], sabores_catalogo: list[str]) -> list[str]:
    """Usa pratos citados pelo viajante; para preferências genéricas, usa o catálogo."""
    explicitos = [
        item.strip() for item in gastronomia if item.strip().lower() not in _PREFERENCIAS_GENERICAS
    ]
    if explicitos:
        return explicitos[:3]
    if any(item.strip().lower() == "vegetariana" for item in gastronomia):
        return []
    return sabores_catalogo[:3]


def _juntar_itens(itens: list[str], codigo_idioma: str) -> str:
    """Junta uma lista de sabores com a conjunção adequada ao idioma."""
    if not itens:
        return ""
    if len(itens) == 1:
        return itens[0]
    conjuncao = {"pt-BR": "e", "es": "y", "fr": "et"}.get(codigo_idioma, "and")
    return f"{', '.join(itens[:-1])} {conjuncao} {itens[-1]}"


def _montar_resposta_chat_deterministica(
    destino: str,
    mensagem: str,
    ritmo_viagem: str,
    acompanhantes: str,
    gastronomia: list[str],
    codigo_idioma: str,
) -> str:
    """Resposta determinística, concreta e multilíngue para quando a IA externa não responde."""
    atrativos, sabores_catalogo = _obter_curadoria_destino(destino)
    atrativo_inicial = atrativos[0] if atrativos else f"o centro de {destino}"
    proximo_atrativo = atrativos[1] if len(atrativos) > 1 else "os mirantes da região"
    sabores = _selecionar_sabores(gastronomia, sabores_catalogo)
    pratos = _juntar_itens(sabores, codigo_idioma)
    companhia = _COMPANHIA_POR_IDIOMA.get(codigo_idioma, {}).get(
        acompanhantes.strip().lower(), acompanhantes.strip().lower()
    )

    if codigo_idioma == "en":
        comida = (
            f"Try {pratos} at a traditional restaurant."
            if pratos
            else "Look for vegetarian options downtown."
        )
        return (
            f"For {destino}, at a {ritmo_viagem} pace and traveling {companhia}, here's a quick tip "
            f'for "{mensagem}": start exploring {atrativo_inicial}, then head to {proximo_atrativo} '
            f"with time for photos. {comida} A simple plan to get you oriented."
        )
    if codigo_idioma == "es":
        comida = (
            f"Prueba {pratos} en un restaurante tradicional."
            if pratos
            else "Busca opciones vegetarianas en el centro."
        )
        return (
            f"Para {destino}, con un ritmo {ritmo_viagem} y viajando {companhia}, una idea rápida "
            f'para "{mensagem}": empieza explorando {atrativo_inicial} y sigue hasta {proximo_atrativo}, '
            f"con tiempo para fotos. {comida} Un plan sencillo para orientarte."
        )
    if codigo_idioma == "fr":
        comida = (
            f"Savourez {pratos} dans un restaurant traditionnel."
            if pratos
            else "Cherchez des options végétariennes en centre-ville."
        )
        return (
            f"Pour {destino}, avec un rythme {ritmo_viagem} et en voyageant {companhia}, une idée "
            f'rapide pour "{mensagem}" : commencez par {atrativo_inicial}, puis rejoignez '
            f"{proximo_atrativo} en prenant le temps de photographier. {comida} Un plan simple pour vous orienter."
        )

    comida = (
        f"Para comer, peça {pratos} em um restaurante tradicional."
        if pratos
        else "Para comer, procure opções vegetarianas no centro da cidade."
    )
    return (
        f"Para {destino} no ritmo {ritmo_viagem} e viajando {companhia}, uma dica prática para "
        f'"{mensagem}": comece com {atrativo_inicial} e siga até {proximo_atrativo}, '
        f"com tempo para fotos. {comida} Assim você aproveita o melhor do destino sem correria."
    )


async def conversar_guia_ia_async(
    destino: str,
    mensagem: str,
    historico: list[dict[str, str]] | None = None,
    ritmo_viagem: str = "Equilibrado",
    acompanhantes: str = "Solo",
    gastronomia: list[str] | None = None,
    idioma: str | None = None,
) -> tuple[str, str, dict[str, Any]]:
    """Diálogo contextualizado com o Guia IA considerando ritmo, acompanhantes, gastronomia e idioma."""
    codigo_idioma = normalizar_idioma(idioma)
    hist = historico or []
    gas = gastronomia or []
    motivo_fallback = "chave_nao_configurada"

    if settings.GEMINI_API_KEY:
        try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{settings.GEMINI_MODEL}:generateContent?key={settings.GEMINI_API_KEY}"
            resumo_hist = "\n".join(
                f"{item.get('role', 'user')}: {item.get('content', '')}" for item in hist[-6:]
            )
            prompt_chat = (
                f"{SYSTEM_PROMPT}\n{_instrucao_idioma(codigo_idioma)}\n"
                f"Contexto da viagem — Destino: {destino} | Ritmo: {ritmo_viagem} | "
                f"Acompanhantes: {acompanhantes} | Preferências gastronômicas: {', '.join(gas) or 'Locais'}\n"
                f"Histórico recente:\n{resumo_hist}\n\n"
                f"Pergunta do viajante: {mensagem}"
            )
            payload = {
                "contents": [{"parts": [{"text": prompt_chat}]}],
                "generationConfig": {"temperature": 0.5, "maxOutputTokens": 400},
            }
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.post(url, json=payload)
                if response.status_code == 200:
                    data = response.json()
                    texto_ia = _extrair_texto_candidato(data).strip()
                    if texto_ia:
                        diag = {
                            "provedor": "gemini",
                            "modelo": settings.GEMINI_MODEL,
                            "tokens_estimados": len(texto_ia.split()),
                            "status": "online",
                            "idioma": codigo_idioma,
                        }
                        return texto_ia, codigo_idioma, diag
                    motivo_fallback = "resposta_vazia"
                else:
                    motivo_fallback = f"http_{response.status_code}"
                    logger.warning("Gemini chat retornou status HTTP %s.", response.status_code)
        except (httpx.HTTPError, ValueError) as exc:
            motivo_fallback = "falha_de_rede_ou_resposta"
            logger.warning("Falha na chamada do Gemini chat (%s).", type(exc).__name__)

    resposta = _montar_resposta_chat_deterministica(
        destino=destino,
        mensagem=mensagem,
        ritmo_viagem=ritmo_viagem,
        acompanhantes=acompanhantes,
        gastronomia=gas,
        codigo_idioma=codigo_idioma,
    )
    diag = {
        "provedor": "local",
        "modelo": "gerador_local",
        "tokens_estimados": len(resposta.split()),
        "status": "contingencia",
        "motivo": motivo_fallback,
        "idioma": codigo_idioma,
    }
    return resposta, codigo_idioma, diag
