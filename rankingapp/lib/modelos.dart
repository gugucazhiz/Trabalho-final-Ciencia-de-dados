// Contrato com a API (api/app/main.py). Os relatos de aprovação NÃO entram no score.
import 'dart:math' as math;

const dimensoes = ['ensino', 'pesquisa', 'extensao', 'digital'];
const nomeDimensao = {'ensino': 'Ensino', 'pesquisa': 'Pesquisa', 'extensao': 'Extensão', 'digital': 'Transparência'};
const codigoDimensao = {'ENSINO': 'ensino', 'PESQUISA': 'pesquisa', 'EXTENSAO': 'extensao', 'DIGITAL': 'digital'};
const situacoes = {
  'flag_cargo_gestao': 'Direção/chefia',
  'flag_licenca_prolongada': 'Licença',
  'flag_afastado_capacitacao': 'Afastamento p/ capacitação',
  'flag_ingresso_recente': 'Ingresso recente',
  'flag_cedido': 'Cedido',
};

double? _num(dynamic v) => v == null ? null : (v as num).toDouble();

class Agregado {
  const Agregado({this.aprovados = 0, this.reprovados = 0, this.total = 0, this.taxa});
  final int aprovados, reprovados, total;
  final double? taxa;

  factory Agregado.json(Map<String, dynamic>? j) => j == null
      ? const Agregado()
      : Agregado(
          aprovados: j['aprovados'] as int? ?? 0,
          reprovados: j['reprovados'] as int? ?? 0,
          total: j['total'] as int? ?? 0,
          taxa: _num(j['taxa_aprovacao']),
        );
}

class Unidade {
  const Unidade(this.id, this.nome, this.sigla);
  final int? id;
  final String? nome, sigla;
  factory Unidade.json(Map<String, dynamic> j) => Unidade(j['id'] as int?, j['nome'] as String?, j['sigla'] as String?);
}

class Componente {
  Componente.json(Map<String, dynamic> j)
      : codigo = j['codigo'] as String,
        dimensao = codigoDimensao[j['dimensao']]!,
        valorBruto = _num(j['valor_bruto']),
        valorTratado = _num(j['valor_tratado']),
        grupoMin = _num(j['grupo_min']),
        grupoMax = _num(j['grupo_max']),
        normalizado = _num(j['normalizado']),
        pesoNaDimensao = _num(j['peso_na_dimensao']) ?? 0,
        pontos = _num(j['pontos']),
        observacao = j['observacao'] as String?;

  final String codigo, dimensao;
  final double? valorBruto, valorTratado, grupoMin, grupoMax, normalizado, pontos;
  final double pesoNaDimensao;
  final String? observacao;
}

class Docente {
  Docente.json(Map<String, dynamic> j)
      : siape = j['siape'] as String,
        nome = j['nome'] as String,
        unidade = Unidade.json(j['unidade'] as Map<String, dynamic>),
        centro = Unidade.json(j['centro'] as Map<String, dynamic>),
        nivelNormalizacao = (j['normalizacao'] as Map<String, dynamic>?)?['nivel'] as String? ?? 'UNIDADE',
        score = _num(j['score']),
        scoreBase = _num(j['score_base']),
        bonusGestao = _num(j['bonus_gestao']) ?? 0,
        estrelas = j['estrelas'] as int?,
        classificacao = j['classificacao'] as String?,
        posicaoGeral = j['posicao_geral'] as int?,
        posicaoUnidade = j['posicao_unidade'] as int?,
        percentil = _num(j['percentil']),
        notas = {for (final d in dimensoes) d: _num((j['notas'] as Map<String, dynamic>)[d])},
        pesosEfetivos = {for (final d in dimensoes) d: _num((j['pesos_efetivos'] as Map<String, dynamic>)[d]) ?? 0},
        flags = (j['flags'] as Map<String, dynamic>).map((k, v) => MapEntry(k, v == true)),
        elegivel = j['elegivel'] as bool? ?? true,
        selos = (j['selos'] as List).cast<String>(),
        confianca = _num(j['confianca']),
        resumo = (j['resumo'] as Map<String, dynamic>?) ?? const {},
        urlSigaa = j['url_sigaa'] as String? ?? '',
        relatos = Agregado.json(j['relatos'] as Map<String, dynamic>?),
        componentes = ((j['componentes'] as List?) ?? const []).map((c) => Componente.json(c as Map<String, dynamic>)).toList();

