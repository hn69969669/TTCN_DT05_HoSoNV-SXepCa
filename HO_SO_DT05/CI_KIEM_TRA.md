# Kiểm tra tự động trên GitHub

Workflow [Django smoke](../.github/workflows/django-smoke.yml) chạy trên pull request và khi có commit lên `main`. Nó kiểm phụ thuộc Python, cấu hình Django, migration chưa được ghi, tạo schema thử nghiệm, trang đăng nhập và quyền xem cơ bản, lịch qua đêm, đổi giờ và lịch ngày lễ. CI dùng SQLite trong bộ nhớ, không đọc `.env`, không cần kết nối SQL Server, không gửi email và không dùng dữ liệu nhân sự.

Chạy tương đương từ gốc repo với Python 3.13:

```powershell
python -m pip install -r requirements-ci.txt
python -m pip check
python manage.py check --settings=config.settings_ci
python manage.py makemigrations --check --dry-run --settings=config.settings_ci
python manage.py test lichca.test_ci_smoke lichca.test_interface.CalendarDisplayTests lichca.test_integration.BranchClockDisplayTests lichca.test_expanded_compliance.FederalHolidayTests --settings=config.settings_ci --noinput
```

**Django smoke đạt không có nghĩa là đủ điều kiện phát hành.** Nó không xác nhận khóa `ScheduleGate` trên SQL Server, cạnh tranh giao dịch, triển khai HTTPS hoặc khôi phục backup. Trước khi phát hành, chạy bộ SQL Server riêng trên máy Windows thử nghiệm với tài khoản Windows được phép và không dùng dữ liệu thật:

```powershell
python scripts/run_release_sql_checks.py --server '.\SQLEXPRESS'
```

Thay tên ví dụ bằng instance SQL thử nghiệm trên chính máy đó. Lưu kết quả theo commit phát hành, tách khỏi trạng thái CI. Không nối workflow pull request với cơ sở dữ liệu, khóa hay thông tin vận hành thật.
