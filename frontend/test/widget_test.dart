import 'package:flutter_test/flutter_test.dart';

import 'package:salud_sexual_bolivia/main.dart';

void main() {
  testWidgets('muestra la pantalla de inicio', (WidgetTester tester) async {
    await tester.pumpWidget(const SaludSexualApp());

    expect(find.text('Salud Íntima Bolivia'), findsOneWidget);
    expect(find.text('Chatbot'), findsOneWidget);
    expect(find.text('Diagnostico'), findsOneWidget);
  });
}
