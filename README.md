# Flow

Ứng dụng web theo dõi dịch vào và ra, dinh dưỡng, thuốc và dẫn lưu.

## Chạy cục bộ

Chạy `python3 -m http.server 8000` rồi mở http://localhost:8000.
Ứng dụng dùng HTML, CSS và JavaScript trong `index.html`, không cần build.

## Dịch vụ

Vercel phục vụ trang tĩnh. Trình duyệt gọi trực tiếp Supabase Auth, REST và Realtime.
Cấu hình mặc định trỏ tới **production**. Thao tác sau đăng nhập có thể thay đổi dữ liệu thật.
Để thử nghiệm riêng, thay SB và PK trong index.html bằng URL và publishable key của dự án thử nghiệm có schema tương ứng. Cấu hình URL chuyển hướng đăng nhập trong Supabase Auth.

Chỉ dùng publishable key ở trình duyệt. Quyền truy cập dữ liệu do Supabase RLS kiểm soát.
Giữ nguyên tên bảng và khóa lưu trữ trên trình duyệt để tương thích với phiên bản trước.
Dữ liệu cục bộ và phiên đăng nhập gắn với từng tên miền.
