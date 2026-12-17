# Flow

Nhật ký chăm sóc trên trình duyệt. Vercel phục vụ trang tĩnh, Supabase cung cấp Auth, REST và Realtime.

## Phát triển

Chạy `python3 -m http.server 8000` rồi mở http://localhost:8000. Local và preview hiển thị màn hình đăng nhập ngoại tuyến. Chỉ hai origin HTTPS trong index.html được kết nối production. Khi thêm tên miền cần kiểm tra cả danh sách redirect của Supabase Auth.

Cài Python, Chrome hoặc Chromium và `python3 -m pip install playwright==1.56.0`. Chạy `python3 scripts/test.py`. Các bài kiểm thử chặn request mạng và dùng dữ liệu giả. Publishable key dành cho trình duyệt, mọi quyền dữ liệu phải được kiểm soát bằng RLS. Không đưa file xuất, phiên đăng nhập hay service role key vào Git.

## Phát hành

1. Làm việc trên nhánh riêng và mở PR. Chỉ hợp nhất khi job `check` thành công và đã xem diff. Kiểm tra thay đổi schema tương thích với cả phiên bản trước, sao lưu và thử phục hồi trên môi trường tách biệt trước mọi migration. JSON nhật ký không thay thế backup database.
2. Kết nối dự án Vercel `fluid-tracker` với GitHub `molly-mocus/flow`, chọn nhánh production `main`. Khi kết nối hoạt động, mỗi lần push lên nhánh khác tạo preview, mỗi lần cập nhật main triển khai production. Không cần tạo tag để triển khai.
3. Vercel chạy lệnh build trong `vercel.json`. Thư mục dist chứa index.html, rx-worker.js, flow.png, meal.png, pill.png và manifest.webmanifest. Kiểm tra trạng thái READY và phiên bản trên tên miền production.
4. Khi có lỗi, dùng Instant Rollback về deployment đã ghi, kiểm tra lại alias và đăng nhập. Rollback ứng dụng không hoàn tác database. Không phục hồi đè dữ liệu mới. Nếu cần sửa schema, áp dụng migration bù đã được kiểm thử.

Xem [danh sách công việc](BACKLOG.md).

## Báo cáo PDF cho bác sĩ

Tài khoản quản trị chọn ngày và giờ bắt đầu kỳ 24 giờ trong Tổng quan, nhấn **Xuất báo cáo PDF cho bác sĩ**, xem trước rồi tải PDF hoặc chia sẻ trên thiết bị hỗ trợ. File A4 được tạo từ dữ liệu đang hiển thị trên thiết bị. Kiểm tra đồng bộ và ghi chú trước khi gửi. Không kèm ảnh hay email tài khoản. Mỗi trang là một ảnh, văn bản không tìm kiếm được. Không gửi tự động.

Kiểm thử ngoại tuyến bằng `python3 scripts/report.py`.

## Huyết áp và nhịp tim

Trong Tổng quan, chọn Sáng, Tối hoặc Đo thêm. Có thể mở nhanh từ mục nhập liệu. Thời gian thực đo quyết định kỳ báo cáo. Người quản trị nhập và sửa số đo, người xem chỉ đọc. Cài đặt giờ đo và ngưỡng dùng chung nằm trong Cài đặt. Ngưỡng mặc định để trống. Chỉ báo trong ứng dụng, không gửi thông báo tự động.

Số đo lưu riêng ở flow_vitals, không cộng vào tổng dịch và không thuộc bản sao JSON nhật ký dịch. PDF bao gồm số đo trong kỳ. Nhật ký kèm chi tiết bắt đầu ở trang đầu, chỉ sang trang khi hết chỗ.

Chạy scripts/vitals.py bằng Python để thử ngoại tuyến. Chỉ chạy scripts/staging.sql và scripts/policies.sql trên PostgreSQL dùng một lần cho CI. Migration production yêu cầu các hàm xác thực, nhật ký và đồng bộ sẵn có của dự án.

Nhập họ tên và nhấn Lưu thông tin trong **Cài đặt → Thông tin bệnh nhân**. Nếu thiếu tên, ứng dụng chuyển tới mục này rồi tự mở lại báo cáo sau khi lưu. Tên xuất hiện trên mỗi trang A4, không đưa vào tên tệp hoặc gửi tới Supabase. Nếu chọn nhớ tên, ứng dụng lưu tên trên trình duyệt theo tài khoản khi nhấn Lưu. Bỏ chọn để xóa tên đã nhớ.

## Tổng kết theo khoảng ngày

