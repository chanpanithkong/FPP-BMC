import 'package:flutter/material.dart';

enum AppLang { en, km, zh }

extension AppLangMeta on AppLang {
  String get code => name;
  String get shortLabel => name.toUpperCase();
  String get nativeLabel => switch (this) {
        AppLang.en => 'English',
        AppLang.km => 'ខ្មែរ',
        AppLang.zh => '中文',
      };
}

class I18n {
  static String tr(String key, AppLang lang) {
    if (lang == AppLang.en) return key;
    final map = lang == AppLang.km ? _km : _zh;
    return map[key] ?? map[key.toUpperCase()] ?? key;
  }

  static const Map<String, String> _km = {
    'Exchange rate not set': 'មិនទាន់កំណត់អត្រាប្តូរប្រាក់',
    'Marketplace': 'ទីផ្សារ',
    'Browse': 'ស្វែងរក',
    'Prices': 'តម្លៃ',
    'Trades': 'ការជួញដូរ',
    'Account': 'គណនី',
    'KampuFarm Marketplace': 'ទីផ្សារកសិផល កម្ពុហ្វាម',
    'Verified Farm-to-Buyer Marketplace': 'ទីផ្សារផ្ទៀងផ្ទាត់ផ្ទាល់ពីកសិដ្ឋានដល់អ្នកទិញ',
    'Active Listings': 'ការប្រកាសលក់សកម្ម',
    'Verified Farms': 'កសិដ្ឋានបានផ្ទៀងផ្ទាត់',
    'Active Crops': 'ដំណាំសកម្ម',
    'Provinces': 'ខេត្ត',
    'Active Producing Provinces': 'ខេត្តផលិតកម្មសកម្ម',
    'Live Produce Listings': 'ការប្រកាសលក់កសិផលផ្ទាល់',
    'Browse Produce': 'ស្វែងរកកសិផល',
    'Search crop, variety, province...': 'ស្វែងរកដំណាំ ពូជ ខេត្ត...',
    'All Crops': 'ដំណាំទាំងអស់',
    'All Provinces': 'ខេត្តទាំងអស់',
    'All Stages': 'ដំណាក់កាលទាំងអស់',
    'AVAILABLE': 'មានក្នុងស្តុក',
    'READY': 'ត្រៀមប្រមូលផល',
    'GROWING': 'កំពុងដាំដុះ',
    'Reserve': 'កក់ទុក',
    'Reserve Produce': 'កក់ទុកកសិផល',
    'Quantity (kg)': 'បរិមាណ (គីឡូក្រាម)',
    'Confirm Hold': 'បញ្ជាក់ការកក់ទុក',
    'Market Prices & Auctions': 'តម្លៃទីផ្សារ និងការដេញថ្លៃ',
    'Verified Price Bulletins': 'តារាងតម្លៃបានផ្ទៀងផ្ទាត់',
    'Open Harvest Auctions': 'ការដេញថ្លៃផលិតផលបើកចំហ',
    'My Trades': 'ការជួញដូររបស់ខ្ញុំ',
    'Reservations': 'ការកក់ទុក',
    'Orders': 'ការបញ្ជាទិញ',
    'Shipments': 'ការដឹកជញ្ជូន',
    'Trace Lot': 'តាមដានឡូតិ៍',
    'Sign In': 'ចូលប្រព័ន្ធ',
    'Sign Out': 'ចាកចេញ',
    'Username': 'ឈ្មោះអ្នកប្រើ',
    'Password': 'ពាក្យសម្ងាត់',
    '6-digit authenticator code': 'លេខកូដផ្ទៀងផ្ទាត់ ៦ ខ្ទង់',
    'Active Organization': 'អង្គភាពសកម្ម',
    'Language': 'ភាសា',
    'Dark Mode': 'ផ្ទៃពណ៌ងងឹត',
    'Backend API URL': 'អាសយដ្ឋានម៉ាស៊ីនមេ API',
    'Save': 'រក្សាទុក',
    'No records found': 'មិនមានទិន្នន័យ',
    'Sign in to manage reservations, orders, and shipments.': 'ចូលប្រព័ន្ធដើម្បីគ្រប់គ្រងការកក់ទុក ការបញ្ជាទិញ និងការដឹកជញ្ជូន។',
    'Grade': 'កម្រិតគុណភាព',
    'Minimum': 'អប្បបរមា',
    'Available': 'មានសល់',
    'Opening': 'តម្លៃចាប់ផ្តើម',
    'Notifications': 'ការជូនដំណឹង',
    'Mark all read': 'សម្គាល់ថាបានអានទាំងអស់',
    'Acknowledge': 'ទទួលស្គាល់',
    'Offers': 'ការផ្តល់តម្លៃ',
    'Make Offer': 'ផ្តល់តម្លៃ',
    'Agreements': 'កិច្ចព្រមព្រៀង',
    'Sign Agreement': 'ចុះហត្ថលេខាកិច្ចព្រមព្រៀង',
    'Farmer': 'កសិករ',
    'Supply Pools': 'អាងផ្គត់ផ្គង់',
    'Harvest Forecasts': 'ព្យាករណ៍ប្រមូលផល',
    'Announce Readiness': 'ប្រកាសភាពរួចរាល់',
    'Confirm Readiness': 'បញ្ជាក់ភាពរួចរាល់',
    'New Listing': 'ប្រកាសលក់ថ្មី',
    'Record Proof': 'កត់ត្រាភស្តុតាងដឹកជញ្ជូន',
    'Verify Delivery': 'ផ្ទៀងផ្ទាត់ការប្រគល់',
    'Release Code': 'លេខកូដបញ្ចេញទំនិញ',
    'Recipient': 'អ្នកទទួល',
    'Proof Reference': 'ឯកសារយោងភស្តុតាង',
    'Price per kg (USD)': 'តម្លៃក្នុង ១ គីឡូក្រាម (ដុល្លារ)',
    'Headline': 'ចំណងជើង',
    'Submit': 'បញ្ជូន',
    'Place Bid': 'ដាក់ថ្លៃដេញថ្លៃ',
    'Create Order': 'បង្កើតការបញ្ជាទិញ',
    'Accept': 'ទទួលយក',
    'Invoices': 'វិក្កយបត្រ',
    'Pay Now': 'បង់ប្រាក់ឥឡូវនេះ',
    'Record Payment': 'កត់ត្រាការបង់ប្រាក់',
    'Transfer Ref': 'លេខយោងផ្ទេរប្រាក់',
    'Register Lot': 'ចុះបញ្ជីឡូតិ៍ផលិតផល',
    'Gross (kg)': 'ទម្ងន់សរុប (គីឡូក្រាម)',
    'Tare (kg)': 'ទម្ងន់សំបក (គីឡូក្រាម)',
    'Location': 'ទីតាំង',
    'Inspections': 'ការត្រួតពិនិត្យគុណភាព',
    'Record Finding': 'កត់ត្រាលទ្ធផលត្រួតពិនិត្យ',
    'Submit Inspection': 'បញ្ជូនការត្រួតពិនិត្យ',
    'Scan QR': 'ស្កេន QR',
    'Capture Photo': 'ថតរូបភស្តុតាង',
    'Showing cached offline data': 'កំពុងបង្ហាញទិន្នន័យបម្រុងទុកក្រៅបណ្តាញ',
    'Listing Details': 'ព័ត៌មានលម្អិតការប្រកាសលក់',
    'Harvest Window': 'រយៈពេលប្រមូលផល',
    'Farm': 'កសិដ្ឋាន',
    'Mode': 'ប្រភេទលក់',
  };

