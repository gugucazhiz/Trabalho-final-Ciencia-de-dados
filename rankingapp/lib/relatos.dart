import 'package:flutter/material.dart';

import 'api.dart';
import 'modelos.dart';
import 'tema.dart';
import 'widgets.dart';

/// "IV. Relatos de estudantes": taxa geral, formulário (aprovado/reprovado) e resumo por disciplina.
/// Os relatos NÃO entram na nota.
class SecaoRelatos extends StatefulWidget {
  const SecaoRelatos({super.key, required this.api, required this.siape, required this.onAlterado});
  final Api api;
  final String siape;
  final VoidCallback onAlterado;

  @override
  State<SecaoRelatos> createState() => _SecaoRelatosState();
}

class _SecaoRelatosState extends State<SecaoRelatos> {
  DisciplinasDoDocente? _dados;
  String? _erro, _escolhida;
  bool _enviando = false, _todas = false;
  ({bool erro, String texto})? _aviso;

  @override
  void initState() {
    super.initState();
    _carregar();
  }

  Future<void> _carregar() async {
    setState(() => _erro = null);
    try {
      final d = await widget.api.disciplinasDoDocente(widget.siape);
      if (!mounted) return;
      setState(() {
        _dados = d;
        _escolhida ??= d.disciplinas.isEmpty ? null : d.disciplinas.first.id;
      });
    } catch (e) {
      if (mounted) setState(() => _erro = '$e');
    }
  }