Trong Tổng quan, mở **Tổng kết theo khoảng ngày**. Chọn từ ngày đến hết ngày hoặc chọn nhanh 7, 14, 30 ngày kết thúc vào ngày báo cáo. Giới hạn 366 ngày mỗi lần. Mỗi ngày theo giờ bắt đầu kỳ 24 giờ đã chọn, dẫn lưu dưới gan theo ngày hạch toán. Chạm vào một ngày để xem nhật ký. Tổng chỉ cộng dữ liệu đã ghi. Chênh lệch dịch chưa trừ hao hụt. Bảng hiển thị huyết áp và mạch lần cuối cùng mỗi kỳ cùng số lần đo. Quản trị viên có thể xuất PDF A4. Biểu đồ dịch xuất hiện nếu có dữ liệu và đủ chỗ, với khoảng 2 đến 31 ngày.

### Chia sẻ báo cáo
Quản trị viên mở báo cáo ngày hoặc khoảng ngày, kiểm tra tên và ghi chú rồi chọn **Chia sẻ bằng link → Tạo link**. Thời hạn là 1 giờ, 24 giờ (mặc định) hoặc 7 ngày. Ai có link đều xem được bản chụp A4 đã tạo mà không cần tài khoản. Chỉ gửi riêng cho người nhận. Thay đổi nhật ký không cập nhật bản đã chia sẻ.

Thu hồi trong **Cài đặt → Link báo cáo** để chặn lượt mở mới. Không thể xoá bản người nhận đã mở hoặc lưu. Trình duyệt mã hóa các trang bằng AES-GCM. Khóa nằm trong phần sau dấu # của link. Máy chủ từ chối link hết hạn và dọn dữ liệu mã hóa hết hạn ở lần tạo link tiếp theo.

## Thuốc định kỳ

Trong Cài đặt, quản trị viên nhập tên, liều mỗi lần, các giờ cách nhau bằng dấu phẩy và ngày áp dụng. Bỏ trống ngày kết thúc để lặp hằng ngày. Giờ thuốc dùng múi giờ Việt Nam. Để ngừng, chọn Sửa rồi bỏ chọn Dùng theo lịch. Khi đã có nhật ký trong ngày, phiên bản mới bắt đầu sớm nhất từ hôm sau. Lịch áp dụng theo thứ tự ngày tăng dần.

Trong Tổng quan, chọn Đã uống để ghi giờ hiện tại, hoặc Giờ… để nhập bù hoặc bỏ liều kèm lý do. Xác nhận cả cữ chỉ dành cho các thuốc chưa xác nhận ở giờ đó. Nhật ký lưu cả lần sửa và hủy. Lịch không tự xác nhận và không cộng nước pha thuốc. Ghi nước pha một lần trong phần nhập dịch. Thuốc đã ghi trong bữa ăn vẫn ở nhật ký cũ.

Flow nhắc vào giờ dự kiến và sau 15, 30 phút nếu chưa xác nhận. Trên iPhone từ iOS 16.4, mở Flow trong Safari, chọn Chia sẻ → Thêm vào MH chính, mở từ biểu tượng mới, đăng nhập tài khoản quản trị, vào Cài đặt → Thuốc định kỳ → Bật thông báo trên máy này. Nút gửi thử kiểm tra hiển thị cục bộ. Chế độ Tập trung và kết nối mạng có thể ảnh hưởng đến việc nhận thông báo. Kiểm tra lịch trước khi dùng thuốc. Trên Chrome, cho phép thông báo và bật nhắc nền trên từng máy. Nếu từng bật nhắc khi mở Flow, chọn **Bật nhắc nền khi đóng tab**. Chrome và hệ điều hành cần cho phép chạy nền. Mở **Thiết bị và lịch sử gửi** để kiểm tra thiết bị của tài khoản và tối đa 100 kết quả gửi trong 30 ngày. Mã 2xx xác nhận dịch vụ tiếp nhận yêu cầu. Các trình duyệt khác có thể chỉ nhắc khi Flow đang chạy.

Khi thiết lập Supabase mới, triển khai Edge Function flow-reminder với xác thực bằng vé dùng một lần trong hàm, sau đó áp dụng iphone_push.sql, iphone_schedule.sql và meal_push.sql trong thư mục supabase. Không chạy lại trên dự án đã cấu hình. Bộ lập lịch sử dụng giờ Việt Nam. Thông báo hiển thị loại lịch, không ghi tên thuốc. Nhắc ăn mặc định tắt, có thể bật theo từng iPhone trong Thuốc định kỳ. Tắt thông báo trong Flow để hủy đăng ký. Giữ nguyên bảng flow_medication khi quay lại bản cũ.

