import 'package:flutter/material.dart';

import 'api.dart';
import 'modelos.dart';
import 'tema.dart';
import 'widgets.dart';

/// Cartão do docente, no mesmo formato da prancha do site.
class CartaoDocente extends StatelessWidget {
  const CartaoDocente({super.key, required this.d, required this.ordem, required this.posicaoLista, required this.catalogoSelos, required this.onAbrir});
  final Docente d;
  final String ordem;
  final int? posicaoLista; // posição na lista atual (ordenação por dimensão ou aprovação)
  final Map<String, Selo> catalogoSelos;
  final VoidCallback onAbrir;

  @override
  Widget build(BuildContext context) {
    final g = context.g;
    final porOutra = ordem != 'score';
    final posicao = porOutra ? posicaoLista : d.posicaoGeral;
    final selos = d.selos.where((s) => s != 'GESTAO' && s != 'INGRESSO_RECENTE').toList();
    final flags = situacoes.entries.where((e) => d.flags[e.key] == true && e.key != 'flag_cargo_gestao').map((e) => e.value).toList();

    return Moldura(
      destaque: d.estrelas == 5,
      padding: const EdgeInsets.fromLTRB(16, 14, 16, 16),
      child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
        if (d.elegivel)
          Row(children: [
            Text('Nº ${numeroEdicao(posicao)}', style: g.maquina(12, peso: FontWeight.w700)),
            if (porOutra) Flexible(child: Text(' · em ${opcoesOrdem[ordem]}', style: g.maquina(12), overflow: TextOverflow.ellipsis)),
            const Spacer(),
            if (d.posicaoUnidade != null) Text('${d.posicaoUnidade}ª no depto.', style: g.maquina(12, cor: g.ink2)),
          ])
        else
          const Align(alignment: Alignment.centerLeft, child: Carimbo('Fora da ordenação')),
        const SizedBox(height: 8),
        Text(d.nome, maxLines: 2, overflow: TextOverflow.ellipsis, style: g.titulo(19, peso: FontWeight.w700)),
        Text('${nomeUnidade(d.unidade.nome)}${d.centro.sigla != null ? ' · ${d.centro.sigla}' : ''}',
            maxLines: 2, overflow: TextOverflow.ellipsis, style: g.texto(12.5, cor: g.ink2, estilo: FontStyle.italic)),
        const SizedBox(height: 8),
        const FileteDuplo(),
        const SizedBox(height: 10),
        Row(crossAxisAlignment: CrossAxisAlignment.end, children: [
          Expanded(
            child: d.estrelas != null
                ? Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                    Estrelas(d.estrelas, tamanho: 20),
                    const SizedBox(height: 2),
                    Text('${d.estrelas}★ ${d.classificacao ?? ''}'.toUpperCase(), style: g.rotulo(11, cor: g.stamp, peso: FontWeight.w600)),
                  ])
                : Text('Sem estrelas e sem posição no ranking.', style: g.maquina(12, cor: g.ink2)),
          ),
          Column(crossAxisAlignment: CrossAxisAlignment.end, children: [
            Text(fmt1(d.score), style: g.titulo(46)),
            Text('de 100 pontos', style: g.maquina(11, cor: g.ink2)),
          ]),
        ]),
        const SizedBox(height: 10),
        BarrasDimensao(d.notas, destaque: dimensoes.contains(ordem) ? ordem : null),
        if (selos.isNotEmpty || d.flags['flag_cargo_gestao'] == true) ...[
          const SizedBox(height: 10),
          Wrap(spacing: 6, runSpacing: 6, children: [
            for (final s in selos) SeloChip(catalogoSelos[s]?.nome ?? s),
            if (d.flags['flag_cargo_gestao'] == true) const SeloChip('Direção/chefia', losango: false),
          ]),
        ],
        if (flags.isNotEmpty) ...[
          const SizedBox(height: 6),
          Wrap(spacing: 6, runSpacing: 6, children: [for (final f in flags) SituacaoChip(f)]),
        ],
        const SizedBox(height: 10),
        Container(height: 1, color: g.ink2.withValues(alpha: 0.5)),
        const SizedBox(height: 6),
        Text.rich(TextSpan(style: g.maquina(12, cor: g.ink2), children: [
          TextSpan(text: 'RELATOS DE ESTUDANTES: ', style: g.rotulo(10.5)),
          if (d.relatos.total > 0) ...[
            TextSpan(text: '${fmt1(d.relatos.taxa)}% aprovação', style: g.maquina(12, peso: FontWeight.w700)),
            TextSpan(text: ' · ${d.relatos.total} relato${d.relatos.total == 1 ? '' : 's'}'),
          ] else
            const TextSpan(text: 'nenhum ainda', style: TextStyle(fontStyle: FontStyle.italic)),
        ])),
        const SizedBox(height: 12),
        BotaoContorno('Como essa nota foi calculada →', onPressed: onAbrir),
      ]),
    );
  }
}
