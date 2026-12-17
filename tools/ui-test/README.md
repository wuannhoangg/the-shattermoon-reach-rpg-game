# Kiểm thử UI bằng Playwright

Chạy từ thư mục gốc project:

```powershell
python tools/ui-test/run.py --profile phone-portrait
python tools/ui-test/run.py --profile phone-portrait --size 390x844
python tools/ui-test/run.py --profile all --only modal-journal
```

Nếu `http://localhost:8100/` chưa mở, script tự chạy `python -m http.server 8100 --directory docs` trong lúc kiểm thử. Script không gọi dịch vụ ngoài và không cài thêm gói.

Ảnh nằm trong `out/<profile>/<size>/<state>.png`. Báo cáo tổng hợp là `out/report.md`; dữ liệu chi tiết, gồm `overflowX`, phần tử vượt viewport, target cảm ứng nhỏ, chữ nhỏ/cắt, chồng nút, `modal-overflow` và lỗi console/pageerror, nằm trong `out/report.json`.

`--only` nhận `title`, `world`, `battle` hoặc tên modal như `modal-journal`/`journal`. Mỗi state lỗi được ghi lại và lượt chạy tiếp tục với state kế tiếp.
