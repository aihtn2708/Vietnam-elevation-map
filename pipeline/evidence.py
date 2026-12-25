"""Published figures about provinces and the elevation grid, and the sources of the whole project.

Sources for single peaks and parks are in data/.

Every source here was opened or found by search on 25 December 2026.
"""
CHECKED = "2026-12-25"

SOURCES = {
    "srtm30": ("NASA/NGA SRTM30 v2.1, tile E100N40", "https://github.com/K-Francis-H/srtm30", "Public domain", "Elevation grid"),
    "provdb": ("Vietnamese Provinces Database, GIS set of 11 March 2026", "https://github.com/thanglequoc/vietnamese-provinces-database", "MIT", "Province, commune and special-zone outlines; from sapnhap.bando.com.vn"),
    "nq202": ("Resolution 202/2025/QH15 on provincial reorganisation", "https://static3.luatvietnam.vn/uploaded/vietlawfile/2025/6/202_2025_qh15_130625135937.pdf", "Official text", "Mergers, areas and populations of the 23 new provinces"),
    "cities": ("National Assembly resolutions of 24 April and 24 August 2026, as reported by Nông thôn magazine", "https://congnghiepnongthon.vn/sau-dong-nai--quang-ninh--bac-ninh--tay-ninh-len-ke-hoach-thanh-lap-thanh-pho-truc-thuoc-trung-uong-5742.htm", "Facts cited", "The nine centrally run cities and the dates of the three newest"),
    "wiki_prov": ("Wikipedia, Provinces of Vietnam", "https://en.wikipedia.org/wiki/Provinces_of_Vietnam", "CC BY-SA 4.0", "Areas and populations of the 11 provinces not merged"),
    "gso63": ("Area of the 63 provinces, statistics office figures as copied by Wikipedia", "https://wikiwand.com/en/List_of_Regions_of_Vietnam", "CC BY-SA 4.0", "Areas and 2022 populations before the merger"),
    "copernicus": ("Copernicus DEM GLO-90, from the tiles at agran/vershiny-dem", "https://github.com/agran/vershiny-dem", "Free with attribution, © DLR/ESA", "Independent elevation check"),
    "minderhoud": ("Minderhoud et al. 2019, Nature Communications 10:3847", "https://doi.org/10.1038/s41467-019-11602-1", "CC BY 4.0", "Bias of SRTM in the Mekong Delta"),
    "ne": ("Natural Earth 1:10m land", "https://www.naturalearthdata.com", "Public domain", "Surrounding coastline on the map"),
    "wiki_parks": ("Wikipedia, List of national parks of Vietnam", "https://en.wikipedia.org/wiki/List_of_national_parks_of_Vietnam", "CC BY-SA 4.0", "Park names, years and areas"),
    "viwiki_parks": ("Vietnamese Wikipedia, protected area lists", "https://vi.wikipedia.org/wiki/Danh_s%C3%A1ch_v%C6%B0%E1%BB%9Dn_qu%E1%BB%91c_gia_t%E1%BA%A1i_Vi%E1%BB%87t_Nam", "CC BY-SA 4.0", "Count of 38 parks; newer areas"),
    "nbca": ("Nature and Biodiversity Conservation Agency of Vietnam, national park pages", "https://en.nbca.gov.vn/chuyen-muc/cong-cu-bao-ton/vuon-quoc-gia/page/1/", "Official site", "Park areas and founding decisions"),
    "geonames": ("GeoNames, highest mountains in Vietnam", "https://www.geonames.org/VN/highest-mountains-in-vietnam.html", "CC BY 4.0", "Peak names, heights, positions"),
    "osm": ("OpenStreetMap contributors, by way of HiiKER", "https://hiiker.app/peak-list/vietnam/vietnam-highest-peaks", "ODbL 1.0", "Peak names, heights, positions"),
    "gunung": ("Gunung Bagging, Vietnam", "https://www.gunungbagging.com/vietnam/", "Facts cited", "Peak heights and positions"),
}

