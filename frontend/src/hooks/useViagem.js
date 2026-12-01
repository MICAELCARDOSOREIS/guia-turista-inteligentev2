import { useState, useEffect, useCallback } from 'react';
import {
  planejarViagemApi,
  obterMinhasViagensApi,
  excluirViagemApi,
  marcarVisitaApi,
  despacharRoteiroApi,
  reportarErroDlqApi,
  consumirStreamGuiaSSE,
} from '../services/api';

export function useViagem(userId, addToast, idioma = 'pt-BR') {
  const [roteiroAtual, setRoteiroAtual] = useState(null);
  const [viagensSalvas, setViagensSalvas] = useState([]);
  const [carregando, setCarregando] = useState(false);
  const [streamingGuia, setStreamingGuia] = useState(false);
  const [textoGuiaStream, setTextoGuiaStream] = useState('');
  const [despachando, setDespachando] = useState(false);

  const carregarViagens = useCallback(async () => {
    if (!userId) return;
    try {
      const res = await obterMinhasViagensApi(userId, idioma);
      setViagensSalvas(res.data || []);
    } catch (err) {
      reportarErroDlqApi(
        {
          origem: 'frontend:useViagem',
          endpoint: '/roteiros/minhas-viagens',
          erro: err?.message || 'Falha ao carregar viagens',
          stack_trace: err?.stack || '',
          payload_resumo: { userId },
          idioma,
        },
        userId
      );
    }
  }, [userId, idioma]);

  useEffect(() => {
    carregarViagens();
  }, [carregarViagens]);

  const planejarViagem = async (parametros) => {
    setCarregando(true);
    setTextoGuiaStream('');
    try {
      const { data } = await planejarViagemApi(parametros, userId, idioma);
      setRoteiroAtual(data);

      addToast('Roteiro planejado com sucesso!', 'success');
      carregarViagens();

      // Inicia streaming do guia detalhado via SSE
      setStreamingGuia(true);
      await consumirStreamGuiaSSE(
        {
          destino: data.destino,
          dias_estadia: parametros.dias_estadia,
          estilo_viagem: parametros.estilo_viagem,
          clima_info: data.clima,
          atrativos: data.atrativos_sugeridos,
          gastronomia: data.gastronomia_sugerida,
        },
        (chunk) => {
          setTextoGuiaStream((prev) => prev + chunk);
        },
        () => {
          setStreamingGuia(false);
        },
        (err) => {
          setStreamingGuia(false);
          reportarErroDlqApi(
            {
              origem: 'frontend:useViagem',
              endpoint: '/roteiros/stream-guia',
              erro: err?.message || 'Falha no streaming SSE',
              stack_trace: err?.stack || '',
              payload_resumo: { destino: data.destino },
              idioma,
            },
            userId
          );
          addToast('Guia detalhado exibido em modo de contingência.', 'info');
        },
        idioma
      );
    } catch (err) {
      if (err.status === 409) {
        addToast('Requisição duplicada em andamento. Aguarde...', 'warning');
      } else if (err.status === 422) {
        addToast(`Dados inválidos: ${err.message}`, 'error');
      } else {
        reportarErroDlqApi(
          {
            origem: 'frontend:useViagem',
            endpoint: '/roteiros/planejar',
            erro: err?.message || 'Falha ao planejar viagem',
            stack_trace: err?.stack || '',
            payload_resumo: {
              origem: parametros?.origem_cidade,
              destino: parametros?.destino_cidade,
            },
            idioma,
          },
          userId
        );
        addToast(
          'Serviço temporariamente instável. Falha registrada para suporte automático.',
          'error'
        );
      }
    } finally {
      setCarregando(false);
    }
  };

  const excluirViagem = async (roteiroId) => {
    try {
      await excluirViagemApi(roteiroId, userId, idioma);
      setViagensSalvas((prev) => prev.filter((v) => v.id !== roteiroId));
      if (roteiroAtual?.id === roteiroId) {
        setRoteiroAtual(null);
      }
      addToast('Viagem excluída do histórico.', 'info');
    } catch (err) {
      reportarErroDlqApi(
        {
          origem: 'frontend:useViagem',
          endpoint: `/roteiros/${roteiroId}`,
          erro: err?.message || 'Falha ao excluir viagem',
          stack_trace: err?.stack || '',
          payload_resumo: { roteiroId },
          idioma,
        },
        userId
      );
      addToast(`Erro ao excluir: ${err.message}`, 'error');
    }
  };

  const alternarVisitaAtrativo = async (atrativo, visitado) => {
    if (!roteiroAtual) return;
    try {
      await marcarVisitaApi(roteiroAtual.id, atrativo, visitado, userId, idioma);
      setRoteiroAtual((prev) => {
        const visitados = new Set(prev.atrativos_visitados || []);
        if (visitado) visitados.add(atrativo);
        else visitados.delete(atrativo);
        return { ...prev, atrativos_visitados: Array.from(visitados) };
      });
    } catch (err) {
      reportarErroDlqApi(
        {
          origem: 'frontend:useViagem',
          endpoint: `/roteiros/${roteiroAtual.id}/visitas`,
          erro: err?.message || 'Falha ao marcar visita',
          stack_trace: err?.stack || '',
          payload_resumo: { atrativo },
          idioma,
        },
        userId
      );
    }
  };

  const despacharRoteiro = async ({
    roteiro_id,
    canal,
    destinatario,
    destino,
    guia_texto,
    idioma: idiomaOverride,
  }) => {
    setDespachando(true);
    const idiomaEnvio = idiomaOverride || idioma;
    try {
      const { data } = await despacharRoteiroApi(
        {
          roteiro_id,
          canal,
          destinatario,
          destino,
          guia_texto,
          idioma: idiomaEnvio,
        },
        userId,
        idiomaEnvio
      );
      addToast(`Roteiro enviado via ${canal === 'email' ? 'E-mail' : 'WhatsApp'}!`, 'success');
      return data;
    } catch (err) {
      reportarErroDlqApi(
        {
          origem: 'frontend:useViagem',
          endpoint: '/roteiros/despachar',
          erro: err?.message || 'Falha no despacho multicanal',
          stack_trace: err?.stack || '',
          payload_resumo: { canal, destino },
          idioma: idiomaEnvio,
        },
        userId
      );
      addToast('Não foi possível despachar agora. O incidente foi enviado ao suporte.', 'error');
      throw err;
    } finally {
      setDespachando(false);
    }
  };

  return {
    roteiroAtual,
    setRoteiroAtual,
    viagensSalvas,
    carregando,
    streamingGuia,
    textoGuiaStream,
    despachando,
    planejarViagem,
    excluirViagem,
    alternarVisitaAtrativo,
    despacharRoteiro,
    recarregarViagens: carregarViagens,
  };
}