  final String siape, nome, nivelNormalizacao, urlSigaa;
  final Unidade unidade, centro;
  final double? score, scoreBase, percentil, confianca;
  final double bonusGestao;
  final int? estrelas, posicaoGeral, posicaoUnidade;
  final String? classificacao;
  final Map<String, double?> notas;
  final Map<String, double> pesosEfetivos;
  final Map<String, bool> flags;
  final bool elegivel;
  final List<String> selos;
  final Map<String, dynamic> resumo;
  final Agregado relatos;
  final List<Componente> componentes;
}

class Indicador {
  Indicador.json(Map<String, dynamic> j)
      : codigo = j['codigo'] as String,
        dimensao = codigoDimensao[j['dimensao']]!,
        nome = j['nome'] as String,
        descricao = j['descricao'] as String? ?? '',
        peso = _num(j['peso_na_dimensao']) ?? 0,
        fonte = j['dataset_fonte'] as String? ?? '',
        transformacao = j['transformacao'] as String? ?? 'LINEAR';
  final String codigo, dimensao, nome, descricao, fonte, transformacao;
  final double peso;
}

class Faixa {
  Faixa.json(Map<String, dynamic> j)
      : estrelas = j['estrelas'] as int,
        rotulo = j['rotulo'] as String,
        minimo = _num(j['score_min'])!,
        maximo = math.min(_num(j['score_max'])!, 100);
  final int estrelas;
  final String rotulo;
  final double minimo, maximo;
}

class Selo {
  Selo.json(Map<String, dynamic> j)
      : codigo = j['codigo'] as String,
        nome = j['nome'] as String,
        criterio = j['criterio'] as String? ?? '';
  final String codigo, nome, criterio;
}

class Metodologia {
  Metodologia.json(Map<String, dynamic> j)
      : versao = (j['metodologia'] as Map<String, dynamic>)['versao'] as String,
        pesos = ((j['metodologia'] as Map<String, dynamic>)['pesos'] as Map<String, dynamic>)
            .map((k, v) => MapEntry(codigoDimensao[k]!, (v as num).toDouble())),
        kPrior = _num((j['metodologia'] as Map<String, dynamic>)['k_prior']) ?? 10,
        bonusGestao = _num((j['metodologia'] as Map<String, dynamic>)['bonus_gestao']) ?? 5,
        faixas = (j['faixas'] as List).map((f) => Faixa.json(f as Map<String, dynamic>)).toList(),
        indicadores = (j['indicadores'] as List).map((i) => Indicador.json(i as Map<String, dynamic>)).toList(),
        selos = (j['selos'] as List).map((s) => Selo.json(s as Map<String, dynamic>)).toList();
  final String versao;
  final Map<String, double> pesos;
  final double kPrior, bonusGestao;
  final List<Faixa> faixas;
  final List<Indicador> indicadores;
  final List<Selo> selos;
}

class Estatisticas {
  Estatisticas.json(Map<String, dynamic> j)
      : total = j['total'] as int,
        elegiveis = j['elegiveis'] as int,
        mediana = _num(j['score_mediana']),
        pct45 = _num(j['pct_4_5_estrelas']),
        confianca = _num(j['confianca_media']),
        distribuicao = (j['distribuicao_estrelas'] as Map<String, dynamic>).map((k, v) => MapEntry(int.parse(k), v as int)),
        relatos = Agregado.json(j['relatos'] as Map<String, dynamic>?);
  final int total, elegiveis;
  final double? mediana, pct45, confianca;
  final Map<int, int> distribuicao;
  final Agregado relatos;
}

class Disciplina {
  Disciplina.json(Map<String, dynamic> j)
      : id = j['id'] as String,
        codigo = j['codigo'] as String?,
        nome = j['nome'] as String,
        periodos = ((j['periodos'] as List?) ?? const []).cast<String>(),
        relatos = Agregado.json(j['relatos'] as Map<String, dynamic>?),
        meuRelato = j['meu_relato'] as String?;
  final String id, nome;
  final String? codigo, meuRelato;
  final List<String> periodos;
  final Agregado relatos;
  String get rotulo => codigo == null ? nome : '$codigo · $nome';
}

