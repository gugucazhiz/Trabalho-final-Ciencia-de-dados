import 'package:flutter/material.dart';

import 'api.dart';
import 'modelos.dart';
import 'tema.dart';

/// Moldura de jornal: filete duplo (externo e interno).
class Moldura extends StatelessWidget {
  const Moldura({super.key, required this.child, this.padding = const EdgeInsets.all(16), this.destaque = false, this.cor});
  final Widget child;
  final EdgeInsets padding;
  final bool destaque; // 5 estrelas: anel externo em branco suave
  final Color? cor;

  @override
  Widget build(BuildContext context) {
    final g = context.g;
    final claro = Theme.of(context).brightness == Brightness.light;
    final anel = claro ? const Color(0xFFFFFDF8) : const Color(0xFF4A4336);
    return Container(
      padding: EdgeInsets.all(destaque ? 5 : 3),
      decoration: BoxDecoration(
        border: Border.all(color: destaque ? anel : g.ink, width: destaque ? 4 : 1),
        boxShadow: destaque ? [BoxShadow(color: g.ink.withValues(alpha: 0.18), spreadRadius: 2)] : null,
      ),
      child: Container(
        padding: padding,
        decoration: BoxDecoration(color: cor ?? g.surface, border: Border.all(color: g.ink)),
        child: child,
      ),
    );
  }
}

class FileteDuplo extends StatelessWidget {
  const FileteDuplo({super.key, this.cor});
  final Color? cor;
  @override
  Widget build(BuildContext context) {
    final c = cor ?? context.g.ink;
    return Column(children: [Container(height: 1, color: c), const SizedBox(height: 2), Container(height: 1, color: c)]);
  }
}

class Estrelas extends StatelessWidget {
  const Estrelas(this.n, {super.key, this.tamanho = 18});
  final int? n;
  final double tamanho;
  @override
  Widget build(BuildContext context) {
    if (n == null) return const SizedBox.shrink();
    final g = context.g;
    return Semantics(
      label: '$n de 5 estrelas',
      child: Row(mainAxisSize: MainAxisSize.min, children: [
        for (var i = 1; i <= 5; i++)
          Icon(i <= n! ? Icons.star_rounded : Icons.star_outline_rounded, size: tamanho, color: i <= n! ? g.stamp : g.ink2),
      ]),
    );
  }
}

/// Barra 0–100 com hachura. `cor` nula = vermelho de carimbo (cartões).
class BarraHachurada extends StatelessWidget {
  const BarraHachurada({super.key, required this.valor, required this.hachura, this.cor, this.altura = 12});
  final double? valor;
  final String hachura;
  final Color? cor;
  final double altura;

  @override
  Widget build(BuildContext context) {
    final g = context.g;
    if (valor == null) {
      return Container(height: altura, decoration: BoxDecoration(border: Border.all(color: g.ink2, width: 1)));
    }
    return Container(
      height: altura,
      decoration: BoxDecoration(color: g.surface2, border: Border.all(color: g.ink)),
      child: FractionallySizedBox(
        alignment: Alignment.centerLeft,
        widthFactor: (valor!.clamp(0, 100)) / 100,
        child: DecoratedBox(
          decoration: BoxDecoration(color: cor ?? g.stamp),
          child: CustomPaint(painter: Hachura(hachura, g.hatch), child: const SizedBox.expand()),
        ),
      ),
    );
  }
}

class BarrasDimensao extends StatelessWidget {
  const BarrasDimensao(this.notas, {super.key, this.destaque});
  final Map<String, double?> notas;
  final String? destaque;
  @override
  Widget build(BuildContext context) {
    final g = context.g;
    return Column(children: [
      for (final d in dimensoes)
        Padding(
          padding: const EdgeInsets.symmetric(vertical: 3),
          child: Semantics(
            label: notas[d] == null ? '${nomeDimensao[d]}: não se aplica' : '${nomeDimensao[d]}: ${fmt1(notas[d])} de 100',
            excludeSemantics: true,
            child: Row(children: [
              SizedBox(
                width: 108,
                child: Text(nomeDimensao[d]!.toUpperCase(),
                    style: g.rotulo(11, peso: destaque == d ? FontWeight.w700 : FontWeight.w400)),
              ),
              Expanded(child: BarraHachurada(valor: notas[d], hachura: d)),
              SizedBox(
                width: 46,
                child: Text(notas[d] == null ? 'n/a' : fmt1(notas[d]),
                    textAlign: TextAlign.right,
                    style: notas[d] == null
                        ? g.maquina(13, cor: g.ink2).copyWith(fontStyle: FontStyle.italic)
                        : g.maquina(13, cor: g.stamp, peso: FontWeight.w700)),
              ),
            ]),
          ),
        ),
    ]);
  }
}

