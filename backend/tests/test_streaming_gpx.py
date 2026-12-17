import pytest

from app.services.gemini_service import gerar_guia_ia_stream_async
from app.services.gpx_service import gerar_xml_gpx


@pytest.mark.asyncio
async def test_gerar_guia_stream():
    chunks = []
    async for chunk in gerar_guia_ia_stream_async(
        destino="Parnaíba - PI",
        dias_estadia=2,
        estilo_viagem="Ecoturismo",
        clima_info={"temperatura": 28.5, "condicao": "Ensolarado e ventoso"},
        atrativos=["Delta do Parnaíba", "Porto das Barcas"],
        gastronomia=["Torta de Caranguejo", "Peixada"],
    ):
        chunks.append(chunk)

    texto_completo = "".join(chunks)
    assert len(chunks) > 0
    assert "Parnaíba" in texto_completo
    assert "Manhã" in texto_completo or "Dia" in texto_completo


def test_gerar_xml_gpx():
    coords = [(-42.8016, -5.0892), (-41.7766, -2.9038)]
    gpx = gerar_xml_gpx("Teresina - PI", "Parnaíba - PI", coords)
    assert '<?xml version="1.0" encoding="UTF-8"?>' in gpx
    assert '<gpx version="1.1"' in gpx
    assert '<trkpt lat="-5.0892" lon="-42.8016">' in gpx
    assert "</gpx>" in gpx
