import 'package:flutter/material.dart';

import '../api.dart';
import '../modelos.dart';
import '../tema.dart';
import '../widgets.dart';

/// "Como calculamos" (resumo): fórmula, indicadores, tratamento, estrelas e selos, relatos, limitações.
class TelaMetodologia extends StatefulWidget {
  const TelaMetodologia({super.key, required this.api});
  final Api api;
  @override
  State<TelaMetodologia> createState() => _TelaMetodologiaState();
}

class _TelaMetodologiaState extends State<TelaMetodologia> {
  late Future<Metodologia> _met = widget.api.metodologia();

  @override
  Widget build(BuildContext context) {
    final g = context.g;
    return Scaffold(
      appBar: AppBar(
        backgroundColor: g.surface,
        surfaceTintColor: Colors.transparent,
        foregroundColor: g.ink,
        elevation: 0,
        shape: Border(bottom: BorderSide(color: g.ink)),
        title: Text('COMO CALCULAMOS', style: g.titulo(16)),
      ),
      body: FutureBuilder<Metodologia>(
        future: _met,
        builder: (context, snap) {
          if (snap.hasError) {
            return Center(child: ErroComRetentar('${snap.error}', onRetentar: () => setState(() => _met = widget.api.metodologia())));
          }
          if (!snap.hasData) return const Center(child: Carregando('Abrindo o suplemento…'));
          return _Conteudo(m: snap.data!);
        },
      ),
    );
  }
}

class _Conteudo extends StatelessWidget {
  const _Conteudo({required this.m});
  final Metodologia m;

