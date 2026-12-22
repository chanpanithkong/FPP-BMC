class StorefrontOperator {
  final String orgNameEn;
  final String orgNameKm;
  final String address;
  final String phone;
  final String email;
  final double? exchangeRateKhr;
  final double vatRatePct;

  StorefrontOperator({
    required this.orgNameEn,
    required this.orgNameKm,
    required this.address,
    required this.phone,
    required this.email,
    required this.exchangeRateKhr,
    required this.vatRatePct,
  });

  factory StorefrontOperator.fromJson(Map<String, dynamic> j) => StorefrontOperator(
        orgNameEn: (j['org_name_en'] ?? 'KampuFarm').toString(),
        orgNameKm: (j['org_name_km'] ?? '').toString(),
        address: (j['address'] ?? '').toString(),
        phone: (j['phone'] ?? '').toString(),
        email: (j['email'] ?? '').toString(),
        exchangeRateKhr: (j['exchange_rate_khr'] as num?)?.toDouble(),
        vatRatePct: (j['vat_rate_pct'] as num?)?.toDouble() ?? 10.0,
      );
}

class StorefrontStats {
  final int activeListings;
  final int verifiedFarms;
  final int activeCrops;
  final int provincesCovered;
  final int openAuctions;

  StorefrontStats({
    required this.activeListings,
    required this.verifiedFarms,
    required this.activeCrops,
    required this.provincesCovered,
    required this.openAuctions,
  });

  factory StorefrontStats.fromJson(Map<String, dynamic> j) => StorefrontStats(
        activeListings: (j['active_listings'] as num?)?.toInt() ?? 0,
        verifiedFarms: (j['verified_farms'] as num?)?.toInt() ?? 0,
        activeCrops: (j['active_crops'] as num?)?.toInt() ?? 0,
        provincesCovered: (j['provinces_covered'] as num?)?.toInt() ?? 0,
        openAuctions: (j['open_auctions'] as num?)?.toInt() ?? 0,
      );
}

class ListingItem {
  final String id;
  final String docNo;
  final String headline;
  final String mode;
  final String grade;
  final double rate;
  final String currency;
  final double minimum;
  final double step;
  final double available;
  final String unit;
  final String stage;
  final String harvestFrom;
  final String harvestTo;
  final String province;
  final String farmName;
  final bool farmVerified;
  final String cropId;
  final String cropNameEn;
  final String cropNameKm;
  final String variety;

  ListingItem({
    required this.id,
    required this.docNo,
    required this.headline,
    required this.mode,
    required this.grade,
    required this.rate,
    required this.currency,
    required this.minimum,
    required this.step,
    required this.available,
    required this.unit,
    required this.stage,
    required this.harvestFrom,
    required this.harvestTo,
    required this.province,
    required this.farmName,
    required this.farmVerified,
    required this.cropId,
    required this.cropNameEn,
    required this.cropNameKm,
    required this.variety,
  });

  factory ListingItem.fromJson(Map<String, dynamic> j) => ListingItem(
        id: (j['id'] ?? '').toString(),
        docNo: (j['doc_no'] ?? '').toString(),
        headline: (j['headline'] ?? '').toString(),
        mode: (j['mode'] ?? 'FORWARD').toString(),
        grade: (j['grade'] ?? '').toString(),
        rate: (j['rate'] as num?)?.toDouble() ?? 0.0,
        currency: (j['currency'] ?? 'USD').toString(),
        minimum: (j['minimum'] as num?)?.toDouble() ?? 0.0,
        step: (j['step'] as num?)?.toDouble() ?? 1.0,
        available: (j['available'] as num?)?.toDouble() ?? 0.0,
        unit: (j['unit'] ?? 'kg').toString(),
        stage: (j['stage'] ?? 'GROWING').toString(),
        harvestFrom: (j['harvest_from'] ?? '').toString(),
        harvestTo: (j['harvest_to'] ?? '').toString(),
        province: (j['province'] ?? '').toString(),
        farmName: (j['farm_name'] ?? '').toString(),
        farmVerified: j['farm_verified'] == true,
        cropId: (j['crop_id'] ?? '').toString(),
        cropNameEn: (j['crop_name_en'] ?? '').toString(),
        cropNameKm: (j['crop_name_km'] ?? '').toString(),
        variety: (j['variety'] ?? '').toString(),
      );
}

class ProvinceSummary {
  final String province;
  final int listingCount;
  final double availableKg;

  ProvinceSummary({
    required this.province,
    required this.listingCount,
    required this.availableKg,
  });

  factory ProvinceSummary.fromJson(Map<String, dynamic> j) => ProvinceSummary(
        province: (j['province'] ?? '').toString(),
        listingCount: (j['listing_count'] as num?)?.toInt() ?? 0,
        availableKg: (j['available_kg'] as num?)?.toDouble() ?? 0.0,
      );
}

class CropSummary {
  final String id;
  final String nameEn;
  final String nameKm;
  final String variety;

  CropSummary({
    required this.id,
    required this.nameEn,
    required this.nameKm,
    required this.variety,
  });

  factory CropSummary.fromJson(Map<String, dynamic> j) => CropSummary(
        id: (j['id'] ?? '').toString(),
        nameEn: (j['name_en'] ?? '').toString(),
        nameKm: (j['name_km'] ?? '').toString(),
        variety: (j['variety'] ?? '').toString(),
      );
}

