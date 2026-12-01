# aff-video-studio

Edit clip quay thô sản phẩm thành video affiliate TikTok. Claude (app desktop) viết kịch bản và chọn cảnh,
code lo giọng đọc, cắt ghép, hiệu ứng, âm thanh.

- Quy trình và luật nội dung: `.claude/skills/aff-video/SKILL.md` (đọc trước khi làm).
- Định dạng kịch bản: `playbook/script-format.md`.
- Phong cách: `styles/*.json`. Code: `tools/` (`make.py` là lệnh duy nhất).
- Chạy lệnh từ thư mục gốc repo. Windows, Python 3.11+, ffmpeg có libass.
- Thư mục `dau-vao/`, `work/`, `dau-ra/` là dữ liệu, không đưa vào git.
