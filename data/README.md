# Data dictionary

These are the files to edit. The website and the open dataset are built from them, so never edit `web/data` or `web/open-data` by hand. [How to contribute](../CONTRIBUTING.md) has the steps.

| File | One row is | Edit it to |
|---|---|---|
| [`peaks.csv`](peaks.csv) | a peak | name a peak, add a height, move a position, add a peak |
| [`national_parks.csv`](national_parks.csv) | a national park | correct an area or a year, add a new park |
| [`descriptions.csv`](descriptions.csv) | a peak or park | describe terrain and vegetation, on the page and for the voice |
| [`second_sources.csv`](second_sources.csv) | a figure from another source | show that a second source agrees or disagrees |
| [`dictionary.csv`](dictionary.csv) | a column of these files | change what is allowed in a column; the checks read it |

## Three rules

1. **Numbers such as `P013` are permanent.** Leave the number empty for a new row and the script gives the next one. To take a place off the map, write `no` under `show` and keep the row.
2. **Columns that start with `auto_` are filled in for you**, such as the climb, the foothills and the commune. They help you recognise a peak. Anything typed there is replaced.
3. **A name or a height needs a link** to a page that shows it.

## Example: name a peak

`P013` has a position, a grid height and a map link, but no name. Fill in three columns:

| peak_id | name | name_link | checked_on |
|---|---|---|---|
| P013 | *the name, with accents* | *https://… a page that shows it* | *2026-12-25* |

That is enough. If the page also gives a height, add `published_height_m` and `height_link`. The climb is then worked out again from the new height.

## Every column

This part is written from `dictionary.csv`. Each meaning is followed by the Vietnamese.

<!-- dictionary -->
### `peaks.csv`

| Column | Needed | Kind | Example | What to write |
|---|---|---|---|---|
| `peak_id` | yes | id | P007 | Permanent number of the peak. Leave it empty for a new peak and the script gives the next one. Never change or reuse it<br>*Mã cố định của đỉnh núi. Để trống khi thêm đỉnh mới, chương trình sẽ tự cấp mã. Không đổi, không dùng lại mã cũ* |
| `name` | no | text | Pú Luông | Name in Vietnamese, with accents. Empty means nobody has named it here yet<br>*Tên tiếng Việt có dấu. Để trống nghĩa là chưa có tên* |
| `other_names` | no | list | Bạch Mộc Lương Tử | Other names, separated by semicolons<br>*Tên gọi khác, cách nhau bằng dấu chấm phẩy* |
| `name_link` | if there is a name | link | https://… | Web page that shows this name for this mountain<br>*Đường dẫn tới trang có tên này cho đúng ngọn núi này* |
| `published_height_m` | no | whole number | 2985 | Height in metres from a survey, map or publication. Leave it empty to use the elevation grid<br>*Độ cao (mét) theo đo đạc, bản đồ hoặc tài liệu. Để trống thì dùng độ cao từ lưới số liệu* |
| `height_link` | if there is a height | link | https://… | Web page that gives this height<br>*Đường dẫn tới nguồn của độ cao này* |
| `latitude` | yes | number | 21.5792 | Degrees north of the summit, WGS84, at least 4 decimals<br>*Vĩ độ của đỉnh (WGS84), ít nhất 4 số lẻ* |
| `longitude` | yes | number | 104.2958 | Degrees east of the summit, WGS84, at least 4 decimals<br>*Kinh độ của đỉnh (WGS84), ít nhất 4 số lẻ* |
| `position` | no | choice: exact, approximate | approximate | Write approximate if no source gives the position of the summit itself. The map then says so. Empty means exact<br>*Ghi approximate nếu chưa có nguồn cho vị trí đỉnh, bản đồ sẽ ghi rõ là gần đúng. Để trống nghĩa là chính xác* |
| `trail_start` | if there is a trail start m | text | Trạm Tôn | Popular place to start the climb on foot. The page and the voice name it next to the foothills<br>*Điểm bắt đầu leo phổ biến, hiện cùng với chân núi trên trang và trong lời đọc* |
| `trail_start_m` | if there is a trail start | whole number | 1900 | Height of that place in metres<br>*Độ cao của điểm bắt đầu (mét)* |
| `trail_start_latitude` | if there is a trail start longitude | number | 22.3527 | Degrees north of that place, at least 4 decimals. With it the map can show the place<br>*Vĩ độ của điểm bắt đầu, ít nhất 4 số lẻ. Có vị trí thì bản đồ mới vẽ được điểm này* |
| `trail_start_longitude` | if there is a trail start latitude | number | 103.7747 | Degrees east of that place, at least 4 decimals<br>*Kinh độ của điểm bắt đầu, ít nhất 4 số lẻ* |
| `trail_link` | if there is a trail start | links | https://… | Web pages that give the start of the trail, its height and its position, separated by semicolons<br>*Đường dẫn tới nguồn về điểm bắt đầu, độ cao và vị trí của nó, cách nhau bằng dấu chấm phẩy* |
| `note` | no | text | On the border with Laos | Anything a user of the data should know, in English<br>*Ghi chú cho người dùng dữ liệu* |
| `show` | yes | yes/no | yes | Write no to take the peak off the map. Do not delete the row<br>*Ghi no để ẩn khỏi bản đồ. Không xóa dòng* |
| `checked_on` | if there is a name | date | 2026-12-25 | Day the links were last opened, as year-month-day<br>*Ngày kiểm tra nguồn gần nhất, dạng năm-tháng-ngày* |
| `contributor` | no | text | aihtn2708 | Name or GitHub login of the person to thank. It appears on the public map<br>*Tên hoặc tài khoản GitHub của người đóng góp, hiện công khai trên bản đồ* |

