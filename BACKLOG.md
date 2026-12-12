# Các việc cần hoàn thiện

Đối chiếu mã nguồn với yêu cầu đã chia sẻ, 12/12/2026. Danh sách này không chứa hồ sơ người dùng.

## Chức năng được yêu cầu

- [ ] Bổ sung Lipovenoes 10% PLR vào nhóm Lipid trong ivCatalog, sizes, syncSize và tính dinh dưỡng. Quy cách 250 ml. Xác minh thông số theo nhãn trước phát hành. Kiểm thử truyền một phần, trừ hao hụt đúng một lần, không tính nước tráng vào năng lượng, giữ nguyên SMOFlipid và bản ghi cũ.
- [ ] Thẻ huyết áp và nhịp tim trên tổng quan. Ghi tâm thu, tâm trương, mạch, giờ thực tế chỉnh được, ghi chú trước/sau thuốc. Hai cữ mặc định 06h và 18h, đổi giờ trong cài đặt, hỗ trợ đo thêm. heartPreset hiện chỉ điền thuốc.
- [ ] Đồng bộ các lần đo với phân quyền, lịch sử chỉnh sửa, tiến độ 0–2 cữ, biểu đồ 7/14/30 ngày, báo cáo hôm trước và bản in. Chỉ cảnh báo theo ngưỡng được cấu hình. Không tính lần đo vào tổng dịch.
- [ ] Xác minh báo cáo hôm trước của preview cũ. Hiện có chọn ngày và kỳ 24 giờ, chưa xác nhận có đủ nội dung như preview.

## Phát hiện kỹ thuật riêng

- [ ] Bảo vệ main với check bắt buộc, kiểm tra quyền tích hợp GitHub và Vercel. Duy trì bước duyệt production riêng.
- [ ] Tạo môi trường Supabase thử nghiệm độc lập và diễn tập khôi phục. Preview hiện chỉ kiểm tra ngoại tuyến.
- [ ] Mở rộng backup/restore sang công thức, kế hoạch, chỉ số và cài đặt. Hiện backup chỉ xuất records kèm ảnh. Cần định dạng có phiên bản, kiểm tra trước nhập và báo lỗi từng dòng.
- [ ] Chặn ghi đè khi hai người cùng sửa. cloudWrite và cloudDelete hiện lọc theo id, thiếu kiểm tra phiên bản.
- [ ] Phân trang lịch sử quản trị. loadAdmin đang giới hạn 30 mục mỗi nguồn và chỉ hiển thị 30 sự kiện truy cập gần đây.
