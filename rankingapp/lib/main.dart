import 'package:flutter/material.dart';

import 'api.dart';
import 'tema.dart';
import 'telas/ranking.dart';

void main() {
  runApp(GazetaApp(api: Api()));
}

class GazetaApp extends StatelessWidget {
  const GazetaApp({super.key, required this.api});
  final Api api;

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Gazeta dos Docentes',
      debugShowCheckedModeBanner: false,
      theme: temaGazeta(Brightness.light),
      darkTheme: temaGazeta(Brightness.dark),
      home: TelaRanking(api: api),
    );
  }
}
