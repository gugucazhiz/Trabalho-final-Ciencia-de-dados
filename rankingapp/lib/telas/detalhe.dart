import 'dart:math' as math;

import 'package:flutter/material.dart';
import 'package:url_launcher/url_launcher.dart';

import '../api.dart';
import '../modelos.dart';
import '../relatos.dart';
import '../tema.dart';
import '../widgets.dart';

/// "Como essa nota foi calculada": composição, indicadores, contexto e relatos.
class TelaDetalhe extends StatefulWidget {
  const TelaDetalhe({super.key, required this.api, required this.siape, required this.metodologia, required this.onRelatoAlterado});
  final Api api;
  final String siape;
  final Metodologia? metodologia;
  final VoidCallback onRelatoAlterado;

  @override
  State<TelaDetalhe> createState() => _TelaDetalheState();
}

class _TelaDetalheState extends State<TelaDetalhe> {
  late Future<Docente> _doc = widget.api.docente(widget.siape);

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
        title: Text('COMO ESSA NOTA FOI CALCULADA', style: g.maquina(12.5)),
      ),
      body: FutureBuilder<Docente>(
        future: _doc,
        builder: (context, snap) {
          if (snap.hasError) {
            return Center(
                child: ErroComRetentar('${snap.error}', onRetentar: () => setState(() => _doc = widget.api.docente(widget.siape))));
          }
          if (!snap.hasData) return const Center(child: Carregando('Abrindo a ficha do docente…'));
          return _Conteudo(api: widget.api, d: snap.data!, met: widget.metodologia, onRelatoAlterado: widget.onRelatoAlterado);
        },
      ),
    );
  }
}

String _valorLegivel(String codigo, double? v, {bool curto = false}) {
  if (v == null || v.isNaN) return '—';
  String dec2(double x) => x.toStringAsFixed(2).replaceAll('.', ',');
  final n = fmtInt(v);
  return switch (codigo) {
    'ENS_AVAL' => curto ? dec2(v) : '${dec2(v)} / 10',
    'ENS_CARGA' => curto ? n : '$n h/sem.',
    'PESQ_PROJETOS' => curto ? n : '$n projeto${v.round() == 1 ? '' : 's'}',
    'PESQ_IC' => curto ? n : '$n orientaç${v.round() == 1 ? 'ão' : 'ões'}',
    'PESQ_GRUPO' || 'DIG_CANAIS' => v >= 1 ? 'Sim' : 'Não',
    'EXT_ACOES' => curto ? n : '$n pts de ação',
    'EXT_DISCENTES' => curto ? n : '$n discentes',
    'DIG_PERFIL' => curto ? fmtInt(v * 5) : '${fmtInt(v * 5)} de 5 campos',
    'DIG_LATTES' => '${fmtInt(v * 100)}%',
    _ => fmt1(v),
  };
}

double? _limiteOriginal(double? v, String transformacao) => v == null ? null : (transformacao == 'LOG1P' ? math.exp(v) - 1 : v);

class _Conteudo extends StatelessWidget {
  const _Conteudo({required this.api, required this.d, required this.met, required this.onRelatoAlterado});
  final Api api;
  final Docente d;
  final Metodologia? met;
  final VoidCallback onRelatoAlterado;

