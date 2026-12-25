# Add a name or fix a fact

*Tiếng Việt ở bên dưới.*

Every peak and park on the map comes from the files in [`data/`](data). Many peaks still have no name here. If you know one, please add it.

## Without any tools

1. On the map, pick the peak or park. Its number, such as `P013`, and its position are shown under it.
2. Choose **suggest a name** or **suggest a change**. A form opens on GitHub with the place already filled in.
3. Write what it should say and where that comes from.

## Edit the file yourself

1. Open [`data/peaks.csv`](data/peaks.csv) on GitHub and choose the pencil.
2. Find the row by its number. To name a peak, fill in `name`, `name_link` and `checked_on`. If you have a published height, add `published_height_m` and `height_link`.
3. Commit to a new branch and open a pull request. GitHub checks the file and says in plain words what needs fixing, if anything.

When the change is merged, the climb, the foothills, the charts, the open dataset and the text for the voice are all worked out again, and the map is published.

The [data dictionary](data/README.md) explains every column.

## On your computer

    pip install -r pipeline/requirements.txt
    python pipeline/update.py --check     # only look for mistakes
    python pipeline/update.py             # update the map and the dataset

To find mountains that are not in the list at all, `python pipeline/build.py --summits` writes the position and height of every summit the grid shows but `peaks.csv` does not have.

In Excel, save as **CSV UTF-8 (comma delimited)**. Any other CSV type loses Vietnamese letters.

## What counts as a source

- Good: government pages, maps and publications, news reports, research papers, Wikipedia, OpenStreetMap, GeoNames, or a sign or survey marker you photographed.
- Please do not copy from Google Maps or a paid map. Their terms do not allow it.
- If two sources disagree, use the better one in `peaks.csv` and list the other in `second_sources.csv`.

By contributing you agree that your additions are shared under the [licences of the dataset](web/open-data/README.md#licences).

---

# Đóng góp tên hoặc sửa thông tin

Mọi đỉnh núi và vườn quốc gia trên bản đồ đều lấy từ các tệp trong thư mục [`data/`](data). Nhiều đỉnh núi vẫn chưa có tên. Nếu bạn biết, hãy bổ sung giúp.

**Cách dễ nhất:** chọn đỉnh núi trên bản đồ, bấm **suggest a name** (góp ý tên) hoặc **suggest a change** (góp ý sửa), rồi điền vào mẫu trên GitHub. Bạn có thể viết bằng tiếng Việt.

**Sửa trực tiếp:** mở [`data/peaks.csv`](data/peaks.csv) trên GitHub, bấm biểu tượng bút chì, tìm dòng theo mã (ví dụ `P013`), điền `name`, `name_link` và `checked_on`, rồi tạo pull request. GitHub sẽ tự kiểm tra và báo lỗi nếu có. Khi thay đổi được duyệt, bản đồ và bộ dữ liệu tự cập nhật.

**Nguồn:** trang của cơ quan nhà nước, bản đồ, báo chí, nghiên cứu, Wikipedia, OpenStreetMap, GeoNames, hoặc ảnh cột mốc bạn tự chụp. Vui lòng không chép từ Google Maps.

**Dùng Excel:** lưu tệp dạng **CSV UTF-8 (comma delimited)** để không mất dấu tiếng Việt.

Ý nghĩa từng cột có trong [từ điển dữ liệu](data/README.md), kèm tiếng Việt.
