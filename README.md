# aff-video-studio

Biến **clip quay thô sản phẩm** (không cần tiếng) thành **video affiliate TikTok 9:16** có hook, giọng đọc,
phụ đề tô từ khoá, nhãn thương hiệu/giá/lượt bán, mũi tên giỏ hàng, zoom, flash, whoosh, nhạc nền tự nhỏ khi có giọng.

## Dùng hằng ngày
1. Bỏ clip vào `dau-vao/<Tên sản phẩm>/` (mỗi thư mục một sản phẩm, nhiều clip). Thêm `info.txt` nếu có giá, ưu đãi.
2. Mở Claude app desktop ở thư mục này, nói: **"làm video cho các clip mới"**.
3. Lấy video ở `dau-ra/<Tên sản phẩm>/`, kèm file `.txt` caption + hashtag.

## Cài lần đầu
```
pip install numpy scipy soundfile edge-tts
python tools/make.py setup
```
Cần ffmpeg (bản có libass) trong PATH.

## Lệnh
| Lệnh | Việc |
|---|---|
| `python tools/make.py scan` | clip nào chưa làm |
| `python tools/make.py new <clip>` | tạo dự án + ảnh lưới cảnh |
| `python tools/make.py render <work/SP/clip>` | dựng một video |
| `python tools/make.py render-all` | dựng mọi clip đã có kịch bản |

## Phong cách
`styles/chot-don.json` (mặc định). Thêm phong cách mới bằng cách chép file và đổi giá trị.

## Thủ pháp dựng
Xem `recipes/README.md`: crash-zoom, jump-cut, chụp liên thanh, đứng hình khoanh tròn, 7 kiểu chuyển cảnh,
phụ đề karaoke, bút dạ gạch chân, giá đập xuống, khung năng lượng cả video.
Chuyển thể từ video-shotcraft (Apache-2.0), viết lại cho video quay thật.

## Giọng đọc
- `clonevoice` (mặc định giọng **Quốc Bảo**): giọng trong thư viện app CloneVoice, chạy GPU trên máy
  (~10 s/câu, nạp model ~25 s). Đổi bằng `"voice": "<tên giọng>"` trong script.json.
  **Model OmniVoice là CC-BY-NC: chỉ dùng phi thương mại.** Video bán hàng affiliate là thương mại; muốn dùng
  lâu dài nên đổi sang model cho phép thương mại (ví dụ VoxCPM2, Apache-2.0, có tiếng Việt).
- `edge` (tạm): giọng Microsoft NamMinh/HoaiMy, cần mạng, đôi khi bị ngắt (tự thử lại 5 lần).
- `vieneu`: chạy trên máy. Cần `hf auth login` và bấm đồng ý ở huggingface.co/neuphonic/distill-neucodec
  và huggingface.co/neuphonic/neucodec-onnx-decoder-int8.

Nhạc và SFX trong `assets/` được tạo bằng code (`tools/sfx.py`), không dính bản quyền.
Muốn dùng nhạc khác: bỏ file `.wav` có giấy phép vào `assets/music/` và đổi `music.file` trong style.
