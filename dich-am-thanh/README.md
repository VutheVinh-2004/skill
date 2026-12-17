# Dịch âm thanh cho Codex

Dùng `$dich-am-thanh` để tạo MP3 tiếng Việt đồng bộ với bài giảng. Codex biên dịch lời thoại, Whisper nhận dạng âm thanh, VieNeu tạo giọng Hải Đăng và FFmpeg căn thời lượng. Phần dịch sử dụng hạn mức Codex. Không cần khóa API chuyển văn bản thành giọng nói.

## Cài trên Windows với Python 3.12 và Git

Trong Codex, yêu cầu cài skill từ https://github.com/VutheVinh-2004/skill/tree/main/dich-am-thanh và thiết lập môi trường theo hướng dẫn bên dưới. Hoặc tự chạy PowerShell khi chưa có thư mục đích.

```powershell
$repo = Join-Path $env:TEMP ([guid]::NewGuid().ToString())
git clone --depth 1 https://github.com/VutheVinh-2004/skill.git $repo
$dest = "$HOME/.codex/skills/dich-am-thanh"
if (Test-Path $dest) { throw "Thư mục skill đã tồn tại" }
New-Item -ItemType Directory -Force "$HOME/.codex/skills" | Out-Null
Copy-Item "$repo/dich-am-thanh" $dest -Recurse
```

## Thiết lập môi trường một lần

```powershell
$dest = "$HOME/.codex/skills/dich-am-thanh"
$py = "$HOME/.cache/dich-am-thanh/venv/Scripts/python.exe"
py -3.12 -m venv "$HOME/.cache/dich-am-thanh/venv"
& $py -m pip install -r "$dest/requirements.txt"
& $py "$dest/scripts/prepare.py" --asr
& $py "$dest/scripts/prepare.py" --asr --check
```

Cần mạng để tải thư viện và mô hình từ Hugging Face lần đầu. Có thể bỏ `--asr` ở cả hai lệnh nếu chỉ dùng phụ đề. Nếu đã có vnmodel và vncodec, đặt DUB_HOME trỏ đến thư mục cha. DUB_WHISPER có thể trỏ đến thư mục mô hình Whisper cục bộ. Không đưa mô hình, dữ liệu cá nhân hoặc cache lên GitHub.

## Sử dụng

Mở cuộc trò chuyện Codex mới và đính kèm tệp, ví dụ:

```text
$dich-am-thanh dịch đoạn 17:48 đến 20:32 của video đính kèm, giữ nhịp gốc và xuất MP3.
```

Có thể dùng SRT, VTT hoặc TXT có mốc thời gian. Với link YouTube không đọc được phụ đề, cần cung cấp tệp nguồn. Script không tải video và không tự dịch nếu chạy độc lập. Chi tiết định dạng lời Việt nằm trong [SKILL.md](SKILL.md). Khi bị gián đoạn, chạy lại cùng thư mục làm việc để tận dụng các câu đã tổng hợp.
