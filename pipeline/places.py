"""Hand-checked place data: province mergers, named summits and national parks."""

# Resolution 202/2025/QH15: which of the former 63 provinces make up each of today's 34.
# Order matches PROVINCES in build.py.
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

# Where the usual trail starts, when a source gives it: (place, height in m, source, height in a second source, that source).
TRAILS = {"Fansipan": ("Trạm Tôn pass", 1900, "https://southeastasiabackpacker.com/vietnam-mount-fansipan/",
                       1900, "https://sunparadiseland.com/SunParadiseLandSaPa/tin-tuc/chinh-phuc-cung-tram-ton-fansipan-cung-duong-dep-nhat-37687")}

# name, published height in m (None = use the grid), latitude, longitude.
# build.py snaps each one to the nearest summit in the elevation grid and drops any that
# does not match, so a wrong position cannot put a name on the wrong mountain.
# Positions: GeoNames, Wikipedia, Gunung Bagging and OpenStreetMap (via HiiKER), else the grid.
PEAKS = [
    ("Fansipan", 3147, 22.3031, 103.7754), ("Pu Si Lung", 3076, 22.626, 102.787),
    ("Pu Ta Leng", 3049, 22.42, 103.60), ("Ky Quan San", 3046, 22.5071, 103.5877),
    ("Khang Su Văn", 3012, 22.75, 103.44), ("Tả Liên Sơn", 2996, 22.46, 103.56),
    ("Pú Luông", 2985, 21.583, 104.317), ("Pờ Ma Lung", 2967, 22.63, 103.49),
    ("Nhìu Cồ San", 2965, 22.584, 103.5833), ("Lùng Cúng", 2913, 21.90, 104.23),
    ("Ngũ Chỉ Sơn", 2858, 22.4097, 103.7426), ("Phu Chiêm Ban", 2765, 21.3545, 104.43),
    ("Phu Xai Lai Leng", 2720, 19.20, 104.183), ("Ngọc Linh", 2598, 15.068, 107.976),
    ("Pu Tra", 2540, 22.17, 103.59), ("Pù Hoạt", 2452, 19.6987, 104.713),
    ("Tây Côn Lĩnh", 2428, 22.8019, 104.8063), ("Chư Yang Sin", 2420, 12.405, 108.426),
    ("Chiêu Lầu Thi", 2402, 22.6617, 104.6031), ("Bidoup", 2287, 12.09, 108.66),
    ("Rào Cỏ", 2286, 18.1575, 105.4125), ("Phu Huổi Luông", 2178, 21.6358, 103.1417),
    ("Lang Biang", 2167, 12.047, 108.437), ("Chư Mư", 2051, 12.6947, 108.9431),
    ("Tà Đùng", 1982, 11.855, 108.04), ("Phia Oắc", 1931, 22.61, 105.87),
    ("Pha Luông", 1879, 20.68, 104.64), ("Chư Mom Ray", 1773, 14.46, 107.74),
    ("Kon Ka Kinh", 1748, 14.32, 108.40), ("Voi Mẹp", 1701, 16.7692, 106.713),
    ("Pù Luông", 1700, 20.47, 105.09), ("Tam Đảo Bắc", 1592, 21.57, 105.546),
    ("Phja Bjoóc", 1575, 22.36, 105.74), ("Hòn Bà", 1578, 12.11, 108.95),
    ("Nâm Nung", 1578, 12.25, 107.75), ("Mẫu Sơn", 1541, 21.8375, 106.9542),
    ("Quảng Nam Châu", 1507, 21.56, 107.595), ("Bà Nà", 1490, 15.9982, 107.9857),
    ("Bạch Mã", 1450, 16.197, 107.86), ("Cao Xiêm", 1429, 21.52, 107.49),
    ("Phu Canh", 1420, 20.921, 105.026), ("Cà Đam", 1413, 15.23, 108.39),
    ("Núi Voi", 1347, 21.145, 104.87), ("Ba Vì", 1296, 21.058, 105.366),
    ("Yên Tử", 1068, 21.163, 106.715), ("Núi Ông", 1302, 11.0808, 107.7917), ("Núi Chúa", 1039, 11.7325, 109.1283),
    ("Bà Đen", 986, 11.3821, 106.1701), ("Chứa Chan", 837, 10.937, 107.38),
    ("Hòn Hèo", 813, 12.40, 109.27), ("Bà Rá", 723, 11.815, 106.99),
    ("Mây Tào", None, 10.755, 107.629), ("Núi Cấm", 710, 10.49, 104.985),
    ("Sơn Trà", 696, 16.12, 108.285), ("Hồng Lĩnh", 676, 18.55, 105.80),
    ("Núi Chúa (Phú Quốc)", 565, 10.3756, 104.0417), ("Thánh Giá", 577, 8.6669, 106.5794),
    ("Núi Dinh", 504, 10.55, 107.135), ("Hàm Lợn", 462, 21.31, 105.79),
    ("Hòn Khoai", 318, 8.43, 104.83),
]

