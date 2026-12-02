import 'dart:async';

import 'package:flutter/material.dart';

import '../api.dart';
import '../cartao.dart';
import '../modelos.dart';
import '../tema.dart';
import '../widgets.dart';
import 'detalhe.dart';
import 'metodologia.dart';

class TelaRanking extends StatefulWidget {
  const TelaRanking({super.key, required this.api});
  final Api api;
  @override
  State<TelaRanking> createState() => _TelaRankingState();
}

class _TelaRankingState extends State<TelaRanking> {
  static const _pagina = 30;
  Filtros _f = const Filtros();
  final _docentes = <Docente>[];
  int _total = 0;
  bool _carregando = false, _fim = false;
  String? _erro;
  Estatisticas? _est;
  Metodologia? _met;
  List<OpcaoUnidade> _centros = const [];
  int _geracao = 0; // descarta respostas de buscas antigas
  Timer? _atraso;
  final _rolagem = ScrollController();
  final _busca = TextEditingController();

  @override
  void initState() {
    super.initState();
    _rolagem.addListener(() {
      if (_rolagem.position.pixels > _rolagem.position.maxScrollExtent - 900) _maisPagina();
    });
    widget.api.metodologia().then((m) => mounted ? setState(() => _met = m) : null).catchError((_) => null);
    widget.api.centros().then((c) => mounted ? setState(() => _centros = c) : null).catchError((_) => null);
    _recarregar();
  }

  @override
  void dispose() {
    _atraso?.cancel();
    _rolagem.dispose();
    _busca.dispose();
    super.dispose();
  }

  void _mudar(Filtros f) {
    setState(() => _f = f);
    _recarregar();
  }

  Future<void> _recarregar() async {
    final ger = ++_geracao;
    setState(() {
      _docentes.clear();
      _total = 0;
      _fim = false;
      _erro = null;
      _est = null;
    });
    widget.api.estatisticas(_f).then((e) {
      if (mounted && ger == _geracao) setState(() => _est = e);
    }).catchError((_) {});
    await _maisPagina(forcar: true);
  }

  Future<void> _maisPagina({bool forcar = false}) async {
    if ((_carregando && !forcar) || _fim) return;
    final ger = _geracao;
    setState(() => _carregando = true);
    try {
      final p = await widget.api.docentes(_f, offset: _docentes.length, limit: _pagina);
      if (!mounted || ger != _geracao) return;
      setState(() {
        _docentes.addAll(p.itens);
        _total = p.total;
        _fim = _docentes.length >= p.total;
      });
    } catch (e) {
      if (mounted && ger == _geracao) setState(() => _erro = '$e');
    } finally {
      if (mounted && ger == _geracao) setState(() => _carregando = false);
    }
  }

  void _abrir(Docente d) {
    Navigator.of(context).push(MaterialPageRoute(
      builder: (_) => TelaDetalhe(api: widget.api, siape: d.siape, metodologia: _met, onRelatoAlterado: _recarregar),
    ));
  }

