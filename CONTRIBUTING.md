# Add a name or fix a fact

*Tiếng Việt ở bên dưới.*

Every peak and park on the map comes from the files in [`data/`](data). Many peaks still have no name here. If you know one, please add it.

## Without any tools

1. On the map, pick the peak or park. Its number, such as `P013`, and its position are shown under it.
2. Choose **suggest a name** or **suggest a change**. For a mountain that is not there at all, choose **Is a mountain missing?** below the chart.
3. Write what it should say and where that comes from, then send it. If the form says so, it continues on GitHub, where you need a free account.

## Edit the file yourself

1. Open [`data/peaks.csv`](data/peaks.csv) on GitHub and choose the pencil.
2. Find the row by its number. To name a peak, fill in `name`, `name_link` and `checked_on`. If you have a published height, add `published_height_m` and `height_link`. If no source gives the position of the summit itself, write `approximate` under `position`.
3. Commit to a new branch and open a pull request. GitHub checks the file and says in plain words what needs fixing, if anything.

When the change is merged, the climb, the foothills, the charts, the open dataset and the text for the voice are all worked out again.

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

**Cách dễ nhất:** chọn đỉnh núi trên bản đồ, bấm **góp ý tên** hoặc **góp ý sửa** rồi điền vào mẫu. Nếu thiếu cả ngọn núi, bấm **Thiếu ngọn núi nào?** bên dưới biểu đồ. Khi mẫu chuyển sang GitHub, bạn cần đăng nhập bằng tài khoản miễn phí.

**Sửa trực tiếp:** mở [`data/peaks.csv`](data/peaks.csv) trên GitHub, bấm biểu tượng bút chì, tìm dòng theo mã (ví dụ `P013`), điền `name`, `name_link` và `checked_on`, rồi tạo pull request. GitHub sẽ tự kiểm tra và báo lỗi nếu có. Khi thay đổi được duyệt, bản đồ và bộ dữ liệu tự cập nhật.

**Nguồn:** trang của cơ quan nhà nước, bản đồ, báo chí, nghiên cứu, Wikipedia, OpenStreetMap, GeoNames, hoặc ảnh cột mốc bạn tự chụp. Vui lòng không chép từ Google Maps.

**Dùng Excel:** lưu tệp dạng **CSV UTF-8 (comma delimited)** để không mất dấu tiếng Việt.

Ý nghĩa từng cột có trong [từ điển dữ liệu](data/README.md), kèm tiếng Việt.
