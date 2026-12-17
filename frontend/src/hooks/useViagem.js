import { useState, useEffect, useCallback, useRef } from 'react';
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
  const [diagnosticoGuiaStream, setDiagnosticoGuiaStream] = useState(null);
  const [despachando, setDespachando] = useState(false);

  const [erroApi, setErroApi] = useState('');
  const [erroHistorico, setErroHistorico] = useState(false);
  const [lendoHistorico, setLendoHistorico] = useState(true);
  const pedido = useRef(0);
  const leitura = useRef(0);
  const carregarViagens = useCallback(async () => {
    if (!userId) return;
    const versao = ++leitura.current;
    setLendoHistorico(true);
    setErroHistorico(false);
    try {
      const res = await obterMinhasViagensApi(userId, idioma);
      if (versao === leitura.current) setViagensSalvas(res.data || []);
    } catch (err) {
      if (versao !== leitura.current) return;
      setErroHistorico(true);
      reportarErroDlqApi(
        {
          origem: 'frontend:useViagem',
          endpoint: '/roteiros/minhas-viagens',
          erro: err?.message || 'Falha ao carregar viagens',
          stack_trace: err?.stack || '',
          payload_resumo: { userId },
          idioma,
        },
        userId,
      );
    } finally {
      if (versao === leitura.current) setLendoHistorico(false);
    }
  }, [userId, idioma]);

  useEffect(() => {
    carregarViagens();
  }, [carregarViagens]);

  const planejarViagem = async (parametros, pronto) => {
    const versao = ++pedido.current;
    setErroApi('');
    setStreamingGuia(false);
    setCarregando(true);
    setTextoGuiaStream('');
    setDiagnosticoGuiaStream(null);
    try {
      const { data } = await planejarViagemApi(parametros, userId, idioma);
      if (versao !== pedido.current) return;
      setRoteiroAtual(data);
      setCarregando(false);
      pronto?.();

      addToast('Roteiro planejado com sucesso!', 'success');
      carregarViagens();

      // Inicia streaming do guia detalhado via SSE
      setStreamingGuia(true);
      await consumirStreamGuiaSSE(
        {
          roteiro_id: data.id,
          destino: data.destino,
          dias_estadia: parametros.dias_estadia,
          estilo_viagem: parametros.estilo_viagem,
          clima_info: data.clima,
          atrativos: data.atrativos_sugeridos,
          gastronomia: data.gastronomia_sugerida,
        },
        (chunk) => {
          if (versao !== pedido.current) return;
          setTextoGuiaStream((prev) => prev + chunk);
        },
        (diagnostico) => {
          if (versao !== pedido.current) return;
          setDiagnosticoGuiaStream(diagnostico || null);
          setStreamingGuia(false);
        },
        (err) => {
          if (versao !== pedido.current) return;
          setStreamingGuia(false);
          setTextoGuiaStream('');
          reportarErroDlqApi(
            {
              origem: 'frontend:useViagem',
              endpoint: '/roteiros/stream-guia',
              erro: err?.message || 'Falha no streaming SSE',
              stack_trace: err?.stack || '',
              payload_resumo: { destino: data.destino },
              idioma,
            },
            userId,
          );
          addToast('Guia exibido com sugestões locais (IA externa indisponível).', 'info');
        },
        idioma,
      );
    } catch (err) {
      if (versao !== pedido.current) return;
      setErroApi(
        err.status === 409
          ? 'Esta rota já está sendo calculada. Aguarde um instante.'
          : err.status === 422
            ? 'Confira os dados da viagem e tente novamente.'
            : 'Não foi possível criar o roteiro. Confira as cidades e tente novamente.',
      );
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
          userId,
        );
        addToast(
          'Serviço temporariamente instável. Falha registrada para suporte automático.',
          'error',
        );
      }
    } finally {
      if (versao === pedido.current) setCarregando(false);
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
        userId,
      );
      addToast(`Erro ao excluir: ${err.message}`, 'error');
    }
  };

  const alternarVisitaAtrativo = async (atrativo, visitado) => {
    if (!roteiroAtual) return;
    try {
      await marcarVisitaApi(roteiroAtual.id, atrativo, visitado, userId, idioma);
      const atualizar = (prev) => {
        if (prev?.id !== roteiroAtual.id) return prev;
        const visitados = new Set(prev.atrativos_visitados || []);
        if (visitado) visitados.add(atrativo);
        else visitados.delete(atrativo);
        return { ...prev, atrativos_visitados: Array.from(visitados) };
      };
      setRoteiroAtual(atualizar);
      setViagensSalvas((lista) => lista.map(atualizar));
    } catch (err) {
      addToast('Não foi possível salvar a visita. Tente novamente.', 'error');
      reportarErroDlqApi(
        {
          origem: 'frontend:useViagem',
          endpoint: `/roteiros/${roteiroAtual.id}/visitas`,
          erro: err?.message || 'Falha ao marcar visita',
          stack_trace: err?.stack || '',
          payload_resumo: { atrativo },
          idioma,
        },
        userId,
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
        idiomaEnvio,
      );
      addToast(
        `Solicitação de envio aceita via ${canal === 'email' ? 'E-mail' : 'WhatsApp'}; entrega não confirmada.`,
        'info',
      );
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
        userId,
      );
      addToast('Não foi possível despachar agora. O incidente foi enviado ao suporte.', 'error');
      throw err;
    } finally {
      setDespachando(false);
    }
  };

  return {
    roteiroAtual,
    erroApi,
    erroHistorico,
    lendoHistorico,
    setRoteiroAtual: (viagem) => {
      pedido.current++;
      setTextoGuiaStream('');
      setCarregando(false);
      setStreamingGuia(false);
      setErroApi('');
      setRoteiroAtual(viagem);
    },
    viagensSalvas,
    carregando,
    streamingGuia,
    textoGuiaStream,
    diagnosticoGuiaStream,
    despachando,
    planejarViagem,
    excluirViagem,
    alternarVisitaAtrativo,
    despacharRoteiro,
    recarregarViagens: carregarViagens,
  };
}
