<div align="center">

<img src="docs/assets/pwa/icon-512.png" alt="Tàn Nguyệt" width="128">

# ☾ TÀN NGUYỆT ☾
### The Shattermoon Reach

**Game nhập vai thu phục quái vật dark-fantasy, chơi ngay trên trình duyệt.**

`Máy tính` · `Điện thoại (dọc và ngang)` · `Chơi offline` · `Giao diện tiếng Việt`

### [▶ CHƠI NGAY TẠI ĐÂY](https://wuannhoangg.github.io/the-shattermoon-reach-rpg-game/)
`https://wuannhoangg.github.io/the-shattermoon-reach-rpg-game/`

</div>

---

> *Ba trăm năm trước, mặt trăng vỡ và thế giới chìm trong đêm không dứt.*
> *Bạn là người được triệu hồi từ một thế giới khác, mang trong mình năng lực lập **Khế Hồn** với cả những sinh linh đã mất trái tim.*

## Chơi ngay

Mở **https://wuannhoangg.github.io/the-shattermoon-reach-rpg-game/** bằng Chrome, Edge, Firefox hoặc Safari. Không cần cài đặt, không cần tài khoản.

| Thiết bị | Cách chơi |
|---|---|
| **Máy tính** | Chuột hoặc bàn phím. Nhấn vào mặt đất để di chuyển, `E` để tương tác. |
| **Điện thoại** | Giao diện riêng cho điện thoại, tự vừa mọi kích cỡ màn hình, cả dọc lẫn ngang. Chạm để đi, nút tương tác nằm gọn dưới ngón cái. |
| **iPhone / iPad** | Mở bằng Safari, bấm **Chia sẻ**, chọn **Thêm vào Màn hình chính**. Game chạy toàn màn hình như một ứng dụng. Hãy luôn mở từ biểu tượng này để tiến trình lưu cùng một chỗ. |

Phần đã từng tải vẫn chơi được khi không có mạng.

## Điểm nổi bật

- **200 loài quái, 40 chủng tộc, 10 vùng đất, 10 Bá Chủ** trải trên một thế giới dưới trăng vỡ.
- **Thu phục và tiến hóa**: lập Khế Hồn, tiến hóa, săn biến thể hiếm. Cả đội hình cùng ra đòn trong mỗi lượt.
- **Ba cuốn bách khoa**: Bách Quái Lục, Vạn Tộc Chí, Bảo Vật Chí.
- **Tiện khám phá**: tự tìm đường, khu săn quái có chỉ dẫn, chế độ tự tìm quái.
- **Không khí u tối**: âm nhạc theo từng cảnh, bốn mức độ khó, câu chuyện kể bằng tiếng Việt.

## Phím tắt (máy tính)

| Phím | Chức năng | Phím | Chức năng |
|---|---|---|---|
| `E` | Tương tác | `P` | Đội hình |
| `J` | Hành trình | `C` | Nhân vật |
| `B` | Bách Quái Lục | `I` | Hành trang |
| `R` | Vạn Tộc Chí | `M` | Địa đồ |

## Cấu trúc dự án

```
docs/            Toàn bộ game (trang tĩnh, không cần bước build)
├─ index.html    Trang chính
├─ css/          Giao diện máy tính; phone*.css là giao diện điện thoại riêng
├─ js/v4/        Mã game
├─ assets/       Hình ảnh, âm nhạc, sprite
└─ data/         Dữ liệu quái, chủng tộc, nhiệm vụ
tools/ui-test/   Bộ kiểm thử giao diện bằng Playwright
```

Chạy thử tại máy: `python -m http.server 8100 --directory docs`, rồi mở `http://localhost:8100/`.

Kiểm thử giao diện (cần `pip install playwright`): `python tools/ui-test/run.py --profile all`. Xem `tools/ui-test/README.md`.

## Ghi công

Danh sách tài nguyên bên ngoài và giấy phép nằm trong [`docs/CREDITS.txt`](docs/CREDITS.txt).
Dự án phi thương mại.
