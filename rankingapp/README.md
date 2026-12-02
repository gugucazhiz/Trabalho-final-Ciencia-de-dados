# Gazeta dos Docentes — app Flutter

Versão mobile do Ranking dos Docentes da UFRN, no mesmo sistema visual do site ("Gazeta Acadêmica": papel, tinta e vermelho de carimbo; Playfair Display, Source Serif 4, Oswald e Courier Prime via `google_fonts`; hachuras por dimensão).

Tudo vem da API (`../api`): lista com filtros e paginação, estatísticas, detalhe "como essa nota foi calculada", metodologia e os **relatos de aprovação/reprovação** dos estudantes, que não entram na nota.

| Tela | Arquivo |
|---|---|
| Ranking: cabeçalho, números da edição, busca, folha de filtros (centro, departamento, ordenação, etiqueta, disciplina, relatos), cartões com rolagem infinita | `lib/telas/ranking.dart`, `lib/cartao.dart` |
| Detalhe: I. composição, II. indicadores com régua p5→p95, III. contexto, IV. relatos (enviar, trocar, desfazer) | `lib/telas/detalhe.dart`, `lib/relatos.dart` |
| Como calculamos | `lib/telas/metodologia.dart` |

## Rodar

```bash
flutter pub get
flutter run                                              # usa a API do Render
flutter run --dart-define=API_URL=http://10.0.2.2:8000   # API local no emulador Android
flutter test
```

O identificador anônimo do aparelho (para trocar ou desfazer o próprio relato) fica em `shared_preferences`.
A API gratuita do Render hiberna; a primeira abertura pode levar até um minuto.
