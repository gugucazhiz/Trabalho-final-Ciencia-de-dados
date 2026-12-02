// Sistema visual "Gazeta Acadêmica" (mesmos tokens do site): papel, tinta e vermelho de carimbo.
import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';

@immutable
class Gazeta extends ThemeExtension<Gazeta> {
  const Gazeta({
    required this.plane,
    required this.surface,
    required this.surface2,
    required this.ink,
    required this.ink2,
    required this.stamp,
    required this.ouro,
    required this.ouroSobreTinta,
    required this.papel,
    required this.hatch,
    required this.ensino,
    required this.pesquisa,
    required this.extensao,
    required this.digital,
  });

  final Color plane, surface, surface2, ink, ink2, stamp, ouro, ouroSobreTinta, papel, hatch;
  final Color ensino, pesquisa, extensao, digital;

  static const claro = Gazeta(
    plane: Color(0xFFE9DFC6),
    surface: Color(0xFFFBF7EE),
    surface2: Color(0xFFECE3CB),
    ink: Color(0xFF1D1A16),
    ink2: Color(0xFF54493A),
    stamp: Color(0xFFC4001A),
    ouro: Color(0xFFB08D2E),
    ouroSobreTinta: Color(0xFFE0BD55),
    papel: Color(0xFFF4ECD9),
    hatch: Color(0x6B1D1A16),
    ensino: Color(0xFF257DE0),
    pesquisa: Color(0xFFF47230),
    extensao: Color(0xFF00B894),
    digital: Color(0xFFF2A600),
  );

  static const escuro = Gazeta(
    plane: Color(0xFF1B1813),
    surface: Color(0xFF26221A),
    surface2: Color(0xFF322C21),
    ink: Color(0xFFEFE6D0),
    ink2: Color(0xFFC4B99F),
    stamp: Color(0xFFE8968A),
    ouro: Color(0xFFD4AF37),
    ouroSobreTinta: Color(0xFF7A5C12),
    papel: Color(0xFF26221A),
    hatch: Color(0x800A0806),
    ensino: Color(0xFF338CED),
    pesquisa: Color(0xFFE76624),
    extensao: Color(0xFF00A888),
    digital: Color(0xFFD28E05),
  );

  Color corDimensao(String d) => switch (d) {
        'ensino' => ensino,
        'pesquisa' => pesquisa,
        'extensao' => extensao,
        _ => digital,
      };

  // ---------- tipografia ----------
  TextStyle titulo(double tamanho, {FontWeight peso = FontWeight.w900, Color? cor}) =>
      GoogleFonts.playfairDisplay(fontSize: tamanho, fontWeight: peso, color: cor ?? ink, height: 1.1);
  TextStyle versalete(double tamanho, {Color? cor}) =>
      GoogleFonts.playfairDisplaySc(fontSize: tamanho, fontWeight: FontWeight.w900, color: cor ?? ink, height: 1.0);
  TextStyle texto(double tamanho, {Color? cor, FontStyle? estilo, FontWeight? peso}) =>
      GoogleFonts.sourceSerif4(fontSize: tamanho, color: cor ?? ink, fontStyle: estilo, fontWeight: peso, height: 1.45);
  TextStyle rotulo(double tamanho, {Color? cor, FontWeight peso = FontWeight.w500}) =>
      GoogleFonts.oswald(fontSize: tamanho, color: cor ?? ink, letterSpacing: tamanho * 0.12, fontWeight: peso);
  TextStyle maquina(double tamanho, {Color? cor, FontWeight? peso}) =>
      GoogleFonts.courierPrime(fontSize: tamanho, color: cor ?? ink, fontWeight: peso);

  @override
  Gazeta copyWith() => this;

  @override
  Gazeta lerp(Gazeta? other, double t) => t < 0.5 ? this : (other ?? this);
}

extension GazetaContexto on BuildContext {
  Gazeta get g => Theme.of(this).extension<Gazeta>()!;
}

ThemeData temaGazeta(Brightness brilho) {
  final g = brilho == Brightness.light ? Gazeta.claro : Gazeta.escuro;
  final base = ThemeData(
    brightness: brilho,
    useMaterial3: true,
    scaffoldBackgroundColor: g.plane,
    colorScheme: ColorScheme(
      brightness: brilho,
      primary: g.ink,
      onPrimary: g.surface,
      secondary: g.stamp,
      onSecondary: g.surface,
      error: g.stamp,
      onError: g.surface,
      surface: g.surface,
      onSurface: g.ink,
    ),
    textTheme: GoogleFonts.sourceSerif4TextTheme().apply(bodyColor: g.ink, displayColor: g.ink),
    dividerColor: g.ink,
    splashFactory: NoSplash.splashFactory,
    inputDecorationTheme: InputDecorationTheme(
      filled: true,
      fillColor: g.surface,
      isDense: true,
      contentPadding: const EdgeInsets.symmetric(horizontal: 12, vertical: 12),
      border: OutlineInputBorder(borderRadius: BorderRadius.zero, borderSide: BorderSide(color: g.ink)),
      enabledBorder: OutlineInputBorder(borderRadius: BorderRadius.zero, borderSide: BorderSide(color: g.ink)),
      focusedBorder: OutlineInputBorder(borderRadius: BorderRadius.zero, borderSide: BorderSide(color: g.ink, width: 2)),
      hintStyle: GoogleFonts.sourceSerif4(color: g.ink2, fontStyle: FontStyle.italic),
    ),
    bottomSheetTheme: BottomSheetThemeData(backgroundColor: g.plane, shape: const RoundedRectangleBorder()),
    dialogTheme: DialogThemeData(backgroundColor: g.surface, shape: const RoundedRectangleBorder()),
    snackBarTheme: SnackBarThemeData(backgroundColor: g.ink, contentTextStyle: GoogleFonts.sourceSerif4(color: g.surface)),
  );
  return base.copyWith(extensions: [g]);
}

/// Hachura de gravura por dimensão (segundo canal além da cor), como no site.
class Hachura extends CustomPainter {
  Hachura(this.tipo, this.cor);
  final String tipo; // ensino | pesquisa | extensao | digital | vertical
  final Color cor;

  @override
  void paint(Canvas canvas, Size s) {
    final p = Paint()
      ..color = cor
      ..strokeWidth = 1;
    canvas.save();
    canvas.clipRect(Offset.zero & s);
    void diagonais(double passo, bool descendo) {
      for (double x = -s.height; x < s.width + s.height; x += passo) {
        descendo
            ? canvas.drawLine(Offset(x, 0), Offset(x + s.height, s.height), p)
            : canvas.drawLine(Offset(x, s.height), Offset(x + s.height, 0), p);
      }
    }

    switch (tipo) {
      case 'ensino':
        diagonais(4, true);
      case 'pesquisa':
        diagonais(4.5, true);
        diagonais(4.5, false);
      case 'extensao':
        for (double y = 1; y < s.height; y += 3.5) {
          canvas.drawLine(Offset(0, y), Offset(s.width, y), p);
        }
      case 'vertical':
        for (double x = 1; x < s.width; x += 3) {
          canvas.drawLine(Offset(x, 0), Offset(x, s.height), p);
        }
      default:
        for (double y = 2; y < s.height; y += 4) {
          for (double x = 2; x < s.width; x += 4) {
            canvas.drawCircle(Offset(x, y), 0.9, p);
          }
        }
    }
    canvas.restore();
  }

  @override
  bool shouldRepaint(Hachura old) => old.tipo != tipo || old.cor != cor;
}