# name, year it became a national park, area in ha, approximate centre, former provinces.
# 38 parks as of December 2026 (Mường Nhé, 9 November 2026, is the newest).
PARKS = [
    ("Bát Xát", 2026, 18510, 22.55, 103.62, ["Lào Cai"]),
    ("Hoàng Liên", 2002, 28509, 22.26, 103.87, ["Lào Cai", "Lai Châu"]),
    ("Mường Nhé", 2026, 46730, 22.20, 102.33, ["Điện Biên"]),
    ("Du Già", 2015, 15006, 22.90, 105.22, ["Hà Giang"]),
    ("Phia Oắc–Phia Đén", 2018, 10594, 22.60, 105.88, ["Cao Bằng"]),
    ("Ba Bể", 1992, 10048, 22.41, 105.62, ["Bắc Kạn"]),
    ("Tam Đảo", 1996, 34995, 21.53, 105.57, ["Vĩnh Phúc", "Thái Nguyên", "Tuyên Quang"]),
    ("Xuân Sơn", 2002, 15048, 21.13, 104.95, ["Phú Thọ"]),
    ("Bái Tử Long", 2001, 15783, 21.10, 107.63, ["Quảng Ninh"]),
    ("Cát Bà", 1986, 15200, 20.80, 107.00, ["Hải Phòng"]),
    ("Ba Vì", 1991, 10815, 21.05, 105.36, ["Hà Nội", "Hòa Bình"]),
    ("Cúc Phương", 1966, 22200, 20.32, 105.60, ["Ninh Bình", "Hòa Bình", "Thanh Hóa"]),
    ("Xuân Thủy", 2003, 7100, 20.24, 106.52, ["Nam Định"]),
    ("Bến En", 1992, 14735, 19.60, 105.50, ["Thanh Hóa"]),
    ("Xuân Liên", 2025, 25601, 19.93, 105.05, ["Thanh Hóa"]),
    ("Pù Mát", 2001, 91113, 18.97, 104.68, ["Nghệ An"]),
    ("Vũ Quang", 2002, 55029, 18.28, 105.38, ["Hà Tĩnh"]),
    ("Phong Nha–Kẻ Bàng", 2001, 123326, 17.537, 106.151, ["Quảng Bình"]),
    ("Bạch Mã", 1991, 37487, 16.15, 107.80, ["Thừa Thiên Huế", "Quảng Nam"]),
    ("Sông Thanh", 2020, 76660, 15.50, 107.58, ["Quảng Nam"]),
    ("Chư Mom Ray", 2002, 56621, 14.45, 107.68, ["Kon Tum"]),
    ("Kon Ka Kinh", 2002, 41780, 14.25, 108.35, ["Gia Lai"]),
    ("Ea Sô", 2026, 26959, 12.95, 108.62, ["Đắk Lắk"]),
    ("Yok Đôn", 1991, 115545, 12.90, 107.70, ["Đắk Lắk", "Đắk Nông"]),
    ("Chư Yang Sin", 2002, 58947, 12.42, 108.43, ["Đắk Lắk"]),
    ("Bidoup–Núi Bà", 2004, 63938, 12.15, 108.58, ["Lâm Đồng"]),
    ("Tà Đùng", 2018, 20938, 11.87, 107.98, ["Đắk Nông"]),
    ("Phước Bình", 2006, 19814, 12.05, 108.75, ["Ninh Thuận"]),
    ("Núi Chúa", 2003, 29865, 11.72, 109.15, ["Ninh Thuận"]),
    ("Cát Tiên", 1992, 73878, 11.50, 107.38, ["Đồng Nai", "Lâm Đồng", "Bình Phước"]),
    ("Bù Gia Mập", 2002, 26032, 12.20, 107.18, ["Bình Phước"]),
    ("Lò Gò–Xa Mát", 2002, 18765, 11.60, 105.90, ["Tây Ninh"]),
    ("Côn Đảo", 1993, 15043, 8.70, 106.61, ["Bà Rịa–Vũng Tàu"]),
    ("Phú Quốc", 2001, 31422, 10.33, 104.02, ["Kiên Giang"]),
    ("Tràm Chim", 1994, 7313, 10.72, 105.50, ["Đồng Tháp"]),
    ("U Minh Thượng", 2002, 8053, 9.60, 105.10, ["Kiên Giang"]),
    ("U Minh Hạ", 2006, 8286, 9.22, 104.96, ["Cà Mau"]),
    ("Mũi Cà Mau", 2003, 41862, 8.65, 104.78, ["Cà Mau"]),
]
