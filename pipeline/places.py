"""Provinces: names, codes and mergers, plus the shape of the grid.

Peaks, parks and their descriptions are in data/, not here.
"""

# Resolution 202/2025/QH15: which of the former 63 provinces make up each of today's 34.
# Order matches PROVINCES below.
FORMER = [
    ["Hà Nội"], ["Cao Bằng"], ["Tuyên Quang", "Hà Giang"], ["Lào Cai", "Yên Bái"], ["Điện Biên"],
    ["Lai Châu"], ["Sơn La"], ["Thái Nguyên", "Bắc Kạn"], ["Lạng Sơn"], ["Quảng Ninh"],
    ["Phú Thọ", "Vĩnh Phúc", "Hòa Bình"], ["Bắc Ninh", "Bắc Giang"], ["Hải Phòng", "Hải Dương"],
    ["Hưng Yên", "Thái Bình"], ["Ninh Bình", "Hà Nam", "Nam Định"], ["Thanh Hóa"], ["Nghệ An"],
    ["Hà Tĩnh"], ["Quảng Trị", "Quảng Bình"], ["Thừa Thiên Huế"], ["Đà Nẵng", "Quảng Nam"],
    ["Quảng Ngãi", "Kon Tum"], ["Khánh Hòa", "Ninh Thuận"], ["Gia Lai", "Bình Định"],
    ["Đắk Lắk", "Phú Yên"], ["Lâm Đồng", "Đắk Nông", "Bình Thuận"], ["Tây Ninh", "Long An"],
    ["Đồng Nai", "Bình Phước"], ["Hồ Chí Minh City", "Bình Dương", "Bà Rịa–Vũng Tàu"],
    ["Vĩnh Long", "Bến Tre", "Trà Vinh"], ["Đồng Tháp", "Tiền Giang"], ["An Giang", "Kiên Giang"],
    ["Cần Thơ", "Hậu Giang", "Sóc Trăng"], ["Cà Mau", "Bạc Liêu"],
]

# General Statistics Office codes, same order.
CODES34 = ["01", "04", "08", "15", "11", "12", "14", "19", "20", "22", "25", "24", "31", "33", "37", "38", "40", "42", "44",
           "46", "48", "51", "56", "52", "66", "68", "80", "75", "79", "86", "82", "91", "92", "96"]
# Provinces that became centrally run cities after the merger.
CITY_SINCE = {"Đồng Nai": "2026-04-30", "Quảng Ninh": "2026-09-01", "Bắc Ninh": "2026-09-20"}

CPD = 120                                   # SRTM30: 120 cells per degree
WEST, NORTH, EAST, SOUTH = 102.0, 23.5, 109.6, 8.3   # analysis grid
BREAKS = [0, 10, 50, 200, 500, 1000, 1500, 2000, 9000]

# (folder in the source, display name, centrally run city as of December 2026)
PROVINCES = [
    ("1_thu_đo_ha_noi", "Hà Nội", 1), ("2_tinh_cao_bang", "Cao Bằng", 0),
    ("3_tinh_tuyen_quang", "Tuyên Quang", 0), ("4_tinh_lao_cai", "Lào Cai", 0),
    ("5_tinh_đien_bien", "Điện Biên", 0), ("6_tinh_lai_chau", "Lai Châu", 0),
    ("7_tinh_son_la", "Sơn La", 0), ("8_tinh_thai_nguyen", "Thái Nguyên", 0),
    ("9_tinh_lang_son", "Lạng Sơn", 0), ("10_tinh_quang_ninh", "Quảng Ninh", 1),
    ("11_tinh_phu_tho", "Phú Thọ", 0), ("12_tinh_bac_ninh", "Bắc Ninh", 1),
    ("13_hai_phong", "Hải Phòng", 1), ("14_tinh_hung_yen", "Hưng Yên", 0),
    ("15_tinh_ninh_binh", "Ninh Bình", 0), ("16_tinh_thanh_hoa", "Thanh Hóa", 0),
    ("17_tinh_nghe_an", "Nghệ An", 0), ("18_tinh_ha_tinh", "Hà Tĩnh", 0),
    ("19_tinh_quang_tri", "Quảng Trị", 0), ("20_hue", "Huế", 1),
    ("21_đa_nang", "Đà Nẵng", 1), ("22_tinh_quang_ngai", "Quảng Ngãi", 0),
    ("23_tinh_khanh_hoa", "Khánh Hòa", 0), ("24_tinh_gia_lai", "Gia Lai", 0),
    ("25_tinh_đak_lak", "Đắk Lắk", 0), ("26_tinh_lam_đong", "Lâm Đồng", 0),
    ("27_tinh_tay_ninh", "Tây Ninh", 0), ("28_tinh_đong_nai", "Đồng Nai", 1),
    ("29_ho_chi_minh", "Hồ Chí Minh City", 1), ("30_tinh_vinh_long", "Vĩnh Long", 0),
    ("31_tinh_đong_thap", "Đồng Tháp", 0), ("32_tinh_an_giang", "An Giang", 0),
    ("33_can_tho", "Cần Thơ", 1), ("34_tinh_ca_mau", "Cà Mau", 0),
]
NAMES34 = [n for _, n, _ in PROVINCES]
CITIES34 = [bool(c) for *_, c in PROVINCES]
