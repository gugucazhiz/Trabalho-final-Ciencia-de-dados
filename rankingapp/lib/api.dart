// Cliente da API REST do ranking. URL configurável: flutter run --dart-define=API_URL=http://...
import 'dart:convert';

import 'package:http/http.dart' as http;
import 'package:shared_preferences/shared_preferences.dart';
import 'package:uuid/uuid.dart';

import 'modelos.dart';

const apiUrl = String.fromEnvironment('API_URL', defaultValue: 'https://ranking-docentes-ufrn-api.onrender.com');

class ErroApi implements Exception {
  ErroApi(this.mensagem);
  final String mensagem;
  @override
  String toString() => mensagem;
}

class Pagina<T> {
  const Pagina(this.total, this.itens);
  final int total;
  final List<T> itens;
}

class Api {
  Api({http.Client? cliente}) : _http = cliente ?? http.Client();
  final http.Client _http;
  String? _dispositivo;

  /// UUID anônimo deste aparelho: só serve para trocar ou apagar o próprio relato.
  Future<String> dispositivo() async {
    if (_dispositivo != null) return _dispositivo!;
    final prefs = await SharedPreferences.getInstance();
    var id = prefs.getString('gazeta.dispositivo');
    if (id == null) {
      id = const Uuid().v4();
      await prefs.setString('gazeta.dispositivo', id);
    }
    return _dispositivo = id;
  }

  Uri _uri(String caminho, [List<MapEntry<String, String>> params = const []]) {
    final query = params.map((e) => '${Uri.encodeQueryComponent(e.key)}=${Uri.encodeQueryComponent(e.value)}').join('&');
    return Uri.parse('$apiUrl$caminho${query.isEmpty ? '' : '?$query'}');
  }

  Future<dynamic> _pedir(Future<http.Response> Function() req) async {
    final http.Response r;
    try {
      r = await req().timeout(const Duration(seconds: 90)); // a API gratuita pode estar acordando
    } catch (_) {
      throw ErroApi('Sem conexão com a API. Verifique a internet e tente de novo.');
    }
    final corpo = r.body.isEmpty ? null : jsonDecode(utf8.decode(r.bodyBytes));
    if (r.statusCode >= 400) {
      final detalhe = corpo is Map && corpo['detail'] is String ? corpo['detail'] as String : 'Erro ${r.statusCode}';
      throw ErroApi(detalhe);
    }
    return corpo;
  }

  Future<Pagina<Docente>> docentes(Filtros f, {int offset = 0, int limit = 30}) async {
    final j = await _pedir(() => _http.get(_uri('/docentes', [
          ...f.parametros(),
          MapEntry('ordem', f.ordem),
          MapEntry('limit', '$limit'),
          MapEntry('offset', '$offset'),
        ]))) as Map<String, dynamic>;
    return Pagina(j['total'] as int, (j['itens'] as List).map((d) => Docente.json(d as Map<String, dynamic>)).toList());
  }

  Future<Estatisticas> estatisticas(Filtros f) async =>
      Estatisticas.json(await _pedir(() => _http.get(_uri('/docentes/estatisticas', f.parametros()))) as Map<String, dynamic>);

  Future<Docente> docente(String siape) async =>
      Docente.json(await _pedir(() => _http.get(_uri('/docentes/$siape'))) as Map<String, dynamic>);

  Future<Metodologia> metodologia() async =>
      Metodologia.json(await _pedir(() => _http.get(_uri('/metodologia'))) as Map<String, dynamic>);

  Future<List<OpcaoUnidade>> centros() async {
    final l = await _pedir(() => _http.get(_uri('/centros'))) as List;
    return l.map((c) => OpcaoUnidade(c['id'] as int, (c['sigla'] ?? c['nome']) as String)).toList();
  }

  Future<List<OpcaoUnidade>> unidades(int centro) async {
    final l = await _pedir(() => _http.get(_uri('/unidades', [MapEntry('centro', '$centro')]))) as List;
    return l.map((c) => OpcaoUnidade(c['id'] as int, nomeUnidade(c['nome'] as String?))).toList()
      ..sort((a, b) => a.rotulo.compareTo(b.rotulo));
  }

  Future<List<OpcaoDisciplina>> buscarDisciplinas(String q) async {
    final l = await _pedir(() => _http.get(_uri('/disciplinas', [MapEntry('q', q), const MapEntry('limit', '20')]))) as List;
    return l.map((d) => OpcaoDisciplina.json(d as Map<String, dynamic>)).toList();
  }

  Future<DisciplinasDoDocente> disciplinasDoDocente(String siape) async {
    final disp = await dispositivo();
    return DisciplinasDoDocente.json(
        await _pedir(() => _http.get(_uri('/docentes/$siape/disciplinas'), headers: {'X-Dispositivo': disp}))
            as Map<String, dynamic>);
  }

  Future<DisciplinasDoDocente> enviarRelato(String siape, String idComponente, String resultado) async {
    final disp = await dispositivo();
    return DisciplinasDoDocente.json(await _pedir(() => _http.put(
          _uri('/docentes/$siape/disciplinas/${Uri.encodeComponent(idComponente)}/relato'),
          headers: {'X-Dispositivo': disp, 'Content-Type': 'application/json'},
          body: jsonEncode({'resultado': resultado}),
        )) as Map<String, dynamic>);
  }

  Future<DisciplinasDoDocente> apagarRelato(String siape, String idComponente) async {
    final disp = await dispositivo();
    return DisciplinasDoDocente.json(await _pedir(() => _http.delete(
          _uri('/docentes/$siape/disciplinas/${Uri.encodeComponent(idComponente)}/relato'),
          headers: {'X-Dispositivo': disp},
        )) as Map<String, dynamic>);
  }
}

// ---------------------------------------------------------------- formatação (pt-BR)
String fmt1(double? v) => v == null ? '—' : v.toStringAsFixed(1).replaceAll('.', ',');
String fmtInt(num? v) {
  if (v == null) return '—';
  final s = v.round().abs().toString();
  final b = StringBuffer(v < 0 ? '-' : '');
  for (var i = 0; i < s.length; i++) {
    if (i > 0 && (s.length - i) % 3 == 0) b.write('.');
    b.write(s[i]);
  }
  return b.toString();
}

String numeroEdicao(int? n) => n == null ? '—' : n.toString().padLeft(4, '0');

const _particulas = {'de', 'da', 'do', 'das', 'dos', 'e', 'em', 'para', 'a', 'o'};
const _siglas = {'UFRN', 'RN', 'IMD', 'EAJ', 'NEI', 'CERES', 'FACISA', 'EMCM', 'ECT', 'CCS', 'CT', 'CB', 'CE', 'CCET', 'CCSA', 'CCHLA'};

/// "DEPARTAMENTO DE FISICA" -> "Departamento de Fisica", preservando siglas.
String nomeUnidade(String? nome) {
  if (nome == null || nome.isEmpty) return '—';
  final t = nome.trim().split(RegExp(r'\s+'));
  return [
    for (var i = 0; i < t.length; i++)
      () {
        final p = t[i];
        final junto = (i == 0 && t.length > 1 && t[1] == '-') || (i == t.length - 1 && i > 0 && t[i - 1] == '-');
        final ehSigla = !RegExp(r'[a-zà-ý]').hasMatch(p) && (_siglas.contains(p) || p.contains('/') || junto);
        if (p == '-' || ehSigla) return p;
        final l = p.toLowerCase();
        if (i > 0 && _particulas.contains(l)) return l;
        return l.isEmpty ? l : l[0].toUpperCase() + l.substring(1);
      }(),
  ].join(' ');
}