class DisciplinasDoDocente {
  DisciplinasDoDocente.json(Map<String, dynamic> j)
      : disponiveis = j['relatos_disponiveis'] as bool? ?? false,
        geral = Agregado.json(j['geral'] as Map<String, dynamic>?),
        disciplinas = (j['disciplinas'] as List).map((d) => Disciplina.json(d as Map<String, dynamic>)).toList();
  final bool disponiveis;
  final Agregado geral;
  final List<Disciplina> disciplinas;
}

class OpcaoDisciplina {
  OpcaoDisciplina.json(Map<String, dynamic> j)
      : id = j['id'] as String,
        codigo = j['codigo'] as String?,
        nome = j['nome'] as String,
        docentes = j['docentes'] as int? ?? 0;
  final String id, nome;
  final String? codigo;
  final int docentes;
  String get rotulo => codigo == null ? nome : '$codigo · $nome';
}

class OpcaoUnidade {
  const OpcaoUnidade(this.id, this.rotulo);
  final int id;
  final String rotulo;
}

/// Filtros da lista (mesmos parâmetros de GET /docentes).
class Filtros {
  const Filtros({
    this.busca = '',
    this.centro,
    this.unidade,
    this.ordem = 'score',
    this.estrelas = const {},
    this.selo,
    this.situacao,
    this.disciplina,
    this.aprovacao = '',
  });
  final String busca, ordem, aprovacao; // aprovacao: '' | 'com' | 'min:70' | 'max:50'
  final int? centro, unidade;
  final Set<int> estrelas;
  final String? selo, situacao;
  final OpcaoDisciplina? disciplina;

  bool get ativos =>
      busca.isNotEmpty || centro != null || unidade != null || ordem != 'score' || estrelas.isNotEmpty ||
      selo != null || situacao != null || disciplina != null || aprovacao.isNotEmpty;

  Filtros copia({
    String? busca,
    int? Function()? centro,
    int? Function()? unidade,
    String? ordem,
    Set<int>? estrelas,
    String? Function()? selo,
    String? Function()? situacao,
    OpcaoDisciplina? Function()? disciplina,
    String? aprovacao,
  }) =>
      Filtros(
        busca: busca ?? this.busca,
        centro: centro != null ? centro() : this.centro,
        unidade: unidade != null ? unidade() : this.unidade,
        ordem: ordem ?? this.ordem,
        estrelas: estrelas ?? this.estrelas,
        selo: selo != null ? selo() : this.selo,
        situacao: situacao != null ? situacao() : this.situacao,
        disciplina: disciplina != null ? disciplina() : this.disciplina,
        aprovacao: aprovacao ?? this.aprovacao,
      );

  /// Parâmetros de consulta (lista de pares, porque `estrelas` se repete).
  List<MapEntry<String, String>> parametros() {
    final p = <MapEntry<String, String>>[];
    if (busca.trim().isNotEmpty) p.add(MapEntry('q', busca.trim()));
    if (centro != null) p.add(MapEntry('centro', '$centro'));
    if (unidade != null) p.add(MapEntry('unidade', '$unidade'));
    for (final e in estrelas) {
      p.add(MapEntry('estrelas', '$e'));
    }
    if (selo != null) p.add(MapEntry('selo', selo!));
    if (situacao != null) p.add(MapEntry('situacao', situacao!));
    if (disciplina != null) p.add(MapEntry('disciplina', disciplina!.id));
    if (aprovacao == 'com') p.add(const MapEntry('relatos_min', '1'));
    if (aprovacao.startsWith('min:')) p.add(MapEntry('aprovacao_min', aprovacao.substring(4)));
    if (aprovacao.startsWith('max:')) {
      // "< 50%": a API usa máximo inclusivo, então 49,9
      p.add(MapEntry('aprovacao_max', '${double.parse(aprovacao.substring(4)) - 0.1}'));
    }
    return p;
  }
}

const opcoesAprovacao = {
  '': 'Qualquer (com ou sem relatos)',
  'com': 'Com relatos de estudantes',
  'min:90': 'Aprovação relatada ≥ 90%',
  'min:70': 'Aprovação relatada ≥ 70%',
  'min:50': 'Aprovação relatada ≥ 50%',
  'max:50': 'Aprovação relatada < 50%',
};

const opcoesOrdem = {
  'score': 'Nota geral',
  'ensino': 'Ensino',
  'pesquisa': 'Pesquisa',
  'extensao': 'Extensão',
  'digital': 'Transparência',
  'aprovacao': 'Aprovação relatada',
};