  @override
  Widget build(BuildContext context) {
    final g = context.g;
    final catalogo = {for (final s in _met?.selos ?? <Selo>[]) s.codigo: s};
    return Scaffold(
      body: SafeArea(
        child: RefreshIndicator(
          color: g.stamp,
          onRefresh: _recarregar,
          child: CustomScrollView(
            controller: _rolagem,
            slivers: [
              SliverPadding(
                padding: const EdgeInsets.fromLTRB(16, 14, 16, 0),
                sliver: SliverList.list(children: [
                  const Cabecalho(),
                  Row(mainAxisAlignment: MainAxisAlignment.center, children: [
                    TextButton(
                      onPressed: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => TelaMetodologia(api: widget.api))),
                      child: Text('COMO CALCULAMOS', style: g.titulo(12, peso: FontWeight.w700).copyWith(letterSpacing: 1.4)),
                    ),
                  ]),
                  const AvisoLeitor(),
                  const SizedBox(height: 22),
                  const TituloSecao('Os números desta edição', icone: Icons.insights_outlined),
                  const SizedBox(height: 8),
                  _Numeros(est: _est, faixas: _met?.faixas, ativas: _f.estrelas, onEstrela: (n) {
                    final e = {..._f.estrelas};
                    e.contains(n) ? e.remove(n) : e.add(n);
                    _mudar(_f.copia(estrelas: e));
                  }),
                  const SizedBox(height: 22),
                  const TituloSecao('Procure a sua nota', icone: Icons.edit_outlined),
                  const SizedBox(height: 10),
                  Row(children: [
                    Expanded(
                      child: TextField(
                        controller: _busca,
                        style: g.texto(15),
                        decoration: const InputDecoration(hintText: 'Nome ou SIAPE', prefixIcon: Icon(Icons.search, size: 20)),
                        onChanged: (t) {
                          _atraso?.cancel();
                          _atraso = Timer(const Duration(milliseconds: 400), () => _mudar(_f.copia(busca: t)));
                        },
                      ),
                    ),
                    const SizedBox(width: 8),
                    BotaoContorno(_f.ativos ? 'Filtros •' : 'Filtros', onPressed: _abrirFiltros),
                  ]),
                  const SizedBox(height: 6),
                  Text('Relatos de aprovação são enviados por estudantes, de forma anônima e não verificada, e não entram na nota.',
                      textAlign: TextAlign.center, style: g.texto(12, cor: g.ink2, estilo: FontStyle.italic)),
                  const SizedBox(height: 18),
                  Row(children: [
                    Expanded(child: Container(height: 1, color: g.ink)),
                    Padding(
                      padding: const EdgeInsets.symmetric(horizontal: 10),
                      child: Text('OS DOCENTES · POR ${opcoesOrdem[_f.ordem]!.toUpperCase()}', style: g.titulo(14)),
                    ),
                    Expanded(child: Container(height: 1, color: g.ink)),
                  ]),
                  const SizedBox(height: 4),
                  Text(
                    _erro != null
                        ? ''
                        : _carregando && _docentes.isEmpty
                            ? 'Carregando…'
                            : _total == 0
                                ? 'Nenhum docente encontrado com esses filtros.'
                                : '${fmtInt(_total)} docentes${_f.disciplina != null ? ' · lecionaram ${_f.disciplina!.rotulo}' : ''}.',
                    textAlign: TextAlign.center,
                    style: g.texto(13, estilo: FontStyle.italic),
                  ),
                  const SizedBox(height: 14),
                ]),
              ),
              SliverPadding(
                padding: const EdgeInsets.symmetric(horizontal: 16),
                sliver: SliverList.separated(
                  itemCount: _docentes.length,
                  separatorBuilder: (_, _) => const SizedBox(height: 18),
                  itemBuilder: (_, i) => CartaoDocente(
                    d: _docentes[i],
                    ordem: _f.ordem,
                    posicaoLista: i + 1,
                    catalogoSelos: catalogo,
                    onAbrir: () => _abrir(_docentes[i]),
                  ),
                ),
              ),
              SliverToBoxAdapter(
                child: _erro != null
                    ? ErroComRetentar(_erro!, onRetentar: _recarregar)
                    : _carregando
                        ? Carregando(_docentes.isEmpty ? 'Rodando as prensas… (a API pode levar até um minuto para acordar)' : 'Carregando mais…')
                        : Padding(
                            padding: const EdgeInsets.all(24),
                            child: Text(_total == 0 ? '' : 'Fim da edição · exibindo ${fmtInt(_docentes.length)} de ${fmtInt(_total)}',
                                textAlign: TextAlign.center, style: g.texto(13, estilo: FontStyle.italic)),
                          ),
              ),
            ],
          ),
        ),
      ),
    );
  }

  Future<void> _abrirFiltros() async {
    final novo = await showModalBottomSheet<Filtros>(
      context: context,
      isScrollControlled: true,
      useSafeArea: true,
      builder: (_) => FolhaFiltros(api: widget.api, inicial: _f, centros: _centros, selos: _met?.selos ?? const []),
    );
    if (novo != null) _mudar(novo.copia(busca: _busca.text));
  }
}

class _Numeros extends StatelessWidget {
  const _Numeros({required this.est, required this.faixas, required this.ativas, required this.onEstrela});
  final Estatisticas? est;
  final List<Faixa>? faixas;
  final Set<int> ativas;
  final ValueChanged<int> onEstrela;

