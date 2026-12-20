import 'package:flutter_test/flutter_test.dart';
import 'package:kampufarm_mobile/main.dart';

void main() {
  testWidgets('KampuFarmApp renders Marketplace navigation shell', (WidgetTester tester) async {
    await tester.pumpWidget(const KampuFarmApp());
    expect(find.text('Marketplace'), findsWidgets);
    expect(find.text('Browse'), findsOneWidget);
    expect(find.text('Prices'), findsOneWidget);
    expect(find.text('Trades'), findsOneWidget);
    expect(find.text('Account'), findsOneWidget);
  });
}