  @override
  Widget build(BuildContext context) {
    final g = context.g;
    final pontos = {for (final dim in dimensoes) dim: d.notas[dim] == null ? null : d.notas[dim]! * d.pesosEfetivos[dim]!};
    final indicadores = {for (final i in met?.indicadores ?? <Indicador>[]) i.codigo: i};
    final selos = {for (final s in met?.selos ?? <Selo>[]) s.codigo: s};

    return ListView(
      padding: const EdgeInsets.fromLTRB(16, 18, 16, 40),
      children: [
        Text(d.nome, style: g.titulo(28)),
        Text('${nomeUnidade(d.unidade.nome)}${d.centro.sigla != null ? ' · ${d.centro.sigla}' : ''}',
            style: g.texto(14, cor: g.ink2, estilo: FontStyle.italic)),
        const SizedBox(height: 10),
        const FileteDuplo(),
        const SizedBox(height: 12),
        Wrap(crossAxisAlignment: WrapCrossAlignment.end, spacing: 14, runSpacing: 8, children: [
          Row(mainAxisSize: MainAxisSize.min, crossAxisAlignment: CrossAxisAlignment.baseline, textBaseline: TextBaseline.alphabetic, children: [
            Text(fmt1(d.score), style: g.titulo(58)),
            const SizedBox(width: 6),
            Text('de 100 pontos', style: g.maquina(12.5)),
          ]),
          if (d.estrelas != null)
            Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Estrelas(d.estrelas, tamanho: 24),
              Text('${d.estrelas}★ ${d.classificacao ?? ''}${d.posicaoUnidade != null ? ' · ${d.posicaoUnidade}ª no departamento' : ''}'.toUpperCase(),
                  style: g.rotulo(12, peso: FontWeight.w600)),
            ])
          else
            const Carimbo('Fora da ordenação · cedido'),
        ]),
        const SizedBox(height: 10),
        Wrap(spacing: 6, runSpacing: 6, children: [
          for (final s in d.selos.where((s) => s != 'GESTAO' && s != 'INGRESSO_RECENTE')) SeloChip(selos[s]?.nome ?? s),
          if (d.flags['flag_cargo_gestao'] == true) const SeloChip('Direção/chefia', losango: false),
          for (final e in situacoes.entries.where((e) => d.flags[e.key] == true && e.key != 'flag_cargo_gestao')) SituacaoChip(e.value),
        ]),
        const SizedBox(height: 8),
        Text(
          '${d.posicaoGeral != null ? '${d.posicaoGeral}ª posição geral · percentil ${fmt1(d.percentil)} · ' : ''}'
          'confiança da nota ${d.confianca == null ? '—' : '${fmtInt(d.confianca! * 100)}%'}',
          style: g.maquina(12, cor: g.ink2),
        ),

        // ---------------- I. composição
        const SizedBox(height: 28),
        const TituloParte('I', 'Composição da nota'),
        const SizedBox(height: 6),
        Text('Cada dimensão contribui com pontos proporcionais ao seu peso. Dimensão que não se aplica sai da conta e seu peso é redistribuído.',
            style: g.texto(14, cor: g.ink2)),
        const SizedBox(height: 10),
        Container(
          height: 28,
          decoration: BoxDecoration(color: g.surface2, border: Border.all(color: g.ink)),
          child: LayoutBuilder(builder: (context, c) {
            return Row(children: [
              for (final dim in dimensoes)
                if ((pontos[dim] ?? 0) > 0)
                  Container(
                    width: c.maxWidth * pontos[dim]! / 100,
                    decoration: BoxDecoration(color: g.corDimensao(dim), border: Border(right: BorderSide(color: g.ink))),
                    child: CustomPaint(painter: Hachura(dim, g.hatch), child: const SizedBox.expand()),
                  ),
              if (d.bonusGestao > 0) Container(width: c.maxWidth * d.bonusGestao / 100, color: g.ink),
            ]);
          }),
        ),
        const SizedBox(height: 10),
        for (final dim in dimensoes)
          _Linha(
            esquerda: Row(children: [
              Container(
                width: 14,
                height: 14,
                decoration: BoxDecoration(color: g.corDimensao(dim), border: Border.all(color: g.ink)),
                child: CustomPaint(painter: Hachura(dim, g.hatch)),
              ),
              const SizedBox(width: 8),
              Text(nomeDimensao[dim]!.toUpperCase(), style: g.rotulo(12.5)),
            ]),
            meio: d.notas[dim] == null ? 'n/a · peso redistribuído' : 'nota ${fmt1(d.notas[dim])} · peso ${fmt1(d.pesosEfetivos[dim]! * 100)}%',
            direita: pontos[dim] == null ? '—' : fmt1(pontos[dim]),
          ),
        _Linha(esquerda: Text('NOTA BASE', style: g.rotulo(12.5)), direita: fmt1(d.scoreBase)),
        if (d.bonusGestao > 0)
          _Linha(esquerda: Text('BÔNUS DE DIREÇÃO/CHEFIA', style: g.rotulo(12.5)), direita: '+${fmt1(d.bonusGestao)}'),
        const FileteDuplo(),
        Padding(
          padding: const EdgeInsets.symmetric(vertical: 8),
          child: Row(children: [
            Text('NOTA FINAL', style: g.titulo(17)),
            const Spacer(),
            Text(fmt1(d.score), style: g.titulo(19)),
          ]),
        ),

        // ---------------- II. indicadores
        const SizedBox(height: 24),
        const TituloParte('II', 'Indicadores, um a um'),
        const SizedBox(height: 6),
        Text('Valor bruto, onde ele cai na faixa do grupo (do percentil 5 ao 95), a nota normalizada e os pontos que entregou na dimensão.',
            style: g.texto(14, cor: g.ink2)),
        const SizedBox(height: 8),
        for (final dim in dimensoes) ...[
          Container(
            margin: const EdgeInsets.only(top: 10),
            padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 5),
            decoration: BoxDecoration(color: g.surface2, border: Border.symmetric(horizontal: BorderSide(color: g.ink))),
            child: Text(
              '${nomeDimensao[dim]!.toUpperCase()}${d.notas[dim] == null ? '' : '   nota ${fmt1(d.notas[dim])}'}',
              style: g.rotulo(12, peso: FontWeight.w600),
            ),
          ),
          if (d.notas[dim] == null)
            Padding(
              padding: const EdgeInsets.all(8),
              child: Text(
                'n/a — ${d.componentes.where((c) => c.dimensao == dim && c.observacao != null).map((c) => c.observacao).firstOrNull ?? 'sem dado aplicável no período.'} '
                'A dimensão não se aplica, não vale zero, e seu peso foi redistribuído.',
                style: g.texto(13, cor: g.ink2, estilo: FontStyle.italic),
              ),
            )
          else
            for (final c in d.componentes.where((c) => c.dimensao == dim))
              _Indicador(c: c, ind: indicadores[c.codigo]),
        ],

