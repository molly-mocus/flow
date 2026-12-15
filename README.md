# Flow

Nhật ký chăm sóc trên trình duyệt. Vercel phục vụ trang tĩnh, Supabase cung cấp Auth, REST và Realtime.

## Phát triển

Chạy `python3 -m http.server 8000` rồi mở http://localhost:8000. Local và preview hiển thị màn hình đăng nhập ngoại tuyến. Chỉ hai origin HTTPS trong index.html được kết nối production. Khi thêm tên miền cần kiểm tra cả danh sách redirect của Supabase Auth.

Cài Python, Chrome hoặc Chromium và `python3 -m pip install playwright==1.56.0`. Chạy `python3 scripts/test.py`. Các bài kiểm thử chặn request mạng và dùng dữ liệu giả. Publishable key dành cho trình duyệt, mọi quyền dữ liệu phải được kiểm soát bằng RLS. Không đưa file xuất, phiên đăng nhập hay service role key vào Git.

## Phát hành

1. Làm việc trên nhánh riêng và mở PR. Chỉ hợp nhất khi job `check` thành công và đã xem diff. Kiểm tra thay đổi schema tương thích với cả phiên bản trước, sao lưu và thử phục hồi trên môi trường tách biệt trước mọi migration. JSON nhật ký không thay thế backup database.
2. Từ main sạch đã qua CI, tạo tag mới bằng `git tag -a vX.Y.Z -m "Release vX.Y.Z"` và `git push origin vX.Y.Z`. Không di chuyển tag. CI kiểm thử mỗi push và PR, giữ artifact theo SHA trong 30 ngày.
3. Chờ CI của tag thành công. Trên máy đã đăng nhập GitHub CLI và Vercel CLI, chạy `scripts/stage.sh vX.Y.Z`. Script kiểm tra tag trùng HEAD main, tải ba file tĩnh theo SHA qua GitHub API, so sánh từng byte với commit Git đã kiểm thử, in SHA-256 và chỉ đưa index.html, rx-worker.js cùng vercel.json lên preview. Không cấp token production cho CI. Có thể dùng Vercel connector để tải đúng ba file từ commit đã kiểm tra và đối chiếu hash. Git auto-deploy bị tắt trong vercel.json.
4. Kiểm tra URL preview, hash ba file, header và trạng thái READY. Preview ngắt dữ liệu thật. Với thay đổi nghiệp vụ, kiểm thử thêm trên Supabase thử nghiệm có dữ liệu giả, bao gồm Google OAuth, quyền admin/viewer, ghi sửa xóa, đồng bộ hai phiên và báo cáo. Dừng nếu chưa đạt.
5. Ghi lại ID deployment production hiện tại. Trong Vercel mở đúng dự án và chọn Promote to Production trên deployment đã kiểm tra. Không build lại. Kiểm tra cả hai tên miền, đăng nhập, đọc nhật ký và log. Ghi tag, commit, deployment cũ và mới vào nhật ký phát hành riêng.
6. Khi có lỗi, dùng Instant Rollback về deployment đã ghi, kiểm tra lại alias và đăng nhập. Rollback ứng dụng không hoàn tác database. Không phục hồi đè dữ liệu mới. Nếu cần sửa schema, áp dụng migration bù đã được kiểm thử.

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

Khi Flow mở và đồng bộ, ứng dụng nhắc vào giờ dự kiến, sau 15 và 30 phút nếu chưa xác nhận. Có thể bật thông báo theo thiết bị. Khi trình duyệt ngủ hoặc đóng, thông báo có thể trễ hoặc không xuất hiện. Kiểm tra thực tế trước khi cho uống thêm.

Migration flow_medication thêm bảng riêng với RLS và nhật ký chỉ ghi nối tiếp. Có thể quay lại bản web trước và giữ nguyên bảng. Đóng gói cả rx-worker.js cùng index.html và vercel.json. Worker chỉ xử lý thao tác chạm thông báo.

### Combo thuốc
Chọn Thuốc lẻ hoặc Tạo combo trong Cài đặt → Thuốc định kỳ. Chọn nhóm, tên, hàm lượng rồi điền liều hoặc chọn liều từng ghi. Với combo, đặt tên và thêm từng thuốc trước khi lưu giờ chung. Sao chép tạo lịch mới, cần đặt tên và giờ. Khi ngừng cả combo, bỏ chọn Dùng theo lịch. Bỏ một thuốc trong combo giữ lại lịch sử của thuốc đó.

Mỗi thuốc vẫn có xác nhận riêng. Nút xác nhận combo chỉ ghi những thuốc còn chờ trong cùng combo và giờ đó. Khi triển khai, áp dụng migration medication_combos trước bản web. Nếu rollback, giữ nguyên các cột mới và tránh sửa combo bằng phiên bản cũ.