  @override
  Widget build(BuildContext context) {
    final g = context.g;
    final e = est;
    if (e == null) return const Carregando('Contando os números…');
    Widget numero(String valor, String rotulo) => Expanded(
          child: Padding(
            padding: const EdgeInsets.symmetric(vertical: 12),
            child: Column(children: [
              FittedBox(child: Text(valor, style: g.titulo(30))),
              const SizedBox(height: 2),
              Text(rotulo.toUpperCase(), textAlign: TextAlign.center, style: g.rotulo(9.5)),
            ]),
          ),
        );
    final maximo = e.distribuicao.values.fold<int>(1, (a, b) => b > a ? b : a);
    return Column(children: [
      Container(
        decoration: BoxDecoration(border: Border.symmetric(horizontal: BorderSide(color: g.ink))),
        child: Column(children: [
          Row(children: [
            numero(fmtInt(e.elegiveis), 'Docentes ranqueados'),
            Container(width: 1, height: 56, color: g.ink2),
            numero(fmt1(e.mediana), 'Nota mediana'),
          ]),
          Container(height: 1, color: g.ink2),
          Row(children: [
            numero(e.pct45 == null ? '—' : '${fmt1(e.pct45)}%', 'Com 4 ou 5 estrelas'),
            Container(width: 1, height: 56, color: g.ink2),
            numero(e.relatos.total == 0 ? '—' : '${fmt1(e.relatos.taxa)}%', 'Aprovação relatada'),
          ]),
        ]),
      ),
      const SizedBox(height: 10),
      Align(alignment: Alignment.centerLeft, child: Text('Distribuição por estrelas — toque para filtrar', style: g.texto(13, estilo: FontStyle.italic))),
      for (final n in [5, 4, 3, 2, 1])
        InkWell(
          onTap: () => onEstrela(n),
          child: Container(
            color: ativas.contains(n) ? g.surface : null,
            padding: const EdgeInsets.symmetric(vertical: 6, horizontal: 2),
            child: Row(children: [
              SizedBox(
                width: 118,
                child: Text('$n estrela${n > 1 ? 's' : ''} · ${faixas?.where((f) => f.estrelas == n).firstOrNull?.rotulo.replaceAll('Ativo / ', '').replaceAll('Desenvolvimento', 'desenv.') ?? ''}',
                    style: g.texto(12, cor: g.stamp, estilo: FontStyle.italic)),
              ),
              Expanded(
                child: Opacity(
                  opacity: ativas.isNotEmpty && !ativas.contains(n) ? 0.35 : 1,
                  child: BarraHachurada(valor: 100 * (e.distribuicao[n] ?? 0) / maximo, hachura: 'vertical', altura: 11),
                ),
              ),
              SizedBox(
                width: 52,
                child: Text(e.elegiveis == 0 ? '0%' : '${fmt1(100 * (e.distribuicao[n] ?? 0) / e.elegiveis)}%',
                    textAlign: TextAlign.right, style: g.maquina(12, cor: g.stamp, peso: FontWeight.w700)),
              ),
            ]),
          ),
        ),
    ]);
  }
}

/// Folha de filtros: centro, departamento, ordenação, etiqueta, disciplina e relatos.
class FolhaFiltros extends StatefulWidget {
  const FolhaFiltros({super.key, required this.api, required this.inicial, required this.centros, required this.selos});
  final Api api;
  final Filtros inicial;
  final List<OpcaoUnidade> centros;
  final List<Selo> selos;
  @override
  State<FolhaFiltros> createState() => _FolhaFiltrosState();
}

class _FolhaFiltrosState extends State<FolhaFiltros> {
  late Filtros _f = widget.inicial;
  List<OpcaoUnidade> _unidades = const [];
  List<OpcaoDisciplina> _opcoesDisc = const [];
  bool _buscandoDisc = false;
  Timer? _atraso;

  @override
  void initState() {
    super.initState();
    if (_f.centro != null) _carregarUnidades(_f.centro!);
  }

  @override
  void dispose() {
    _atraso?.cancel();
    super.dispose();
  }

  Future<void> _carregarUnidades(int centro) async {
    try {
      final u = await widget.api.unidades(centro);
      if (mounted) setState(() => _unidades = u);
    } catch (_) {}
  }

  void _buscarDisciplina(String t) {
    _atraso?.cancel();
    if (t.trim().length < 2) {
      setState(() => _opcoesDisc = const []);
      return;
    }
    _atraso = Timer(const Duration(milliseconds: 350), () async {
      setState(() => _buscandoDisc = true);
      try {
        final ops = await widget.api.buscarDisciplinas(t.trim());
        if (mounted) setState(() => _opcoesDisc = ops);
      } catch (_) {
        if (mounted) setState(() => _opcoesDisc = const []);
      } finally {
        if (mounted) setState(() => _buscandoDisc = false);
      }
    });
  }

  Widget _rotulo(String t) => Padding(padding: const EdgeInsets.only(top: 14, bottom: 6), child: Text(t.toUpperCase(), style: context.g.rotulo(11)));

  DropdownButtonFormField<T> _lista<T>(T? valor, Map<T?, String> opcoes, ValueChanged<T?> onChanged) => DropdownButtonFormField<T>(
        initialValue: valor,
        isExpanded: true,
        dropdownColor: context.g.surface,
        style: context.g.texto(14.5),
        items: [for (final e in opcoes.entries) DropdownMenuItem<T>(value: e.key, child: Text(e.value, overflow: TextOverflow.ellipsis))],
        onChanged: onChanged,
      );