/// Selo de conquista: caixa em tinta com losango dourado.
class SeloChip extends StatelessWidget {
  const SeloChip(this.texto, {super.key, this.losango = true});
  final String texto;
  final bool losango;
  @override
  Widget build(BuildContext context) {
    final g = context.g;
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 3),
      decoration: BoxDecoration(border: Border.all(color: g.ink)),
      child: Text.rich(TextSpan(children: [
        if (losango) TextSpan(text: '◆ ', style: TextStyle(color: g.ouro, fontSize: 10)),
        TextSpan(text: texto.toUpperCase(), style: g.rotulo(10, peso: FontWeight.w600)),
      ])),
    );
  }
}

/// Situação funcional: anotação datilografada em caixa tracejada (aqui, filete fino cinza).
class SituacaoChip extends StatelessWidget {
  const SituacaoChip(this.texto, {super.key});
  final String texto;
  @override
  Widget build(BuildContext context) {
    final g = context.g;
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 3),
      decoration: BoxDecoration(border: Border.all(color: g.ink2, width: 0.8)),
      child: Text(texto, style: g.maquina(11.5, cor: g.ink2)),
    );
  }
}

class Carimbo extends StatelessWidget {
  const Carimbo(this.texto, {super.key});
  final String texto;
  @override
  Widget build(BuildContext context) {
    final g = context.g;
    return Container(
      padding: const EdgeInsets.all(2),
      decoration: BoxDecoration(border: Border.all(color: g.stamp)),
      child: Container(
        padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
        decoration: BoxDecoration(border: Border.all(color: g.stamp)),
        child: Text(texto.toUpperCase(), style: g.rotulo(11, cor: g.stamp, peso: FontWeight.w600)),
      ),
    );
  }
}

/// Título de seção: filete grosso acima, caixa alta em Playfair, legenda em itálico.
class TituloSecao extends StatelessWidget {
  const TituloSecao(this.titulo, {super.key, this.legenda, this.icone});
  final String titulo;
  final String? legenda;
  final IconData? icone;
  @override
  Widget build(BuildContext context) {
    final g = context.g;
    return Column(children: [
      Container(height: 2, color: g.ink),
      const SizedBox(height: 14),
      Row(mainAxisAlignment: MainAxisAlignment.center, children: [
        if (icone != null) ...[Icon(icone, size: 20, color: g.ink), const SizedBox(width: 8)],
        Flexible(child: Text(titulo.toUpperCase(), textAlign: TextAlign.center, style: g.titulo(19))),
      ]),
      if (legenda != null) ...[
        const SizedBox(height: 4),
        Text(legenda!, textAlign: TextAlign.center, style: g.texto(13, estilo: FontStyle.italic)),
      ],
    ]);
  }
}

/// Título com numeral romano vermelho (detalhe da nota).
class TituloParte extends StatelessWidget {
  const TituloParte(this.numeral, this.titulo, {super.key});
  final String numeral, titulo;
  @override
  Widget build(BuildContext context) {
    final g = context.g;
    return Text.rich(TextSpan(children: [
      TextSpan(text: '$numeral. ', style: g.titulo(20, cor: g.stamp)),
      TextSpan(text: titulo.toUpperCase(), style: g.titulo(20)),
    ]));
  }
}

class BotaoTinta extends StatelessWidget {
  const BotaoTinta(this.texto, {super.key, required this.onPressed});
  final String texto;
  final VoidCallback? onPressed;
  @override
  Widget build(BuildContext context) {
    final g = context.g;
    return Material(
      color: onPressed == null ? g.ink.withValues(alpha: 0.4) : g.ink,
      child: InkWell(
        onTap: onPressed,
        child: Padding(
          padding: const EdgeInsets.symmetric(horizontal: 18, vertical: 12),
          child: Text(texto.toUpperCase(), textAlign: TextAlign.center, style: g.rotulo(12, cor: g.ouroSobreTinta, peso: FontWeight.w600)),
        ),
      ),
    );
  }
}