### Combo thuốc
Chọn Thuốc lẻ hoặc Tạo combo trong Cài đặt → Thuốc định kỳ. Chọn nhóm, tên, hàm lượng rồi điền liều hoặc chọn liều từng ghi. Với combo, đặt tên và thêm từng thuốc trước khi lưu giờ chung. Sao chép tạo lịch mới, cần đặt tên và giờ. Khi ngừng cả combo, bỏ chọn Dùng theo lịch. Bỏ một thuốc trong combo giữ lại lịch sử của thuốc đó.

Mỗi thuốc vẫn có xác nhận riêng. Nút xác nhận combo chỉ ghi những thuốc còn chờ trong cùng combo và giờ đó. Khi triển khai, áp dụng migration medication_combos trước bản web. Nếu rollback, giữ nguyên các cột mới và tránh sửa combo bằng phiên bản cũ.

### Xóa lịch và tên dịch truyền
Trong Cài đặt → Thuốc định kỳ, quản trị viên chọn thùng rác rồi kiểm tra tên và ngày ngừng. Thao tác áp dụng cho toàn bộ thẻ lịch. Flow lưu phiên bản ngừng có hiệu lực sớm nhất hôm nay, từ ngày mai nếu hôm nay đã ghi nhận, và không sớm hơn ngày bắt đầu phiên bản mới nhất. Lịch sử vẫn giữ nguyên.

Danh mục dùng tên chung. Đối chiếu nhãn chai với Long Châu cho [Natri Clorid 0,9% Kabi 100 ml](https://nhathuoclongchau.com.vn/thuoc/natri-clorid-09-kabi-100ml-37170.html), [500 ml](https://nhathuoclongchau.com.vn/thuoc/natri-clorid-09-kabi-500ml-36101.html) và [Ringer Lactate Fresenius Kabi 500 ml](https://nhathuoclongchau.com.vn/thuoc/ringerlactate-bidiphar-500ml-16915.html). Các tên viết tắt cũ được giữ trên bản ghi gốc. Không suy ra nồng độ hay thành phần chỉ từ tên hãng.

### Ghi nhận thuốc uống trước giờ hẹn
Mở cữ hôm nay và chọn Đã uống cho thuốc hoặc nhóm thuốc thực tế đã dùng. Nếu giờ thực tế sớm hơn giờ hẹn, kiểm tra danh sách và số phút chênh lệch trước khi xác nhận. Giờ… cho phép nhập bù. Cữ đã ghi không nhắc lại trừ khi hủy xác nhận. Chức năng này chỉ ghi nhật ký, không thay đổi lịch hoặc chỉ định dùng thuốc. Không áp dụng cho truyền dịch.

### Dẫn lưu dưới gan khi lỡ giờ đổ

Ghi giờ đổ và số ml thực đo. Chọn **Chờ phân bổ** để lưu riêng, chưa cộng vào cân bằng. Trong Tổng quan, mở **Phân bổ** để chọn ngày hoặc **Ước tính theo giờ**. Kiểm tra thời điểm đổ hết lần trước. Flow giả định tốc độ đều và chia theo thời gian trong từng ngày 06:00–06:00. Nếu chưa rõ giờ bắt đầu, có thể giữ trạng thái chờ. Lần đổ tiếp theo ghi riêng lượng mới. Chỉnh sửa hoặc xóa sẽ áp dụng cho cả lần đo gốc.

Thông báo có thể hiện tên thuốc và liều ngay trong tiêu đề trên màn hình khóa. Mở lại Flow để thiết bị cập nhật. Nút thử dùng lịch trong ngày và không ghi nhận đã uống.

### Ghi nhận truyền sớm và đường huyết

Trong Tổng quan, mở **Xác nhận truyền sớm** trên dòng lịch truyền hôm nay. Với nhiều chai, chọn đúng chai đã bắt đầu theo y lệnh và kiểm tra giờ trước khi xác nhận. Giờ hẹn vẫn giữ nguyên. Lượng dự kiến được thay bằng số thực truyền khi liên kết bản ghi trong **Truyền → Lịch truyền trong ngày**.

Sau khi áp dụng migration flow_glucose, chọn **Ghi nhận → Đường huyết** hoặc **+ Đo** cạnh đường huyết trên Tổng quan. Chọn đúng đơn vị trên máy đo. Flow lưu giá trị gốc và đơn vị, không quy đổi hay tự suy ra ngưỡng điều trị. Số đo có trong báo cáo ngày và khoảng ngày, kể cả PDF chia sẻ. Quản trị viên sửa và xóa, thành viên được xem.