Filled in by the script. Anything typed here is replaced:

| Column | Example | Meaning |
|---|---|---|
| `auto_height_m` | 2985 | Height the map shows: the published one if there is one, else the grid<br>*Độ cao hiển thị trên bản đồ* |
| `auto_grid_height_m` | 2793 | Highest 1 km grid cell at the summit. The true summit is usually higher<br>*Độ cao của ô lưới 1 km tại đỉnh, thường thấp hơn đỉnh thật* |
| `auto_foothill_m` | 875 | Height of the foothills: the lowest ground in Vietnam within 10 km of the summit<br>*Độ cao chân núi: nơi thấp nhất trên đất Việt Nam trong vòng 10 km quanh đỉnh* |
| `auto_climb_m` | 2110 | Elevation gain: summit height minus foothill height<br>*Độ cao tăng thêm từ chân núi lên đỉnh* |
| `auto_foothill_place` | Hạnh Phúc commune, Lào Cai | Commune and province of the foothills<br>*Xã và tỉnh của chân núi* |
| `auto_foothill_latitude` | 21.5125 | Degrees north of the foothills<br>*Vĩ độ chân núi* |
| `auto_foothill_longitude` | 104.3542 | Degrees east of the foothills<br>*Kinh độ chân núi* |
| `auto_foothill_distance_km` | 9.6 | Straight line from the summit to the foothills<br>*Khoảng cách đường chim bay từ đỉnh tới chân núi* |
| `auto_foothill_direction` | southeast | Direction of the foothills seen from the summit<br>*Hướng của chân núi nhìn từ đỉnh* |
| `auto_trail_climb_m` | 1247 | Summit height minus the height where the trail starts<br>*Độ cao tăng thêm từ điểm bắt đầu leo lên đỉnh* |
| `auto_trail_place` | Sa Pa ward, Lào Cai | Commune and province where the trail starts<br>*Xã, phường và tỉnh của điểm bắt đầu leo* |
| `auto_summit_place` | Trạm Tấu commune, Lào Cai | Commune and province at the summit<br>*Xã và tỉnh tại đỉnh* |
| `auto_provinces_2025` | Lào Cai; Sơn La | Today's provinces that the summit lies in or touches<br>*Tỉnh, thành hiện nay* |
| `auto_provinces_pre2025` | Yên Bái; Sơn La | The same for the 63 former provinces<br>*Tỉnh, thành trước tháng 7/2025* |
| `auto_landform` | high mountain | High mountain above 2,000 m, medium from 1,000 m, low below that; hill if the climb is under 200 m<br>*Núi cao trên 2.000 m, núi trung bình từ 1.000 m, núi thấp dưới 1.000 m; đồi nếu độ cao tăng thêm dưới 200 m* |
| `auto_natural_belt` | temperate mountain | Natural belt at the height of the summit, by the school geography classes. It is a rule of thumb, not a survey of what grows there<br>*Đai cao tự nhiên theo độ cao đỉnh, theo sách Địa lí 12. Không phải khảo sát thực địa* |
| `auto_map_link` | https://… | The summit on OpenTopoMap, to help identify it<br>*Vị trí đỉnh trên OpenTopoMap để dễ nhận ra* |

### `national_parks.csv`

| Column | Needed | Kind | Example | What to write |
|---|---|---|---|---|
| `park_id` | yes | id | N021 | Permanent number of the park. Leave it empty for a new park. Never change or reuse it<br>*Mã cố định của vườn quốc gia. Để trống khi thêm mới* |
| `name` | yes | text | Cúc Phương | Name in Vietnamese, with accents, without "Vườn quốc gia"<br>*Tên tiếng Việt có dấu, không ghi "Vườn quốc gia"* |
| `other_names` | no | list |  | Other names, separated by semicolons<br>*Tên gọi khác* |
| `year_founded` | yes | whole number | 1966 | Year it became a national park<br>*Năm trở thành vườn quốc gia* |
| `area_ha` | yes | whole number | 22200 | Official area in hectares, without the buffer zone<br>*Diện tích chính thức (ha), không gồm vùng đệm* |
| `latitude` | yes | number | 20.32 | Degrees north of the approximate centre<br>*Vĩ độ tâm (gần đúng)* |
| `longitude` | yes | number | 105.6 | Degrees east of the approximate centre<br>*Kinh độ tâm (gần đúng)* |
| `provinces_pre2025` | yes | list | Ninh Bình; Hòa Bình; Thanh Hóa | Provinces by their names before July 2025, separated by semicolons. The script works out today's<br>*Các tỉnh theo tên trước tháng 7/2025. Chương trình tự suy ra tên mới* |
| `source_link` | yes | link | https://… | Web page that gives the area<br>*Đường dẫn tới nguồn của diện tích* |
| `note` | no | text |  | Anything a user of the data should know, in English<br>*Ghi chú* |
| `show` | yes | yes/no | yes | Write no to take the park off the map<br>*Ghi no để ẩn khỏi bản đồ* |
| `checked_on` | yes | date | 2026-12-25 | Day the link was last opened, as year-month-day<br>*Ngày kiểm tra nguồn* |
| `contributor` | no | text |  | Person to thank. It appears on the public map<br>*Người đóng góp, hiện công khai trên bản đồ* |