class BotaoContorno extends StatelessWidget {
  const BotaoContorno(this.texto, {super.key, required this.onPressed, this.cor});
  final String texto;
  final VoidCallback? onPressed;
  final Color? cor;
  @override
  Widget build(BuildContext context) {
    final g = context.g;
    final c = cor ?? g.ink;
    return InkWell(
      onTap: onPressed,
      child: Container(
        padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
        decoration: BoxDecoration(border: Border.all(color: onPressed == null ? c.withValues(alpha: 0.4) : c)),
        child: Text(texto.toUpperCase(), textAlign: TextAlign.center, style: g.rotulo(11.5, cor: c, peso: FontWeight.w600)),
      ),
    );
  }
}

/// Cabeçalho de jornal.
class Cabecalho extends StatelessWidget {
  const Cabecalho({super.key, this.compacto = false});
  final bool compacto;
  @override
  Widget build(BuildContext context) {
    final g = context.g;
    return Column(children: [
      Row(mainAxisAlignment: MainAxisAlignment.center, children: [
        Icon(Icons.school_outlined, size: 16, color: g.ouro),
        const SizedBox(width: 6),
        Text('POR ESTUDANTES, PARA ESTUDANTES', style: g.rotulo(11, peso: FontWeight.w600)),
      ]),
      const SizedBox(height: 4),
      FittedBox(child: Text('Gazeta dos Docentes', style: g.versalete(compacto ? 34 : 44, cor: g.stamp))),
      const SizedBox(height: 6),
      Text('RANKING DOS DOCENTES DA UFRN · NOTAS, INDICADORES E CONTAS ABERTAS AO PÚBLICO',
          textAlign: TextAlign.center, style: g.titulo(10.5, peso: FontWeight.w700)),
      const SizedBox(height: 10),
      Container(height: 2, color: g.ink),
      const SizedBox(height: 2),
      FileteDuplo(cor: g.ouro),
    ]);
  }
}

class AvisoLeitor extends StatelessWidget {
  const AvisoLeitor({super.key});
  @override
  Widget build(BuildContext context) {
    final g = context.g;
    return Moldura(
      cor: g.plane,
      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
      child: Text.rich(
        TextSpan(style: g.texto(13), children: [
          TextSpan(text: 'AVISO AO LEITOR · ', style: g.rotulo(11.5, peso: FontWeight.w600)),
          const TextSpan(text: 'Projeto independente, sem vínculo oficial com a UFRN. A nota é um retrato de dados públicos e '),
          const TextSpan(text: 'não é uma avaliação de mérito.', style: TextStyle(fontWeight: FontWeight.w700)),
        ]),
        textAlign: TextAlign.center,
      ),
    );
  }
}

class Carregando extends StatelessWidget {
  const Carregando(this.texto, {super.key});
  final String texto;
  @override
  Widget build(BuildContext context) {
    final g = context.g;
    return Padding(
      padding: const EdgeInsets.all(24),
      child: Column(mainAxisSize: MainAxisSize.min, children: [
        SizedBox(width: 22, height: 22, child: CircularProgressIndicator(strokeWidth: 2, color: g.stamp)),
        const SizedBox(height: 12),
        Text(texto, textAlign: TextAlign.center, style: g.maquina(13, cor: g.ink2)),
      ]),
    );
  }
}

class ErroComRetentar extends StatelessWidget {
  const ErroComRetentar(this.mensagem, {super.key, required this.onRetentar});
  final String mensagem;
  final VoidCallback onRetentar;
  @override
  Widget build(BuildContext context) {
    final g = context.g;
    return Padding(
      padding: const EdgeInsets.all(24),
      child: Column(mainAxisSize: MainAxisSize.min, children: [
        Text(mensagem, textAlign: TextAlign.center, style: g.texto(14, cor: g.stamp)),
        const SizedBox(height: 12),
        BotaoContorno('Tentar de novo', onPressed: onRetentar),
      ]),
    );
  }
}