  static const Map<String, String> _zh = {
    'Exchange rate not set': '尚未设置汇率',
    'Marketplace': '市场',
    'Browse': '浏览',
    'Prices': '行情',
    'Trades': '交易',
    'Account': '账户',
    'KampuFarm Marketplace': 'KampuFarm 农产品市场',
    'Verified Farm-to-Buyer Marketplace': '认证产地直采交易平台',
    'Active Listings': '活跃挂牌',
    'Verified Farms': '认证农场',
    'Active Crops': '在售作物',
    'Provinces': '省份',
    'Active Producing Provinces': '主要产区省份',
    'Live Produce Listings': '实时农产品挂牌',
    'Browse Produce': '浏览农产品',
    'Search crop, variety, province...': '搜索作物、品种、省份...',
    'All Crops': '全部作物',
    'All Provinces': '全部省份',
    'All Stages': '全部阶段',
    'AVAILABLE': '现货可用',
    'READY': '即将采收',
    'GROWING': '生长中',
    'Reserve': '预留',
    'Reserve Produce': '预留农产品',
    'Quantity (kg)': '数量 (公斤)',
    'Confirm Hold': '确认锁量',
    'Market Prices & Auctions': '市场行情与竞价',
    'Verified Price Bulletins': '认证价格公告',
    'Open Harvest Auctions': '公开采收竞价',
    'My Trades': '我的交易',
    'Reservations': '库存预留',
    'Orders': '采购订单',
    'Shipments': '物流发运',
    'Trace Lot': '批次溯源',
    'Sign In': '登录',
    'Sign Out': '退出登录',
    'Username': '用户名',
    'Password': '密码',
    '6-digit authenticator code': '6位验证器验证码',
    'Active Organization': '当前组织',
    'Language': '语言',
    'Dark Mode': '深色模式',
    'Backend API URL': '后端 API 地址',
    'Save': '保存',
    'No records found': '暂无记录',
    'Sign in to manage reservations, orders, and shipments.': '请登录以管理预留、订单和物流发运。',
    'Grade': '等级',
    'Minimum': '起订量',
    'Available': '可用量',
    'Opening': '起拍价',
    'Notifications': '通知中心',
    'Mark all read': '全部标为已读',
    'Acknowledge': '确认知悉',
    'Offers': '报价单',
    'Make Offer': '发起报价',
    'Agreements': '采购协议',
    'Sign Agreement': '签署协议',
    'Farmer': '农户作业',
    'Supply Pools': '供应池',
    'Harvest Forecasts': '采收预测',
    'Announce Readiness': '宣布可采收',
    'Confirm Readiness': '确认可采收',
    'New Listing': '发布新挂牌',
    'Record Proof': '记录送达凭证',
    'Verify Delivery': '核验收货码',
    'Release Code': '收货放行码',
    'Recipient': '收货人',
    'Proof Reference': '凭证编号/照片路径',
    'Price per kg (USD)': '单价 (美元/公斤)',
    'Headline': '挂牌标题',
    'Submit': '提交',
    'Place Bid': '参与竞价',
    'Create Order': '转为订单',
    'Accept': '接受',
    'Invoices': '发票结算',
    'Pay Now': '去付款',
    'Record Payment': '提交付款凭证',
    'Transfer Ref': '转账流水号',
    'Register Lot': '登记采收批次',
    'Gross (kg)': '毛重 (公斤)',
    'Tare (kg)': '皮重 (公斤)',
    'Location': '存放地点',
    'Inspections': '质量检验',
    'Record Finding': '录入检验项',
    'Submit Inspection': '提交质检',
    'Scan QR': '扫码识别',
    'Capture Photo': '拍照上传',
    'Showing cached offline data': '当前显示离线缓存数据',
    'Listing Details': '挂牌详情',
    'Harvest Window': '采收窗口',
    'Farm': '农场',
    'Mode': '交易模式',
  };
}