# Official area km2 and population, same order as PROVINCES. Merged provinces: Resolution 202
# (population as stated there). The 11 others: area from the statistics office, population from Wikipedia.
OFFICIAL34 = [
    (3359.84, 8807523), (6700.39, 573119), (13795.50, 1865270), (13256.92, 1778785), (9539.93, 673091), (9068.73, 512601),
    (14109.83, 1404587), (8375.21, 1799489), (8310.18, 881384), (6207.93, 1497477), (9361.38, 4022638), (4718.60, 3619433),
    (3194.72, 4664124), (2514.81, 3567943), (3942.62, 4412264), (11114.71, 4324783), (16486.49, 3831694), (5994.45, 1622901),
    (12700.0, 1870845), (4947.11, 1432986), (11859.59, 3065628), (14832.55, 2161755), (8555.86, 2243554), (21576.53, 3583693),
    (18096.40, 3346853), (24233.07, 3872999), (8536.44, 3254170), (12737.18, 4491408), (6772.59, 14002598), (6296.20, 4257581),
    (5938.64, 4370046), (9888.91, 4952238), (6360.83, 4199824), (7942.39, 2606672),
]
# Resolution 202: parts of each merged province, as listed in the text.
RESOLUTION = {
    "Tuyên Quang": "Ha Giang, Tuyen Quang", "Lào Cai": "Yen Bai, Lao Cai", "Thái Nguyên": "Bac Kan, Thai Nguyen",
    "Phú Thọ": "Vinh Phuc, Hoa Binh, Phu Tho", "Bắc Ninh": "Bac Giang, Bac Ninh", "Hưng Yên": "Thai Binh, Hung Yen",
    "Hải Phòng": "Hai Phong, Hai Duong", "Ninh Bình": "Ha Nam, Nam Dinh, Ninh Binh", "Quảng Trị": "Quang Binh, Quang Tri",
    "Đà Nẵng": "Da Nang, Quang Nam", "Quảng Ngãi": "Kon Tum, Quang Ngai", "Gia Lai": "Binh Dinh, Gia Lai",
    "Khánh Hòa": "Ninh Thuan, Khanh Hoa", "Lâm Đồng": "Dak Nong, Binh Thuan, Lam Dong", "Đắk Lắk": "Phu Yen, Dak Lak",
    "Hồ Chí Minh City": "Ho Chi Minh City, Ba Ria-Vung Tau, Binh Duong", "Đồng Nai": "Binh Phuoc, Dong Nai",
    "Tây Ninh": "Long An, Tay Ninh", "Cần Thơ": "Can Tho, Soc Trang, Hau Giang", "Vĩnh Long": "Ben Tre, Tra Vinh, Vinh Long",
    "Đồng Tháp": "Tien Giang, Dong Thap", "Cà Mau": "Bac Lieu, Ca Mau", "An Giang": "Kien Giang, An Giang",
}
# Statistics office code, area km2, population 2022.
OFFICIAL63 = {
    "Hà Nội": ("01", 3359.84, 8435650), "Hà Giang": ("02", 7927.55, 892720), "Cao Bằng": ("04", 6700.39, 543050), "Bắc Kạn": ("06", 4859.96, 324350),
    "Tuyên Quang": ("08", 5867.95, 805780), "Lào Cai": ("10", 6364.25, 770590), "Điện Biên": ("11", 9539.93, 635920), "Lai Châu": ("12", 9068.73, 482100),
    "Sơn La": ("14", 14109.83, 1300130), "Yên Bái": ("15", 6892.67, 847250), "Hòa Bình": ("17", 4590.30, 875380), "Thái Nguyên": ("19", 3521.97, 1335990),
    "Lạng Sơn": ("20", 8310.18, 802090), "Quảng Ninh": ("22", 6207.93, 1362880), "Bắc Giang": ("24", 3895.89, 1890930), "Phú Thọ": ("25", 3534.56, 1516920),
    "Vĩnh Phúc": ("26", 1236.00, 1197620), "Bắc Ninh": ("27", 822.71, 1488200), "Hải Dương": ("30", 1668.28, 1946820), "Hải Phòng": ("31", 1526.52, 2088020),
    "Hưng Yên": ("33", 930.20, 1290850), "Thái Bình": ("34", 1584.61, 1878540), "Hà Nam": ("35", 861.93, 878000), "Nam Định": ("36", 1668.83, 1876850),
    "Ninh Bình": ("37", 1411.78, 1010700), "Thanh Hóa": ("38", 11114.71, 3722060), "Nghệ An": ("40", 16486.49, 3419990), "Hà Tĩnh": ("42", 5994.45, 1323750),
    "Quảng Bình": ("44", 7998.76, 913860), "Quảng Trị": ("45", 4701.23, 650950), "Thừa Thiên Huế": ("46", 4947.11, 1160220), "Đà Nẵng": ("48", 1284.73, 1220190),
    "Quảng Nam": ("49", 10574.86, 1519380), "Quảng Ngãi": ("51", 5155.25, 1245650), "Bình Định": ("52", 6066.40, 1504290), "Phú Yên": ("54", 5025.96, 876620),
    "Khánh Hòa": ("56", 5199.62, 1253970), "Ninh Thuận": ("58", 3355.70, 598680), "Bình Thuận": ("60", 7942.60, 1252060), "Kon Tum": ("62", 9677.30, 579910),
    "Gia Lai": ("64", 15510.13, 1590980), "Đắk Lắk": ("66", 13070.41, 1918440), "Đắk Nông": ("67", 6509.27, 670560), "Lâm Đồng": ("68", 9781.20, 1332530),
    "Bình Phước": ("70", 6873.56, 1034670), "Tây Ninh": ("72", 4041.65, 1188760), "Bình Dương": ("74", 2694.64, 2763120), "Đồng Nai": ("75", 5863.62, 3255810),
    "Bà Rịa–Vũng Tàu": ("77", 1982.56, 1178700), "Hồ Chí Minh City": ("79", 2095.39, 9389720), "Long An": ("80", 4494.78, 1734260), "Tiền Giang": ("82", 2556.36, 1785240),
    "Bến Tre": ("83", 2379.70, 1298010), "Trà Vinh": ("84", 2390.77, 1019260), "Vĩnh Long": ("86", 1525.73, 1028820), "Đồng Tháp": ("87", 3382.28, 1600170),
    "An Giang": ("89", 3536.82, 1905520), "Kiên Giang": ("91", 6352.92, 1751760), "Cần Thơ": ("92", 1440.40, 1252350), "Hậu Giang": ("93", 1622.23, 729470),
    "Sóc Trăng": ("94", 3298.20, 1197820), "Bạc Liêu": ("95", 2667.88, 921810), "Cà Mau": ("96", 5274.51, 1207630),
}