Filled in by the script. Anything typed here is replaced:

| Column | Example | Meaning |
|---|---|---|
| `auto_area_km2` | 222 | Area in km²<br>*Diện tích (km²)* |
| `auto_provinces_2025` | Ninh Bình; Thanh Hóa; Phú Thọ | Today's provinces<br>*Tỉnh, thành hiện nay* |
| `auto_map_link` | https://… | The centre on OpenTopoMap<br>*Vị trí tâm trên OpenTopoMap* |

### `descriptions.csv`

| Column | Needed | Kind | Example | What to write |
|---|---|---|---|---|
| `place_id` | yes | id | P001 | peak_id or park_id of the place. One row per place<br>*Mã đỉnh núi hoặc vườn quốc gia. Mỗi nơi một dòng* |
| `terrain` | no | text | A granite massif with steep ridges. | Rock, shape and slopes, in English. One or two sentences<br>*Địa hình, viết bằng tiếng Anh* |
| `vegetation` | no | text | Bamboo grassland and dwarf rhododendron near the top. | What grows there, in English. One or two sentences. If it is empty, the script writes what to expect at that height<br>*Thực vật, viết bằng tiếng Anh* |
| `terrain_vi` | if there is a terrain | text | Khối núi đá hoa cương, sườn dốc. | The same in Vietnamese. The voice reads this<br>*Địa hình, viết bằng tiếng Việt. Giọng đọc dùng câu này* |
| `vegetation_vi` | if there is a vegetation | text | Gần đỉnh có trúc thấp và đỗ quyên. | The same in Vietnamese. The voice reads this<br>*Thực vật, viết bằng tiếng Việt. Giọng đọc dùng câu này* |
| `voice_text_vi` | no | text |  | Full Vietnamese text for the voice, only if you want to replace the one the script writes<br>*Toàn bộ lời đọc tiếng Việt, chỉ điền khi muốn thay lời do chương trình viết* |
| `voice_text_en` | no | text |  | The same for the English voice<br>*Tương tự cho giọng đọc tiếng Anh* |
| `source_link` | yes | links | https://… | Where the description comes from. Separate several links with semicolons<br>*Nguồn của phần mô tả* |
| `checked_on` | yes | date | 2026-12-25 | Day the link was last opened, as year-month-day<br>*Ngày kiểm tra nguồn* |
| `contributor` | no | text |  | Person to thank. It appears on the public map<br>*Người đóng góp, hiện công khai trên bản đồ* |

### `second_sources.csv`

| Column | Needed | Kind | Example | What to write |
|---|---|---|---|---|
| `place_id` | yes | id | P002 | peak_id or park_id of the place<br>*Mã đỉnh núi hoặc vườn quốc gia* |
| `fact` | yes | choice: height_m, trail_start_m, area_ha, year_founded | height_m | Which figure this source gives<br>*Số liệu mà nguồn này đưa ra* |
| `value` | yes | whole number | 3083 | The figure in this source, even if it disagrees<br>*Giá trị theo nguồn này, kể cả khi khác* |
| `source_name` | yes | text | GeoNames | Who published it<br>*Tên nguồn* |
| `source_link` | yes | link | https://… | Web page that gives the figure<br>*Đường dẫn* |
| `checked_on` | yes | date | 2026-12-25 | Day the link was last opened, as year-month-day<br>*Ngày kiểm tra nguồn* |
<!-- end -->

## How the automatic columns are worked out

- **Foothills**: the lowest 1 km cell in Vietnam within 10 km of the summit.
- **Climb**: summit height minus foothill height. It is the elevation gain of the mountain, not of a trail.
- **Landform**: above 2,000 m is a high mountain, from 1,000 m a medium one, below that a low one. A summit that climbs less than 200 m is a hill.
- **Natural belt**: tropical up to about 650 m in the north and 950 m in the south, subtropical up to 2,600 m, temperate above. These are the classes of the [grade 12 geography book](https://loigiaihay.com/bai-3-su-phan-hoa-da-dang-cua-thien-nhien-sgk-dia-li-12-ket-noi-tri-thuc-voi-cuoc-song-a167218.html), which gives 600–700 m and 900–1,000 m. They say what to expect at that height, not what grows there today.