        // ---------------- III. contexto
        const SizedBox(height: 24),
        const TituloParte('III', 'Contexto considerado'),
        const SizedBox(height: 8),
        Text('— Turmas: ${d.resumo['turmas'] ?? 0} (${d.resumo['turmas_avaliadas'] ?? 0} com avaliação, '
            '${d.resumo['discentes_avaliadores'] ?? 0} discentes nessas turmas).', style: g.texto(14)),
        Text('— Semestres disponíveis para ensino: ${d.resumo['semestres_disponiveis'] ?? '—'} de 6.', style: g.texto(14)),
        for (final e in situacoes.entries.where((e) => d.flags[e.key] == true)) Text('— ${e.value}.', style: g.texto(14)),
        if (d.urlSigaa.isNotEmpty)
          Align(
            alignment: Alignment.centerLeft,
            child: TextButton(
              onPressed: () => launchUrl(Uri.parse(d.urlSigaa), mode: LaunchMode.externalApplication),
              child: Text('Perfil público no SIGAA ↗', style: g.texto(14).copyWith(decoration: TextDecoration.underline)),
            ),
          ),

        // ---------------- IV. relatos
        const SizedBox(height: 24),
        Container(height: 2, color: g.ink),
        const SizedBox(height: 18),
        const TituloParte('IV', 'Relatos de estudantes'),
        const SizedBox(height: 6),
        Text.rich(TextSpan(style: g.texto(14, cor: g.ink2), children: const [
          TextSpan(text: 'Aprovação e reprovação contadas por quem cursou disciplinas com este docente. Ficam à parte: '),
          TextSpan(text: 'não mudam a nota acima', style: TextStyle(fontWeight: FontWeight.w700)),
          TextSpan(text: ', só ajudam quem está escolhendo turma.'),
        ])),
        const SizedBox(height: 12),
        SecaoRelatos(api: api, siape: d.siape, onAlterado: onRelatoAlterado),
      ],
    );
  }
}

