import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:rankingapp/api.dart';
import 'package:rankingapp/modelos.dart';
import 'package:shared_preferences/shared_preferences.dart';

Map<String, dynamic> docenteJson({String siape = '1', Map<String, dynamic>? relatos}) => {
      'siape': siape,
      'nome': 'Fulana de Tal',
      'unidade': {'id': 10, 'nome': 'DEPARTAMENTO DE FISICA', 'sigla': 'DF'},
      'centro': {'id': 439, 'nome': 'CCET', 'sigla': 'CCET'},
      'normalizacao': {'nivel': 'UNIDADE', 'id_grupo': 10},
      'score': 72.5,
      'score_base': 72.5,
      'bonus_gestao': 0,
      'estrelas': 4,
      'classificacao': 'Destaque',
      'posicao_geral': 12,
      'posicao_unidade': 2,
      'percentil': 95.1,
      'notas': {'ensino': 80, 'pesquisa': null, 'extensao': 60, 'digital': 70},
      'pesos_efetivos': {'ensino': 0.5, 'pesquisa': 0, 'extensao': 0.29, 'digital': 0.21},
      'flags': {'flag_cargo_gestao': true, 'flag_cedido': false},
      'elegivel': true,
      'selos': ['TRIPE_UNIVERSITARIO'],
      'confianca': 0.9,
      'resumo': {'turmas': 10},
      'url_sigaa': 'https://sigaa',
      'relatos': ?relatos,
    };

void main() {
  test('parâmetros dos filtros seguem a API', () {
    final f = const Filtros(busca: ' ana ', centro: 439, estrelas: {4, 5}, aprovacao: 'max:50')
        .copia(disciplina: () => OpcaoDisciplina.json({'id': '77', 'codigo': 'FIS0101', 'nome': 'FÍSICA I', 'docentes': 3}));
    final p = f.parametros().map((e) => '${e.key}=${e.value}').toList();
    expect(p, containsAll(['q=ana', 'centro=439', 'estrelas=4', 'estrelas=5', 'disciplina=77', 'aprovacao_max=49.9']));
    expect(const Filtros(aprovacao: 'com').parametros().single.key, 'relatos_min');
    expect(const Filtros().ativos, isFalse);
  });

  test('lista de docentes, com relatos e dimensão n/a', () async {
    final api = Api(cliente: MockClient((req) async {
      expect(req.url.path, '/docentes');
      expect(req.url.queryParametersAll['estrelas'], ['4']);
      return http.Response.bytes(
          utf8.encode(jsonEncode({
            'total': 1,
            'itens': [docenteJson(relatos: {'aprovados': 3, 'reprovados': 1, 'total': 4, 'taxa_aprovacao': 75.0})],
          })),
          200);
    }));
    final p = await api.docentes(const Filtros(estrelas: {4}));
    final d = p.itens.single;
    expect(p.total, 1);
    expect(d.notas['pesquisa'], isNull);
    expect(d.relatos.taxa, 75.0);
    expect(d.flags['flag_cargo_gestao'], isTrue);
  });

  test('relato envia o dispositivo e mostra a mensagem de erro da API', () async {
    SharedPreferences.setMockInitialValues({});
    String? dispositivo;
    final api = Api(cliente: MockClient((req) async {
      dispositivo = req.headers['X-Dispositivo'];
      return http.Response(jsonEncode({'detail': 'Muitos relatos em pouco tempo.'}), 429);
    }));
    await expectLater(api.enviarRelato('1', '77', 'APROVADO'), throwsA(isA<ErroApi>().having((e) => e.mensagem, 'mensagem', contains('Muitos'))));
    expect(dispositivo, matches(RegExp(r'^[0-9a-f-]{36}$')));
    // o mesmo aparelho mantém o mesmo identificador
    expect(await api.dispositivo(), dispositivo);
  });

  test('formatação pt-BR', () {
    expect(fmt1(72.46), '72,5');
    expect(fmtInt(2419), '2.419');
    expect(numeroEdicao(7), '0007');
    expect(nomeUnidade('CERES - DEPARTAMENTO DE GEOGRAFIA'), 'CERES - Departamento de Geografia');
  });
}