class PriceBulletinItem {
  final String id;
  final String cropNameEn;
  final String cropNameKm;
  final String variety;
  final String area;
  final String grade;
  final double? median;
  final String unit;
  final int sampleCount;
  final String periodOn;

  PriceBulletinItem({
    required this.id,
    required this.cropNameEn,
    required this.cropNameKm,
    required this.variety,
    required this.area,
    required this.grade,
    required this.median,
    required this.unit,
    required this.sampleCount,
    required this.periodOn,
  });

  factory PriceBulletinItem.fromJson(Map<String, dynamic> j) => PriceBulletinItem(
        id: (j['id'] ?? '').toString(),
        cropNameEn: (j['crop_name_en'] ?? '').toString(),
        cropNameKm: (j['crop_name_km'] ?? '').toString(),
        variety: (j['variety'] ?? '').toString(),
        area: (j['area'] ?? '').toString(),
        grade: (j['grade'] ?? '').toString(),
        median: (j['median'] as num?)?.toDouble(),
        unit: (j['unit'] ?? 'kg').toString(),
        sampleCount: (j['sample_count'] as num?)?.toInt() ?? 0,
        periodOn: (j['period_on'] ?? '').toString(),
      );
}

class AuctionItem {
  final String id;
  final String docNo;
  final String headline;
  final String province;
  final double minimumRate;
  final String currency;
  final String closesAt;

  AuctionItem({
    required this.id,
    required this.docNo,
    required this.headline,
    required this.province,
    required this.minimumRate,
    required this.currency,
    required this.closesAt,
  });

  factory AuctionItem.fromJson(Map<String, dynamic> j) => AuctionItem(
        id: (j['id'] ?? '').toString(),
        docNo: (j['doc_no'] ?? '').toString(),
        headline: (j['headline'] ?? '').toString(),
        province: (j['province'] ?? '').toString(),
        minimumRate: (j['minimum_rate'] as num?)?.toDouble() ?? 0.0,
        currency: (j['currency'] ?? 'USD').toString(),
        closesAt: (j['closes_at'] ?? '').toString(),
      );
}

class StorefrontData {
  final StorefrontOperator operatorInfo;
  final StorefrontStats stats;
  final List<ListingItem> listings;
  final List<ProvinceSummary> trendingProvinces;
  final List<CropSummary> crops;
  final List<PriceBulletinItem> priceBulletins;
  final List<AuctionItem> auctions;

  StorefrontData({
    required this.operatorInfo,
    required this.stats,
    required this.listings,
    required this.trendingProvinces,
    required this.crops,
    required this.priceBulletins,
    required this.auctions,
  });

  factory StorefrontData.fromJson(Map<String, dynamic> j) => StorefrontData(
        operatorInfo: StorefrontOperator.fromJson((j['operator'] as Map<String, dynamic>?) ?? {}),
        stats: StorefrontStats.fromJson((j['stats'] as Map<String, dynamic>?) ?? {}),
        listings: ((j['listings'] as List?) ?? []).map((e) => ListingItem.fromJson(e as Map<String, dynamic>)).toList(),
        trendingProvinces: ((j['trending_provinces'] as List?) ?? []).map((e) => ProvinceSummary.fromJson(e as Map<String, dynamic>)).toList(),
        crops: ((j['crops'] as List?) ?? []).map((e) => CropSummary.fromJson(e as Map<String, dynamic>)).toList(),
        priceBulletins: ((j['price_bulletins'] as List?) ?? []).map((e) => PriceBulletinItem.fromJson(e as Map<String, dynamic>)).toList(),
        auctions: ((j['auctions'] as List?) ?? []).map((e) => AuctionItem.fromJson(e as Map<String, dynamic>)).toList(),
      );
}

class UserProfile {
  final String id;
  final String username;
  final String email;
  final String fullNameEn;
  final String fullNameKm;
  final String phone;
  final String roleCode;
  final String roleNameEn;
  final String? organizationId;
  final String preferredLang;

  UserProfile({
    required this.id,
    required this.username,
    required this.email,
    required this.fullNameEn,
    required this.fullNameKm,
    required this.phone,
    required this.roleCode,
    required this.roleNameEn,
    required this.organizationId,
    required this.preferredLang,
  });

  factory UserProfile.fromJson(Map<String, dynamic> j) => UserProfile(
        id: (j['id'] ?? '').toString(),
        username: (j['username'] ?? '').toString(),
        email: (j['email'] ?? '').toString(),
        fullNameEn: (j['full_name_en'] ?? '').toString(),
        fullNameKm: (j['full_name_km'] ?? '').toString(),
        phone: (j['phone'] ?? '').toString(),
        roleCode: (j['role_code'] ?? '').toString(),
        roleNameEn: (j['role_name_en'] ?? '').toString(),
        organizationId: j['organization_id']?.toString(),
        preferredLang: (j['preferred_lang'] ?? 'en').toString(),
      );
}

class OrgOption {
  final String id;
  final String nameEn;
  final String nameKm;
  final String roleCode;

  OrgOption({
    required this.id,
    required this.nameEn,
    required this.nameKm,
    required this.roleCode,
  });

  factory OrgOption.fromJson(Map<String, dynamic> j) => OrgOption(
        id: (j['id'] ?? '').toString(),
        nameEn: (j['name_en'] ?? '').toString(),
        nameKm: (j['name_km'] ?? '').toString(),
        roleCode: (j['role_code'] ?? '').toString(),
      );
}