class _Linha extends StatelessWidget {
  const _Linha({required this.esquerda, this.meio, required this.direita});
  final Widget esquerda;
  final String? meio;
  final String direita;
  @override
  Widget build(BuildContext context) {
    final g = context.g;
    return Container(
      padding: const EdgeInsets.symmetric(vertical: 8, horizontal: 4),
      decoration: BoxDecoration(border: Border(bottom: BorderSide(color: g.ink2.withValues(alpha: 0.5), width: 0.6))),
      child: Row(children: [
        Expanded(
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            esquerda,
            if (meio != null) Padding(padding: const EdgeInsets.only(top: 2), child: Text(meio!, style: g.maquina(12, cor: g.ink2))),
          ]),
        ),
        Text(direita, style: g.maquina(14, peso: FontWeight.w700)),
      ]),
    );
  }
}

class _Indicador extends StatelessWidget {
  const _Indicador({required this.c, required this.ind});
  final Componente c;
  final Indicador? ind;

  @override
  Widget build(BuildContext context) {
    final g = context.g;
    final t = ind?.transformacao ?? 'LINEAR';
    double? pos;
    if (c.grupoMin != null && c.grupoMax != null && c.valorTratado != null) {
      final lo = c.grupoMin!, hi = c.grupoMax!;
      pos = hi > lo ? ((c.valorTratado! - lo) / (hi - lo)).clamp(0.0, 1.0) : (c.valorTratado! > lo ? 1.0 : 0.0);
    }
    return Container(
      padding: const EdgeInsets.symmetric(vertical: 9, horizontal: 4),
      decoration: BoxDecoration(border: Border(bottom: BorderSide(color: g.ink2.withValues(alpha: 0.5), width: 0.6))),
      child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
        Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Expanded(
            child: Text.rich(TextSpan(children: [
              TextSpan(text: ind?.nome ?? c.codigo, style: g.texto(14.5)),
              TextSpan(text: '  peso ${fmtInt(c.pesoNaDimensao * 100)}%', style: g.maquina(11, cor: g.ink2)),
            ])),
          ),
          Text(_valorLegivel(c.codigo, c.valorBruto), style: g.maquina(13, peso: FontWeight.w700)),
        ]),
        if (c.observacao != null) Text(c.observacao!, style: g.texto(12, cor: g.ink2, estilo: FontStyle.italic)),
        const SizedBox(height: 6),
        Row(children: [
          Text(_valorLegivel(c.codigo, _limiteOriginal(c.grupoMin, t), curto: true), style: g.maquina(10.5, cor: g.ink2)),
          const SizedBox(width: 6),
          Expanded(
            child: SizedBox(
              height: 14,
              child: LayoutBuilder(builder: (context, cons) {
                return Stack(clipBehavior: Clip.none, children: [
                  Positioned(left: 0, right: 0, top: 7, child: Container(height: 1, color: g.ink)),
                  Positioned(left: 0, top: 1, child: Container(width: 1, height: 12, color: g.ink)),
                  Positioned(right: 0, top: 1, child: Container(width: 1, height: 12, color: g.ink)),
                  if (pos != null)
                    Positioned(
                      left: cons.maxWidth * pos - 5,
                      top: 2,
                      child: Transform.rotate(angle: math.pi / 4, child: Container(width: 9, height: 9, color: g.stamp)),
                    ),
                ]);
              }),
            ),
          ),
          const SizedBox(width: 6),
          Text(_valorLegivel(c.codigo, _limiteOriginal(c.grupoMax, t), curto: true), style: g.maquina(10.5, cor: g.ink2)),
          const SizedBox(width: 14),
          SizedBox(width: 44, child: Text(c.normalizado == null ? 'n/a' : fmt1(c.normalizado), textAlign: TextAlign.right, style: g.maquina(12.5))),
          SizedBox(
              width: 44,
              child: Text(c.pontos == null ? '—' : fmt1(c.pontos), textAlign: TextAlign.right, style: g.maquina(12.5, peso: FontWeight.w700))),
        ]),
      ]),
    );
  }
}