  @override
  Widget build(BuildContext context) {
    final g = context.g;
    Widget paragrafo(String t) => Padding(padding: const EdgeInsets.only(bottom: 8), child: Text(t, style: g.texto(15)));
    return ListView(
      padding: const EdgeInsets.fromLTRB(16, 18, 16, 40),
      children: [
        Text('SUPLEMENTO ESPECIAL · METODOLOGIA v${m.versao}', textAlign: TextAlign.center, style: g.rotulo(11)),
        const SizedBox(height: 18),
        const TituloParte('I', 'A fórmula'),
        const SizedBox(height: 8),
        Container(
          padding: const EdgeInsets.all(12),
          decoration: BoxDecoration(color: g.surface, border: Border.all(color: g.ink)),
          child: Text('Nota = ${dimensoes.map((d) => '${m.pesos[d]!.toStringAsFixed(2).replaceAll('.', ',')} × N${nomeDimensao[d]}').join(' + ')}',
              style: g.maquina(13)),
        ),
        const SizedBox(height: 8),
        Container(
          height: 30,
          decoration: BoxDecoration(border: Border.all(color: g.ink)),
          child: Row(children: [
            for (final d in dimensoes)
              Expanded(
                flex: (m.pesos[d]! * 100).round(),
                child: DecoratedBox(
                  decoration: BoxDecoration(color: g.corDimensao(d), border: Border(right: BorderSide(color: g.ink))),
                  child: CustomPaint(
                    painter: Hachura(d, g.hatch),
                    child: Center(
                      child: Container(
                        color: g.surface,
                        padding: const EdgeInsets.symmetric(horizontal: 3),
                        child: Text('${fmtInt(m.pesos[d]! * 100)}%', style: g.maquina(11, peso: FontWeight.w700)),
                      ),
                    ),
                  ),
                ),
              ),
          ]),
        ),
        const SizedBox(height: 10),
        paragrafo('Cada N vai de 0 a 100 e é a média ponderada dos indicadores da dimensão, já normalizados dentro do departamento. '
            'Uma dimensão sem dado aplicável não vira zero: sai da conta e seu peso é redistribuído. '
            'Quem exerceu direção ou chefia recebe +${fmtInt(m.bonusGestao)} pontos (teto 100).'),
        const SizedBox(height: 18),
        const TituloParte('II', 'Indicadores'),
        const SizedBox(height: 6),
        for (final i in m.indicadores)
          Container(
            padding: const EdgeInsets.symmetric(vertical: 9),
            decoration: BoxDecoration(border: Border(bottom: BorderSide(color: g.ink2.withValues(alpha: 0.5), width: 0.6))),
            child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Row(children: [
                Text(nomeDimensao[i.dimensao]!.toUpperCase(), style: g.rotulo(10.5, cor: g.ink2)),
                const Spacer(),
                Text('peso ${fmtInt(i.peso * 100)}%', style: g.maquina(12, peso: FontWeight.w700)),
              ]),
              Text(i.nome, style: g.texto(15, peso: FontWeight.w600)),
              Text(i.descricao, style: g.texto(13, cor: g.ink2)),
            ]),
          ),
        const SizedBox(height: 18),
        const TituloParte('III', 'Tratamento estatístico'),
        const SizedBox(height: 8),
        paragrafo('01 // Amortecimento bayesiano: turmas pequenas são puxadas para a média do departamento (k = ${fmtInt(m.kPrior)}).'),
        paragrafo('02 // Contagens em log(1 + x): de 0 para 3 projetos vale mais do que de 20 para 23.'),
        paragrafo('03 // Régua do departamento: do percentil 5 (vale 0) ao 95 (vale 100), para um caso extremo não achatar os colegas.'),
        paragrafo('04 // Não observado não é zero: se ninguém do grupo tem o dado, o indicador é desconsiderado.'),
        const SizedBox(height: 18),
        const TituloParte('IV', 'Estrelas e selos'),
        const SizedBox(height: 8),
        for (final f in m.faixas)
          Padding(
            padding: const EdgeInsets.symmetric(vertical: 3),
            child: Row(children: [
              Estrelas(f.estrelas, tamanho: 15),
              const SizedBox(width: 10),
              Text('${fmt1(f.minimo)} a ${fmt1(f.maximo)}', style: g.maquina(12.5)),
              const SizedBox(width: 10),
              Expanded(child: Text(f.rotulo.toUpperCase(), style: g.rotulo(11, cor: g.stamp, peso: FontWeight.w600))),
            ]),
          ),
        const SizedBox(height: 8),
        for (final s in m.selos)
          Padding(
            padding: const EdgeInsets.only(bottom: 6),
            child: Text.rich(TextSpan(children: [
              TextSpan(text: '◆ ', style: TextStyle(color: g.ouro)),
              TextSpan(text: '${s.nome.toUpperCase()}  ', style: g.rotulo(11, peso: FontWeight.w600)),
              TextSpan(text: s.criterio, style: g.texto(13, cor: g.ink2)),
            ])),
          ),
        const SizedBox(height: 18),
        const TituloParte('V', 'Relatos de estudantes'),
        const SizedBox(height: 8),
        paragrafo('Estudantes podem relatar, de forma anônima, se foram aprovados ou reprovados numa disciplina que o docente lecionou '
            'na janela do ranking. Os relatos não são verificados e não entram na nota: servem só para consulta e filtro. '
            'Cada aparelho pode enviar um relato por disciplina, e trocá-lo ou desfazê-lo depois.'),
        const SizedBox(height: 18),
        const TituloParte('VI', 'Limitações'),
        const SizedBox(height: 8),
        paragrafo('— O ranking mede só o que está em dados abertos. Publicações e orientações de pós-graduação só têm dados até 2020.'),
        paragrafo('— A extensão credita só o coordenador.'),
        paragrafo('— Parte da docência do ensino básico pode não estar no dataset de turmas.'),
        paragrafo('— As notas são relativas ao departamento e mudam quando colegas entram ou saem.'),
        const SizedBox(height: 10),
        Text('Fontes: dados.ufrn.br e abas públicas do SIGAA. Projeto independente, sem vínculo oficial com a UFRN.',
            style: g.texto(12.5, cor: g.ink2, estilo: FontStyle.italic)),
      ],
    );
  }
}