  Future<void> _agir(Future<DisciplinasDoDocente> Function() acao, String sucesso) async {
    setState(() {
      _enviando = true;
      _aviso = null;
    });
    try {
      final d = await acao();
      if (!mounted) return;
      setState(() {
        _dados = d;
        _aviso = (erro: false, texto: sucesso);
      });
      widget.onAlterado();
    } catch (e) {
      if (mounted) setState(() => _aviso = (erro: true, texto: '$e'));
    } finally {
      if (mounted) setState(() => _enviando = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final g = context.g;
    if (_erro != null) return ErroComRetentar('Os relatos não puderam ser carregados ($_erro).', onRetentar: _carregar);
    final dados = _dados;
    if (dados == null) return const Carregando('Buscando os relatos (a API pode levar até um minuto para acordar)…');
    if (dados.disciplinas.isEmpty) {
      return Text('Não há turmas deste docente na janela do ranking, então não há disciplinas para relatar.',
          style: g.texto(14, estilo: FontStyle.italic, cor: g.ink2));
    }
    final atual = dados.disciplinas.firstWhere((d) => d.id == _escolhida, orElse: () => dados.disciplinas.first);
    final ordenadas = [...dados.disciplinas]..sort((a, b) => b.relatos.total.compareTo(a.relatos.total));
    final lista = _todas ? ordenadas : ordenadas.take(8).toList();
    final geral = dados.geral;

    return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
      if (geral.total > 0)
        Wrap(crossAxisAlignment: WrapCrossAlignment.end, spacing: 10, runSpacing: 4, children: [
          Text('${fmt1(geral.taxa)}%', style: g.titulo(38)),
          Padding(
            padding: const EdgeInsets.only(bottom: 6),
            child: Text('de aprovação relatada · ${geral.total} relato${geral.total == 1 ? '' : 's'} '
                '(${geral.aprovados} aprov., ${geral.reprovados} reprov.)', style: g.maquina(12.5, cor: g.ink2)),
          ),
        ])
      else
        Text('Nenhum relato ainda. Seja o primeiro a contar como foi.', style: g.texto(14, estilo: FontStyle.italic)),
      const SizedBox(height: 14),
      Moldura(
        cor: g.surface2.withValues(alpha: 0.5),
        child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          Text('VOCÊ CURSOU COM ESTE DOCENTE? ESCOLHA A DISCIPLINA', style: g.rotulo(10.5)),
          const SizedBox(height: 6),
          DropdownButtonFormField<String>(
            initialValue: atual.id,
            isExpanded: true,
            dropdownColor: g.surface,
            style: g.texto(14),
            items: [
              for (final d in dados.disciplinas)
                DropdownMenuItem(value: d.id, child: Text('${d.rotulo} (${d.periodos.join(', ')})', overflow: TextOverflow.ellipsis)),
            ],
            onChanged: (v) => setState(() {
              _escolhida = v;
              _aviso = null;
            }),
          ),
          const SizedBox(height: 10),
          if (atual.meuRelato != null)
            Wrap(crossAxisAlignment: WrapCrossAlignment.center, spacing: 12, runSpacing: 6, children: [
              Text.rich(TextSpan(style: g.texto(14), children: [
                const TextSpan(text: 'Seu relato: '),
                TextSpan(
                    text: atual.meuRelato == 'APROVADO' ? 'APROVADO(A)' : 'REPROVADO(A)',
                    style: g.rotulo(12.5, cor: atual.meuRelato == 'REPROVADO' ? g.stamp : g.ink, peso: FontWeight.w600)),
              ])),
              TextButton(
                onPressed: _enviando ? null : () => _agir(() => widget.api.apagarRelato(widget.siape, atual.id), 'Relato apagado.'),
                child: Text('desfazer', style: g.texto(14).copyWith(decoration: TextDecoration.underline)),
              ),
              TextButton(
                onPressed: _enviando
                    ? null
                    : () => _agir(
                        () => widget.api.enviarRelato(widget.siape, atual.id, atual.meuRelato == 'APROVADO' ? 'REPROVADO' : 'APROVADO'),
                        'Relato trocado.'),
                child: Text('trocar', style: g.texto(14).copyWith(decoration: TextDecoration.underline)),
              ),
            ])
          else
            Row(children: [
              Expanded(
                child: BotaoTinta('Fui aprovado(a)',
                    onPressed: _enviando
                        ? null
                        : () => _agir(() => widget.api.enviarRelato(widget.siape, atual.id, 'APROVADO'), 'Obrigado! Seu relato foi registrado.')),
              ),
              const SizedBox(width: 8),
              Expanded(
                child: BotaoContorno('Fui reprovado(a)',
                    cor: g.stamp,
                    onPressed: _enviando
                        ? null
                        : () => _agir(() => widget.api.enviarRelato(widget.siape, atual.id, 'REPROVADO'), 'Obrigado! Seu relato foi registrado.')),
              ),
            ]),
          if (_aviso != null) ...[
            const SizedBox(height: 8),
            Text(_aviso!.texto, style: g.texto(13.5, cor: _aviso!.erro ? g.stamp : g.ink)),
          ],
          const SizedBox(height: 8),
          Text('Anônimo: guardamos só um código aleatório deste aparelho, para você poder trocar ou desfazer. '
              'Um relato por disciplina. Os relatos não são verificados e não entram na nota.',
              style: g.texto(12, cor: g.ink2, estilo: FontStyle.italic)),
        ]),
      ),
      const SizedBox(height: 14),
      Text('POR DISCIPLINA', style: g.rotulo(11, peso: FontWeight.w600)),
      Container(height: 2, color: g.ink, margin: const EdgeInsets.only(top: 4)),
      for (final d in lista)
        Container(
          padding: const EdgeInsets.symmetric(vertical: 8),
          decoration: BoxDecoration(border: Border(bottom: BorderSide(color: g.ink2.withValues(alpha: 0.5), width: 0.6))),
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Text.rich(TextSpan(children: [
              if (d.codigo != null) TextSpan(text: '${d.codigo}  ', style: g.maquina(12, peso: FontWeight.w700)),
              TextSpan(text: d.nome, style: g.texto(14)),
              if (d.meuRelato != null) TextSpan(text: '  (seu relato)', style: g.maquina(11, cor: g.ink2)),
            ])),
            const SizedBox(height: 4),
            Row(children: [
              Text(d.periodos.join(', '), style: g.maquina(11, cor: g.ink2)),
              const SizedBox(width: 10),
              Expanded(child: _BarraRelatos(d.relatos)),
            ]),
          ]),
        ),
      if (ordenadas.length > 8)
        Align(
          alignment: Alignment.centerLeft,
          child: TextButton(
            onPressed: () => setState(() => _todas = !_todas),
            child: Text(_todas ? 'Mostrar menos' : 'Ver todas as ${ordenadas.length} disciplinas',
                style: g.texto(14).copyWith(decoration: TextDecoration.underline)),
          ),
        ),
    ]);
  }
}

class _BarraRelatos extends StatelessWidget {
  const _BarraRelatos(this.r);
  final Agregado r;
  @override
  Widget build(BuildContext context) {
    final g = context.g;
    if (r.total == 0) return Text('sem relatos', textAlign: TextAlign.right, style: g.maquina(11.5, cor: g.ink2).copyWith(fontStyle: FontStyle.italic));
    return Row(children: [
      Expanded(
        child: Container(
          height: 10,
          decoration: BoxDecoration(border: Border.all(color: g.ink)),
          child: Row(children: [
            if (r.aprovados > 0) Expanded(flex: r.aprovados, child: Container(color: g.ink)),
            if (r.reprovados > 0) Expanded(
              flex: r.reprovados,
              child: DecoratedBox(
                decoration: BoxDecoration(color: g.stamp),
                child: CustomPaint(painter: Hachura('ensino', g.hatch), child: const SizedBox.expand()),
              ),
            ),
          ]),
        ),
      ),
      const SizedBox(width: 8),
      Text('${fmt1(r.taxa)}% · ${r.aprovados}✓ ${r.reprovados}✗', style: g.maquina(11.5, peso: FontWeight.w700)),
    ]);
  }
}