  @override
  Widget build(BuildContext context) {
    final g = context.g;
    final etiqueta = _f.situacao != null ? 'sit:${_f.situacao}' : _f.selo != null ? 'selo:${_f.selo}' : '';
    return Padding(
      padding: EdgeInsets.only(bottom: MediaQuery.of(context).viewInsets.bottom),
      child: ListView(
        shrinkWrap: true,
        padding: const EdgeInsets.fromLTRB(18, 18, 18, 24),
        children: [
          Text('FILTROS', textAlign: TextAlign.center, style: g.titulo(20)),
          const SizedBox(height: 6),
          const FileteDuplo(),
          _rotulo('Centro'),
          _lista<int>(_f.centro, {null: 'Todos os centros', for (final c in widget.centros) c.id: c.rotulo}, (v) {
            setState(() {
              _f = _f.copia(centro: () => v, unidade: () => null);
              _unidades = const [];
            });
            if (v != null) _carregarUnidades(v);
          }),
          _rotulo('Departamento'),
          _lista<int>(
            _unidades.any((u) => u.id == _f.unidade) ? _f.unidade : null,
            {null: _f.centro == null ? 'Escolha um centro antes' : 'Todos os departamentos', for (final u in _unidades) u.id: u.rotulo},
            (v) => setState(() => _f = _f.copia(unidade: () => v)),
          ),
          _rotulo('Ordenar por'),
          _lista<String>(_f.ordem, {for (final e in opcoesOrdem.entries) e.key: e.value}, (v) => setState(() => _f = _f.copia(ordem: v ?? 'score'))),
          _rotulo('Etiqueta'),
          _lista<String>(etiqueta, {
            '': 'Todas',
            for (final e in situacoes.entries) 'sit:${e.key}': 'Situação: ${e.value}',
            for (final s in widget.selos.where((s) => s.codigo != 'GESTAO' && s.codigo != 'INGRESSO_RECENTE')) 'selo:${s.codigo}': 'Selo: ${s.nome}',
          }, (v) {
            final val = v ?? '';
            setState(() => _f = _f.copia(
                  situacao: () => val.startsWith('sit:') ? val.substring(4) : null,
                  selo: () => val.startsWith('selo:') ? val.substring(5) : null,
                ));
          }),
          _rotulo('Relatos de estudantes'),
          _lista<String>(_f.aprovacao, {for (final e in opcoesAprovacao.entries) e.key: e.value}, (v) => setState(() => _f = _f.copia(aprovacao: v ?? ''))),
          _rotulo('Disciplina que lecionou'),
          if (_f.disciplina != null)
            Container(
              padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
              decoration: BoxDecoration(color: g.surface, border: Border.all(color: g.ink)),
              child: Row(children: [
                Expanded(child: Text(_f.disciplina!.rotulo, style: g.texto(14))),
                TextButton(onPressed: () => setState(() => _f = _f.copia(disciplina: () => null)), child: Text('× tirar', style: g.rotulo(11))),
              ]),
            )
          else ...[
            TextField(
              style: g.texto(15),
              decoration: const InputDecoration(hintText: 'ex.: cálculo ou DIM0101'),
              onChanged: _buscarDisciplina,
            ),
            if (_buscandoDisc) Padding(padding: const EdgeInsets.all(8), child: Text('Procurando…', style: g.maquina(12, cor: g.ink2))),
            for (final op in _opcoesDisc)
              InkWell(
                onTap: () => setState(() {
                  _f = _f.copia(disciplina: () => op);
                  _opcoesDisc = const [];
                }),
                child: Container(
                  padding: const EdgeInsets.symmetric(vertical: 9, horizontal: 6),
                  decoration: BoxDecoration(border: Border(bottom: BorderSide(color: g.ink2.withValues(alpha: 0.4)))),
                  child: Text.rich(TextSpan(children: [
                    if (op.codigo != null) TextSpan(text: '${op.codigo}  ', style: g.maquina(12, peso: FontWeight.w700)),
                    TextSpan(text: op.nome, style: g.texto(14)),
                    TextSpan(text: '  ${op.docentes} docente${op.docentes == 1 ? '' : 's'}', style: g.maquina(11, cor: g.ink2)),
                  ])),
                ),
              ),
          ],
          const SizedBox(height: 22),
          Row(children: [
            Expanded(child: BotaoContorno('Limpar', onPressed: () => Navigator.pop(context, const Filtros()))),
            const SizedBox(width: 10),
            Expanded(child: BotaoTinta('Aplicar', onPressed: () => Navigator.pop(context, _f))),
          ]),
        ],
      ),
    );
  }
}
