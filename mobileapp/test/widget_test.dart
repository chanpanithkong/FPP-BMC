import 'package:flutter_test/flutter_test.dart';
import 'package:kampufarm_mobile/core/i18n.dart';
import 'package:kampufarm_mobile/main.dart';

void main() {
  testWidgets('KampuFarmApp renders Marketplace navigation shell', (WidgetTester tester) async {
    await tester.pumpWidget(const KampuFarmApp());
    expect(find.text(I18n.tr('Marketplace', AppLang.km)), findsWidgets);
    expect(find.text(I18n.tr('Browse', AppLang.km)), findsWidgets);
    expect(find.text(I18n.tr('Prices', AppLang.km)), findsWidgets);
    expect(find.text(I18n.tr('Trades', AppLang.km)), findsWidgets);
    expect(find.text(I18n.tr('Account', AppLang.km)), findsWidgets);
  });
}
