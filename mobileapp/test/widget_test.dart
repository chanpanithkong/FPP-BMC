import 'package:flutter_test/flutter_test.dart';
import 'package:kampufarm_mobile/main.dart';

void main() {
  testWidgets('KampuFarmApp renders Marketplace navigation shell', (WidgetTester tester) async {
    await tester.pumpWidget(const KampuFarmApp());
    expect(find.text('Marketplace'), findsWidgets);
    expect(find.text('Browse'), findsWidgets);
    expect(find.text('Prices'), findsWidgets);
    expect(find.text('Trades'), findsWidgets);
    expect(find.text('Account'), findsWidgets);
  });
}
