"use strict";
/* Every text on the page, as [English, Vietnamese]. {name} marks a value filled in by app.js.
   index.html points here with data-t (text), data-h (text with links) and data-l (label for screen readers).
   The page opens in the language of ?lang=vi or ?lang=en, else the last choice, else the browser's language. */
globalThis.i18n = (() => {
  const TEXT = {
    title: ["Vietnam elevation map", "Bản đồ độ cao Việt Nam"],
    headline: ["Elevation, peaks and national parks of Vietnam", "Độ cao, đỉnh núi và vườn quốc gia Việt Nam"],
    lead: ["Choose a province to see which way its land slopes.", "Chọn một tỉnh để xem địa hình nghiêng về hướng nào."],
    tilt: ["{name} slopes down from the {hi} to the {lo}", "{name} thấp dần từ {hi} xuống {lo}"],
    lean: ["{name} is generally higher towards the {hi}", "{name} nhìn chung cao hơn về phía {hi}"],
    flat: ["{name} is almost flat, mostly {a}–{b} m high", "{name} gần như bằng phẳng, phần lớn chỉ cao {a}–{b} m"],
    mixedHigh: ["{name} is mountainous all over, with no main slope", "{name} có núi khắp nơi, không nghiêng hẳn về phía nào"],
    mixedLow: ["{name} is mostly flat, with a few hills", "{name} phần lớn bằng phẳng, xen vài ngọn đồi núi"],
    sides: ["On average about {h} m in the {hi} and {l} m in the {lo}.", "Trung bình cao khoảng {h} m ở phía {hi} và {l} m ở phía {lo}."],
    range: ["Most of the land lies between {a} and {b} m.", "Phần lớn đất cao từ {a} đến {b} m."], tinyTilt: ["Slightly higher in the {hi}.", "Hơi cao hơn ở phía {hi}."],
    exceptPeak: ["The highest point is {top}, {h} m.", "Điểm cao nhất là {top}, {h} m."],
    steep0: ["Level ground", "Mặt đất gần như bằng"], steep1: ["Gentle ground", "Địa hình thoải"], steep2: ["Moderately steep ground", "Địa hình dốc vừa"], steep3: ["Steep ground", "Địa hình dốc"], steep4: ["Very steep ground", "Địa hình rất dốc"],
    perKm: [": the height changes by about {v} m per km.", ": cứ 1 km, độ cao thay đổi khoảng {v} m."], perKmTiny: [": the height changes by less than 1 m per km.", ": cứ 1 km, độ cao thay đổi chưa tới 1 m."],
    zoneTitle: ["{name}: low islands and reefs, with no main slope", "{name}: đảo thấp và rạn san hô, không nghiêng về phía nào"],
    zoneLead: ["These islands are too small for the 1 km elevation grid.", "Các đảo này quá nhỏ so với lưới độ cao 1 km."],
    resize: ["Drag to resize the map and the panel. Double-click for the usual size.", "Kéo để đổi kích thước bản đồ và bảng thông tin. Bấm đúp để về cỡ mặc định."],
    language: ["Language", "Ngôn ngữ"],
    version: ["Province version", "Phiên bản tỉnh thành"],
    now34: ["34 provinces, today", "34 tỉnh thành hiện nay"],
    old63: ["63 provinces, before 2025", "63 tỉnh thành trước 2025"],
    pick: ["Choose a province", "Chọn tỉnh thành"],
    stage: ["Elevation map of Vietnam", "Bản đồ độ cao Việt Nam"],
    loading: ["Loading elevation data", "Đang tải dữ liệu độ cao"],
    profile: ["Profile", "Mặt cắt"], peaks: ["Peaks", "Đỉnh núi"], parks: ["Parks", "Vườn QG"], reset: ["Reset", "Đặt lại"],
    exag: ["Height", "Phóng đại độ cao"],
    hint: ["Point at or tap the map to read its elevation", "Chỉ hoặc chạm vào bản đồ để xem độ cao"],
    profileLabel: ["Elevation profile", "Mặt cắt độ cao"], closeProfile: ["Close profile", "Đóng mặt cắt"], close: ["Close", "Đóng"],
    chartLabel: ["Elevation along the line", "Độ cao dọc theo đường cắt"],
    histLabel: ["Land area by elevation", "Diện tích đất theo độ cao"], histNote: ["Land area at each elevation", "Diện tích đất ở mỗi độ cao"],
    lowest: ["Lowest elevation shown", "Độ cao thấp nhất hiển thị"], highest: ["Highest elevation shown", "Độ cao cao nhất hiển thị"],
    from: ["From", "Từ"], to: ["to", "đến"],
    colours: ["Colour style", "Kiểu màu"], smooth: ["Smooth colours", "Màu chuyển dần"], bands: ["Elevation bands", "Bậc độ cao"],
    mix: ["Lowland, hill and highland", "Đất thấp, đồi và núi"],
    keyFoot: ["Sea level to foothills", "Mực nước biển đến chân núi"], keyClimb: ["Climb to the summit", "Chân núi lên đỉnh"],
    compare: ["Compare provinces", "So sánh tỉnh thành"], rank: ["Rank by", "Xếp theo"],
    sortMean: ["Average elevation", "Độ cao trung bình"], sortShare: ["Share in chosen range", "Tỉ lệ trong khoảng đã chọn"],
    sortArea: ["Area in chosen range", "Diện tích trong khoảng đã chọn"], sortMax: ["Highest cell", "Ô lưới cao nhất"],
    data: ["Use this data", "Dùng dữ liệu này"],
    dataNote: ["Every table is open. Take it into Excel, Power BI, Tableau, QGIS or your own code.", "Mọi bảng dữ liệu đều mở. Bạn có thể dùng trong Excel, Power BI, Tableau, QGIS hoặc mã của riêng mình."],
    fileAll: ["All files and guide", "Tất cả tệp và hướng dẫn"], fileHelp: ["Name a peak or fix a fact", "Góp tên núi, sửa thông tin"], fileDb: ["Database (GeoPackage)", "Cơ sở dữ liệu (GeoPackage)"],
    file34: ["34 provinces, CSV", "34 tỉnh thành, CSV"], file63: ["63 provinces, CSV", "63 tỉnh thành, CSV"], filePeaks: ["Peaks, CSV", "Đỉnh núi, CSV"],
    fileParks: ["National parks, CSV", "Vườn quốc gia, CSV"], fileChecks: ["Fact checks, CSV", "Kiểm chứng số liệu, CSV"],
    checks: ["{total} facts were checked against a second source or method, last on {date}. {ok} agree; the other {other} are listed with the reason or the conflicting figure.",
      "{total} số liệu đã được đối chiếu với nguồn hoặc cách tính thứ hai, lần gần nhất ngày {date}. {ok} số liệu khớp; {other} số liệu còn lại được liệt kê kèm lý do hoặc con số khác."],
    unnamed: ["{n} peaks still have no name here. If you know one, pick it in the peaks chart and choose “suggest a name”.", "Còn {n} đỉnh núi chưa có tên ở đây. Nếu bạn biết, hãy chọn đỉnh đó trong biểu đồ rồi bấm “góp ý tên”."],

    all: ["All Vietnam", "Toàn Việt Nam"], vietnam: ["Vietnam", "Việt Nam"],
    provinces: ["Provinces and cities", "Tỉnh, thành phố"], zones: ["Special zones", "Đặc khu"],
    is34: ["34 provinces and cities, in place since 1 July 2025", "34 tỉnh, thành phố, áp dụng từ ngày 1 tháng 7 năm 2025"],
    is63: ["63 provinces and cities, as they were before 1 July 2025", "63 tỉnh, thành phố như trước ngày 1 tháng 7 năm 2025"],
    formed: ["After {list} merged in 2025", "Sau khi hợp nhất {list} năm 2025"], cityThen: [", a centrally run city since {date}", ", trở thành thành phố trực thuộc trung ương từ ngày {date}"], withZone: [", including the {name} special zone", ", gồm cả đặc khu {name}"],
    merged: ["Merged in 2025 with {list} to form {name}.", "Năm 2025 hợp nhất với {list} thành {name}."],
    unmerged: ["Not merged in 2025.", "Không sáp nhập trong năm 2025."], citySince: [" A centrally run city since {date}.", " Là thành phố trực thuộc trung ương từ ngày {date}."],
    hasZone: [" Includes the {name} special zone.", " Có đặc khu {name}."], nowIn: [", now {name}", ", nay thuộc {name}"],
    and: [" and ", " và "], country: ["{share} of the country", "{share} cả nước"], area: ["{share} of the area", "{share} diện tích"],
    under: ["under {v}", "dưới {v}"], metres: ["{v} metres", "{v} mét"], upwards: ["{a} m and up: {v} km²", "Từ {a} m trở lên: {v} km²"], between: ["{a}–{b} m: {v} km²", "{a}–{b} m: {v} km²"],
    ring1: ["Under 50 m", "Dưới 50 m"], ring2: ["50–500 m", "50–500 m"], ring3: ["Above 500 m", "Trên 500 m"],
    pAll: ["All", "Tất cả"], pLow: ["Lowlands, under 10 m", "Đất thấp, dưới 10 m"], pHill: ["Hills, 200–500 m", "Đồi, 200–500 m"], pHigh: ["Highlands, 500–1,500 m", "Vùng cao, 500–1.500 m"], pTop: ["High mountains, over 1,500 m", "Núi cao, trên 1.500 m"],

    peakTop: ["Highest peaks", "Các đỉnh cao nhất"], peakHead: ["Highest peaks in {place}", "Các đỉnh cao nhất: {place}"],
    peakNote: ["Foothills are where a mountain starts to rise: the lowest ground within 10 km of its top. Pick a peak to see its climb on the map.",
      "Chân núi là nơi ngọn núi bắt đầu nhô lên: điểm thấp nhất trong vòng 10 km quanh đỉnh. Chọn một đỉnh để xem trên bản đồ."],
    noPeaks: ["No peaks here. This is flat delta land.", "Không có đỉnh núi nào. Đây là vùng đồng bằng bằng phẳng."],
    fromHeight: ["from {v} m", "từ {v} m"], noName: ["Unnamed {id}", "Chưa có tên {id}"], noNameTitle: ["Unnamed peak {id}", "Đỉnh chưa có tên {id}"],
    foothills: ["Foothills", "Chân núi"], climb: ["Climb", "Độ cao tăng thêm"], summit: ["Summit", "Đỉnh núi"], away: ["{place}, {km} km {way} of the top", "{place}, cách đỉnh {km} km về phía {way}"],
    trail: ["{name}, a popular start", "{name}, điểm leo phổ biến"], trailKey: ["Popular start of the climb", "Điểm leo phổ biến"],
    trailClimb: ["From the foothills. From {name} it is about {v} m.", "Tính từ chân núi. Nếu leo từ {name} thì còn khoảng {v} m."],
    noTrail: ["Real trails often start higher than these theoretical foothills, so the actual route may climb less.", "Đường leo thực tế thường bắt đầu cao hơn điểm chân núi lý thuyết, nên quãng đường thực tế có thể tăng độ cao ít hơn."],
    side: ["See the slope from the side", "Xem sườn núi nhìn ngang"], climbLabel: ["{v} m climb", "tăng {v} m"],
    terrain: ["Terrain", "Địa hình"], vegetation: ["Vegetation", "Thảm thực vật"], expected: ["Expected vegetation", "Thảm thực vật dự kiến"],
    listen: ["Listen, {s} s", "Nghe mô tả, {s} giây"], pause: ["Pause", "Tạm dừng"], noSound: ["The recording could not be loaded", "Không tải được bản ghi âm"], voice: ["Synthetic voice, VieNeu-TTS", "Giọng đọc tổng hợp, VieNeu-TTS"],
    listenHere: ["Listen, your browser’s voice", "Nghe bằng giọng của trình duyệt"], noVoice: ["This device has no English voice", "Máy này không có giọng đọc tiếng Việt"],
    topo: ["Find it on OpenTopoMap", "Xem trên OpenTopoMap"], or: [" or ", " hoặc "], suggestName: ["suggest a name", "góp ý tên"], suggest: ["suggest a change", "góp ý sửa"],
    roughly: ["The position on the map is approximate. If you know the exact spot, please suggest it.", "Vị trí trên bản đồ là gần đúng. Nếu biết vị trí chính xác, mời bạn góp ý."],
    also: ["Also called {name}. ", "Còn gọi là {name}. "], thanks: [" Thanks to {name}.", " Cảm ơn {name}."],
    missing: ["Is a mountain missing? Suggest it", "Thiếu ngọn núi nào? Góp ý thêm"],
    formName: ["Suggest a name for {id}", "Góp ý tên cho {id}"], formChange: ["Suggest a change to {name}", "Góp ý sửa: {name}"], formNew: ["Suggest a missing mountain", "Góp ý thêm ngọn núi"],
    formWhat: ["What to change", "Muốn sửa gì"], whatName: ["Name", "Tên"], whatHeight: ["Height", "Độ cao"], whatPosition: ["Position", "Vị trí"], whatTrail: ["Start of the climb", "Điểm bắt đầu leo"], whatNature: ["Terrain or vegetation", "Địa hình, thực vật"], whatOther: ["Something else", "Khác"],
    formText: ["What it should say", "Nội dung đúng"], formTextName: ["Name, and other names people use", "Tên núi và các tên gọi khác"], formTextNew: ["Name, province, and position or height if you know them", "Tên núi, tỉnh thành, vị trí hoặc độ cao nếu biết"],
    formSource: ["How do you know? A web link is best", "Bạn biết từ đâu? Tốt nhất là đường dẫn trang web"], formSourceNote: ["Please don’t copy from Google Maps: its terms do not allow it.", "Vui lòng không chép từ Google Maps vì điều khoản không cho phép."],
    formThanks: ["Your name, to be thanked on the map (optional)", "Tên bạn để cảm ơn trên bản đồ (không bắt buộc)"],
    formSend: ["Send", "Gửi góp ý"], formSending: ["Sending", "Đang gửi"], formGithub: ["Continue on GitHub", "Tiếp tục trên GitHub"], formCancel: ["Cancel", "Hủy"],
    formPublic: ["No account needed. What you send is public.", "Không cần tài khoản. Nội dung bạn gửi sẽ công khai."], formAccount: ["This opens GitHub with your text filled in. GitHub asks you to sign in with a free account. What you send is public.", "Nút này mở GitHub với nội dung đã điền sẵn. GitHub sẽ yêu cầu đăng nhập, tài khoản miễn phí. Nội dung bạn gửi sẽ công khai."],
    formDone: ["Thank you! Your suggestion was sent. The map changes once it has been checked.", "Cảm ơn bạn! Góp ý đã được gửi. Bản đồ sẽ được cập nhật sau khi kiểm tra."], formSee: ["See it on GitHub", "Xem trên GitHub"], formFailed: ["It could not be sent. Your text is still here: please continue on GitHub instead.", "Chưa gửi được. Nội dung vẫn còn đây, mời bạn tiếp tục trên GitHub."],
    parkHead: ["National parks in {place}", "Vườn quốc gia: {place}"], parkTop: ["Largest national parks", "Các vườn quốc gia lớn nhất"], parkCount: ["Vietnam has {n}. Choose a province to see its own.", "Việt Nam có {n} vườn quốc gia. Chọn một tỉnh để xem riêng."],
    noParks: ["There is no national park in this province.", "Tỉnh này không có vườn quốc gia."], parkSince: ["National park since {year}", "Vườn quốc gia từ {year}"], park: ["National park", "Vườn quốc gia"],
    parkTitle: ["{name} National Park", "Vườn quốc gia {name}"], parkText: ["{ha} ha, a national park since {year}, in {place}.", "Rộng {ha} ha, là vườn quốc gia từ năm {year}, thuộc {place}."],

    line1: ["Fansipan to the Red River Delta", "Fansipan đến đồng bằng sông Hồng"], line2: ["Laos border to Đà Nẵng", "Biên giới Lào đến Đà Nẵng"], line3: ["Central Highlands to Nha Trang", "Tây Nguyên đến Nha Trang"], line4: ["Across the Mekong Delta", "Ngang đồng bằng sông Cửu Long"],
    yourLine: ["Your line", "Đường của bạn"], footTo: ["Foothills to {name}", "Từ chân núi lên {name}"], theSummit: ["the summit", "đỉnh"],
    lineInfo: ["{km} km, from {lo} to {hi} m. Click two points on the map to draw your own.", "{km} km, từ {lo} đến {hi} m. Bấm hai điểm trên bản đồ để vẽ đường của bạn."],
    lineOut: ["That line is outside the area covered. Click two points in Vietnam.", "Đường này nằm ngoài vùng dữ liệu. Hãy bấm hai điểm trong Việt Nam."],
    sideInfo: ["{km} km in a straight line, not a trail. The 1 km grid rounds off the top, so it reads lower than {h}.", "{km} km theo đường thẳng, không phải đường leo. Lưới 1 km làm tròn đỉnh núi nên thấp hơn {h}."],
    sideInfo2: ["{km} km in a straight line, not a trail. The 1 km grid rounds off the top, so the real one is higher.", "{km} km theo đường thẳng, không phải đường leo. Lưới 1 km làm tròn đỉnh núi nên đỉnh thật cao hơn."],
    clickEnd: ["Now click the end point", "Bấm chọn điểm cuối"], clickNote: ["The profile runs in a straight line between the two.", "Mặt cắt đi theo đường thẳng giữa hai điểm."],
    notCovered: ["Not covered", "Không có dữ liệu"], atKm: ["{v} m at {km} km", "{v} m tại km {km}"],
    zoneRead: ["{name} special zone: reefs and low islets, close to sea level", "Đặc khu {name}: rạn san hô và đảo thấp, gần mực nước biển"], outside: ["Outside Vietnam’s land area, {at}", "Ngoài phần đất liền Việt Nam, {at}"],
    noGl: ["This map needs WebGL, which this browser has turned off. The figures beside it still work.", "Bản đồ cần WebGL nhưng trình duyệt này đang tắt. Các số liệu bên cạnh vẫn dùng được."],
    failed: ["The map could not be loaded. Reload the page to try again.", "Không tải được bản đồ. Hãy tải lại trang để thử lại."],
    closeUp: [" Close-up terrain: ", " Địa hình chi tiết: "],

    about: ["About the data", "Về dữ liệu"],
    note1: ["Elevation is NASA’s SRTM30, measured by radar from the Space Shuttle in February 2000. Each cell averages about 1 km², so sharp summits read low: Fansipan, surveyed at 3,147 m, reads 2,885 m here.",
      "Độ cao lấy từ SRTM30 của NASA, đo bằng radar trên tàu con thoi vào tháng 2 năm 2000. Mỗi ô lưới là trung bình của khoảng 1 km² nên các đỉnh nhọn bị thấp đi: Fansipan đo được 3.147 m nhưng ở đây chỉ là 2.885 m."],
    note2: ["A peak’s climb is its height above its foothills. The foothills here are the lowest ground within 10 km of the top, so they are a measure of the mountain, not a trailhead. Named peaks use published heights. Unnamed ones, and any peak marked ≈, use the 1 km grid and are really higher.",
      "Độ cao tăng thêm là khoảng cách từ chân núi lên đỉnh. Chân núi ở đây là điểm thấp nhất trong vòng 10 km quanh đỉnh, dùng để đo ngọn núi chứ không phải nơi bắt đầu leo. Đỉnh có tên dùng độ cao đã công bố. Đỉnh chưa có tên và đỉnh có dấu ≈ dùng lưới 1 km nên thực tế cao hơn."],
    slopeNote: ["The slope in the title is the direction of a flat plane fitted through the 1 km grid of the province’s mainland. The two heights are averages of the fifth of the land furthest to each side. Steepness is measured between neighbouring 1 km cells, so real hillsides are much steeper.",
      "Hướng nghiêng ở tiêu đề là hướng của mặt phẳng khớp nhất với lưới độ cao 1 km trên phần đất liền của tỉnh. Hai độ cao là trung bình của một phần năm diện tích nằm xa nhất về mỗi phía. Độ dốc đo giữa các ô 1 km liền kề nên sườn núi thật dốc hơn nhiều."],
    note3: ["Park circles show each park’s true size around its approximate centre, not its boundary.", "Vòng tròn cho biết diện tích thật của mỗi vườn quốc gia quanh vị trí tâm gần đúng, không phải ranh giới."],
    note4: ["Terrain and vegetation come from published descriptions, some of them about 20 years old, so forest cover may have changed. Where a peak has no description, the page says what the school geography books expect at that height. A synthetic voice reads the texts: <a href=\"https://github.com/pnnbao97/VieNeu-TTS\">VieNeu-TTS</a>.",
      "Địa hình và thảm thực vật lấy từ tài liệu đã công bố, một số cách đây khoảng 20 năm, nên diện tích rừng có thể đã thay đổi. Với đỉnh núi chưa có mô tả, trang này nêu kiểu thực vật thường gặp ở độ cao đó theo sách Địa lí 12. Lời đọc dùng giọng tổng hợp <a href=\"https://github.com/pnnbao97/VieNeu-TTS\">VieNeu-TTS</a>."],
    credits: ["Sources: {srtm} (public domain), {prov} (MIT), {ne} (public domain). Peak positions from {geo} (CC BY) and © {osm} contributors. Drawn with {ml}.",
      "Nguồn: {srtm} (phạm vi công cộng), {prov} (MIT), {ne} (phạm vi công cộng). Vị trí đỉnh núi từ {geo} (CC BY) và cộng đồng © {osm}. Vẽ bằng {ml}."]
  };
  const LINKS = Object.fromEntries(Object.entries({
    srtm: ["NASA/NGA SRTM", "https://www.usgs.gov/centers/eros/science/shuttle-radar-topography-mission-srtm"], prov: ["Vietnamese Provinces Database", "https://github.com/thanglequoc/vietnamese-provinces-database"],
    ne: ["Natural Earth", "https://www.naturalearthdata.com"], geo: ["GeoNames", "https://www.geonames.org"], osm: ["OpenStreetMap", "https://www.openstreetmap.org/copyright"], ml: ["MapLibre GL JS", "https://maplibre.org"]
  }).map(([k, [name, url]]) => [k, `<a href="${url}">${name}</a>`]));
  const LANGS = ["en", "vi"], WAYS = { north: "bắc", northeast: "đông bắc", east: "đông", southeast: "đông nam", south: "nam", southwest: "tây nam", west: "tây", northwest: "tây bắc" };
  const KINDS = { commune: "xã", ward: "phường", "special zone": "đặc khu" };
  const saved = () => { try { return localStorage.getItem("lang"); } catch { return null; } };
  const asked = new URLSearchParams(location.search).get("lang");
  let lang = [asked, saved(), (navigator.language || "").slice(0, 2)].find(l => LANGS.includes(l)) ?? "en";

  const t = (key, values = {}) => TEXT[key][LANGS.indexOf(lang)].replace(/\{(\w+)\}/g, (all, k) => k in values ? values[k] : all);
  function apply() {
    document.documentElement.lang = lang; document.title = t("title");
    for (const e of document.querySelectorAll("[data-t]")) e.textContent = t(e.dataset.t);
    for (const e of document.querySelectorAll("[data-h]")) e.innerHTML = t(e.dataset.h, LINKS);      // only texts from this file
    for (const e of document.querySelectorAll("[data-l]")) e.setAttribute("aria-label", t(e.dataset.l));
    for (const b of document.querySelectorAll("[data-lang]")) b.setAttribute("aria-pressed", b.dataset.lang === lang);
  }
  function set(l) {
    if (l === lang || !LANGS.includes(l)) return;
    lang = l;
    try { localStorage.setItem("lang", l); } catch {}
    try { const u = new URL(location.href); u.searchParams.set("lang", l); history.replaceState(null, "", u); } catch {}
    apply(); i18n.onchange?.();
  }
  for (const b of document.querySelectorAll("[data-lang]")) b.onclick = () => set(b.dataset.lang);
  apply();
  return {
    t, set, get lang() { return lang; },
    /** Name of a province or city as people write it in the page's language. */
    place: n => lang === "vi" && n === "Hồ Chí Minh City" ? "TP. Hồ Chí Minh" : n,
    commune: ([name, kind]) => lang === "vi" ? `${KINDS[kind]} ${name}` : `${name} ${kind}`,
    way: w => lang === "vi" ? WAYS[w] : w,
    date: iso => { const [y, m, d] = iso.split("-").map(Number); return lang === "vi" ? `${d} tháng ${m} năm ${y}` : new Date(y, m - 1, d).toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric" }); },
    number: (digits = 0) => new Intl.NumberFormat(lang === "vi" ? "vi-VN" : "en-US", { minimumFractionDigits: digits, maximumFractionDigits: digits })
  };
})();