/// Crisp vector-painted flag badge (no OS emoji font fallback issues).
class CountryFlag extends StatelessWidget {
  final AppLang lang;
  final double width;
  final double height;

  const CountryFlag({
    super.key,
    required this.lang,
    this.width = 22,
    this.height = 14,
  });

  @override
  Widget build(BuildContext context) {
    return ClipRRect(
      borderRadius: BorderRadius.circular(2.5),
      child: CustomPaint(
        size: Size(width, height),
        painter: _FlagPainter(lang),
      ),
    );
  }
}

class _FlagPainter extends CustomPainter {
  final AppLang lang;
  _FlagPainter(this.lang);

  @override
  void paint(Canvas canvas, Size size) {
    final w = size.width;
    final h = size.height;
    final p = Paint();
    if (lang == AppLang.en) {
      p.color = const Color(0xFF012169);
      canvas.drawRect(Rect.fromLTWH(0, 0, w, h), p);
      p
        ..color = Colors.white
        ..strokeWidth = h * 0.22;
      canvas.drawLine(Offset.zero, Offset(w, h), p);
      canvas.drawLine(Offset(w, 0), Offset(0, h), p);
      p
        ..color = const Color(0xFFC8102E)
        ..strokeWidth = h * 0.1;
      canvas.drawLine(Offset.zero, Offset(w, h), p);
      canvas.drawLine(Offset(w, 0), Offset(0, h), p);
      p.color = Colors.white;
      canvas.drawRect(Rect.fromLTWH(w * 0.4, 0, w * 0.2, h), p);
      canvas.drawRect(Rect.fromLTWH(0, h * 0.36, w, h * 0.28), p);
      p.color = const Color(0xFFC8102E);
      canvas.drawRect(Rect.fromLTWH(w * 0.44, 0, w * 0.12, h), p);
      canvas.drawRect(Rect.fromLTWH(0, h * 0.42, w, h * 0.16), p);
    } else if (lang == AppLang.km) {
      p.color = const Color(0xFF032EA1);
      canvas.drawRect(Rect.fromLTWH(0, 0, w, h), p);
      p.color = const Color(0xFFE00025);
      canvas.drawRect(Rect.fromLTWH(0, h * 0.25, w, h * 0.5), p);
      p.color = Colors.white;
      canvas.drawRect(Rect.fromLTWH(w * 0.36, h * 0.38, w * 0.28, h * 0.26), p);
      canvas.drawRect(Rect.fromLTWH(w * 0.45, h * 0.3, w * 0.1, h * 0.1), p);
    } else {
      p.color = const Color(0xFFDE2910);
      canvas.drawRect(Rect.fromLTWH(0, 0, w, h), p);
      p.color = const Color(0xFFFFDE00);
      canvas.drawCircle(Offset(w * 0.22, h * 0.35), h * 0.16, p);
      canvas.drawCircle(Offset(w * 0.38, h * 0.22), h * 0.05, p);
      canvas.drawCircle(Offset(w * 0.42, h * 0.36), h * 0.05, p);
      canvas.drawCircle(Offset(w * 0.38, h * 0.50), h * 0.05, p);
    }
  }

  @override
  bool shouldRepaint(covariant _FlagPainter oldDelegate) => oldDelegate.lang != lang;
}
