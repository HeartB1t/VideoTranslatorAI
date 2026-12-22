# 🎬 Video Translator AI

[Tiếng Anh](../../README.md) | [Tất cả bản dịch](README.md)

**Đọc trang này trong:** [Bahasa Indonesia](README.id.md) · [Čeština](README.cs.md) · [Dansk](README.da.md) · [Deutsch](README.de.md) · [Español](README.es.md) · [Français](README.fr.md) · [Italiano](README.it.md) · [Magyar](README.hu.md) · [Nederlands](README.nl.md) · [Norsk](README.no.md) · [Polski](README.pl.md) · [Português](README.pt.md) · [Română](README.ro.md) · [Suomi](README.fi.md) · [Svenska](README.sv.md) · [Tiếng Việt](README.vi.md) · [Türkçe](README.tr.md) · [Ελληνικά](README.el.md) · [Русский](README.ru.md) · [Українська](README.uk.md) · [العربية](README.ar.md) · [हिन्दी](README.hi.md) · [中文](README.zh.md) · [日本語](README.ja.md) · [한국어](README.ko.md)

[![tests](https://github.com/HeartB1t/VideoTranslatorAI/actions/workflows/tests.yml/badge.svg)](https://github.com/HeartB1t/VideoTranslatorAI/actions/workflows/tests.yml)

Công cụ lồng tiếng video được hỗ trợ bởi AI tự động phiên âm, dịch và lồng tiếng lại video sang 26 ngôn ngữ, với các tùy chọn xử lý cục bộ và không yêu cầu khóa API theo mặc định. Nhận dạng giọng nói Whisper chạy cục bộ; Edge-TTS, Google Translate và DeepL yêu cầu kết nối internet. Các tính năng tùy chọn (DeepL, nhận dạng người đang nói (ghi nhật ký)) có thể yêu cầu khóa API hoặc mã thông báo truy cập.

![Cửa sổ chính của Video Translator AI: trình phát video và các bảng dịch thuật](../../assets/screenshot.png)

> **v2.0** - gói mô-đun, bản dịch Ollama cục bộ, điều phối hồ sơ chất lượng, siêu dữ liệu Python có thể cài đặt và thử nghiệm tích hợp chọn tham gia với các mô hình thực. Xem [Bản phát hành GitHub](https://github.com/HeartB1t/VideoTranslatorAI/releases) và lịch sử cam kết để biết danh sách đầy đủ các thay đổi.

> **v2.1.0** - trình cài đặt Windows được củng cố (thời gian chạy Microsoft Visual C++, nhật ký cài đặt rõ ràng, tự cập nhật từ Bản phát hành GitHub), nhật ký gọn gàng hơn (một thanh tiến trình tiến dần cho mỗi lượt tải xuống), giải mã video bằng phần mềm trên các máy không có GPU và các nút điều khiển phát được nâng lên. Xem [Bản phát hành GitHub](https://github.com/HeartB1t/VideoTranslatorAI/releases).

## Nó hoạt động như thế nào

1. **Phiên âm** - [faster-Whisper](https://github.com/SYSTRAN/faster-whisper) phiên âm âm thanh (được tăng tốc GPU)
2. **Tách giọng/nhạc** - [Demucs](https://github.com/facebookresearch/demucs) tách giọng hát khỏi nhạc nền
3. **Dịch** - MarianMT (cục bộ, ngoại tuyến), Google Translate, DeepL Free hoặc **Ollama LLM** (Qwen3, bản dịch ngắn gọn nhận biết vị trí)
4. **nhận dạng người đang nói (ghi nhật ký)** *(tùy chọn)* - [pyannote-audio](https://github.com/pyannote/pyannote-audio) xác định ai đang nói trong mỗi phân đoạn
5. **lồng tiếng** - [Edge-TTS](https://github.com/rany2/edge-tts) (400+ giọng nói) hoặc [Coqui XTTS v2](https://github.com/coqui-ai/TTS) (nhân bản giọng nói, cho mỗi người nói trong cuộc trò chuyện)
6. **Trộn** - giọng lồng tiếng được trộn lại với nhạc nền gốc
7. **Chuẩn hóa** - âm thanh cuối cùng được chuẩn hóa thành -23 LUFS (chuẩn phát sóng EBU R128)
8. **Đồng bộ khẩu hình** *(tùy chọn)* - [Wav2Lip](https://github.com/Rudrabha/Wav2Lip) đồng bộ hóa chuyển động của miệng với âm thanh lồng tiếng

## Tính năng

- 🖥️ GUI theo chủ đề (Tkinter) - không cần dòng lệnh; Các chủ đề Graphite, Slate, Light và Neon, màu nhấn, kích thước văn bản và bảng cài đặt mà bạn có thể sắp xếp lại bằng cách kéo
- 🕹️ **Giao diện vui nhộn** - các kiểu dáng vui mắt trong phần cài đặt: Dex và Handheld gợi nhớ máy chơi game cầm tay (phông pixel, khung dày), CRT và CRT Amber gợi nhớ màn hình phốt pho thập niên 80, có độ cong và đường quét cả trên video
- 🔊 **Nghe trước khi chọn** - biểu tượng loa bên cạnh giọng đọc sẽ phát một câu mẫu bằng ngôn ngữ đích (Edge-TTS) hoặc mẫu miễn phí của một giọng ElevenLabs
- 🌍 **26 ngôn ngữ đích** với nhiều giọng nói cho mỗi ngôn ngữ
- 🌐 **Giao diện người dùng bằng 26 ngôn ngữ** - giao diện tự điều chỉnh theo ngôn ngữ của bạn
- 🎬 **Hỗ trợ YouTube và URL** - dán bất kỳ liên kết YouTube nào và dịch trực tiếp (được cung cấp bởi yt-dlp)
- ►️ **Trình phát video tích hợp** (libmpv/mpv) - điều khiển truyền tải được mã hóa màu, danh sách phát, âm thanh gốc A/B và âm thanh lồng tiếng, chuyển đổi phụ đề, ảnh chụp nhanh, toàn màn hình, mở thư mục
- ⏱️ **Dịch thời gian thực** - xem tệp cục bộ hoặc liên kết video theo yêu cầu với phụ đề đã dịch và thanh trượt độ trễ; bộ máy MarianMT / Google / DeepL / Ollama. Lồng tiếng dùng Edge-TTS hoặc, tùy chọn, giọng ElevenLabs qua một phiên mpv thứ hai; các câu chồng lên nhau sẽ chờ, tăng tốc hoặc nhỏ dần. Chưa hỗ trợ các buổi phát trực tiếp đang diễn ra.
- 🎵 Tách giọng/nhạc qua Demucs (giữ nhạc nền)
- 🔇 **Tắt tiếng âm thanh gốc**, khả dụng trước và trong khi dịch trực tiếp, tắt tiếng nhạc nền của video trong khi vẫn nghe được giọng đã dịch. Tắt nó đi để khôi phục âm thanh gốc; nó đặt lại khi phiên trực tiếp kết thúc.
- 🧠 **MarianMT** - bản dịch thần kinh ngoại tuyến, cục bộ hoàn toàn (Helsinki-NLP, không giới hạn tốc độ yêu cầu, không có khóa API)
- 🤖 **Bản dịch Ollama LLM** *(mới trong v2.0)* - LLM cục bộ (Qwen3, Llama, Mistral) tạo ra các bản dịch ngắn gọn theo vị trí để lồng tiếng tự nhiên, tự động phát hiện/cài đặt/bắt đầu/kéo mô hình trong lần sử dụng đầu tiên
- 🎙️ **Nhân bản giọng nói** - Coqui XTTS v2 nhân bản người nói bằng giọng của âm thanh gốc bằng ngôn ngữ đích (kiểu máy ~ 1,8 GB), với tốc độ thích ứng trên mỗi phân đoạn và thử lại nhiều hạt giống đối với ảo giác
- 👥 **nhận dạng người đang nói (ghi nhật ký)** - pyannote-audio 3.1 xác định nhiều người đang nói; XTTS nhân bản từng giọng nói riêng biệt
- 💋 **Lip Sync** - Wav2Lip GAN đồng bộ hóa chuyển động của miệng với âm thanh lồng tiếng (kiểu máy ~416 MB)
- 🔊 **Chuẩn hóa âm thanh** - tự động chuẩn hóa âm lượng -23 LUFS (EBU R128)
- ✏️ Trình chỉnh sửa phụ đề - xem xét và sửa phụ đề trước khi lồng tiếng
- 📦 Xử lý hàng loạt - dịch nhiều video hoặc URL cùng một lúc
- ⚡ Tăng tốc GPU thông qua CUDA (tự động quay trở lại CPU)
- 📄 Xuất phụ đề `.srt` tùy chọn
- 🔁 **DeepL Free** công cụ dịch thuật (tùy chọn - 500k ký tự/tháng, yêu cầu khóa API miễn phí)
- 🔧 **Tự động cài đặt** - các gói Python và ffmpeg bị thiếu sẽ được cài đặt tự động trong lần khởi chạy đầu tiên
- 🧮 **Mô hình cho máy này** - nhận diện CPU, RAM, GPU, VRAM và dung lượng đĩa trống, gợi ý mô hình nhận dạng giọng nói, dịch và giọng theo tốc độ, cân bằng hoặc chất lượng, tải và kiểm tra các mô hình Whisper rồi đo chúng trên chính video của bạn
- 🗣️ **Giọng ElevenLabs** *(tùy chọn, trực tuyến, trả phí)* - giọng đa ngôn ngữ tự nhiên cho lồng tiếng trực tiếp bằng khóa API của riêng bạn; nếu khóa hoặc hạn mức gặp lỗi, Edge-TTS sẽ tiếp quản
- 🧬 **Nhân bản giọng với Voicebox** *(tùy chọn)* - nhân bản giọng người nói qua một máy chủ [Voicebox](https://github.com/jamiepine/voicebox) cục bộ riêng; nếu nó không chạy, video dùng Edge-TTS

## Ngôn ngữ được hỗ trợ

Tiếng Ả Rập, Tiếng Trung, Tiếng Séc, Tiếng Đan Mạch, Tiếng Hà Lan, Tiếng Anh, Tiếng Phần Lan, Tiếng Pháp, Tiếng Đức, Tiếng Hy Lạp, Tiếng Hindi, Tiếng Hungary, Tiếng Indonesia, Tiếng Ý, Tiếng Nhật, Tiếng Hàn, Tiếng Na Uy, Tiếng Ba Lan, Tiếng Bồ Đào Nha, Tiếng Romania, Tiếng Nga, Tiếng Tây Ban Nha, Tiếng Thụy Điển, Tiếng Thổ Nhĩ Kỳ, Tiếng Ukraina, Tiếng Việt

## Danh mục giọng nói

Danh mục giọng nói Edge-TTS được xác định trong `LANGUAGES` gần đầu `video_translator_gui.py`. Từ điển đó là nguồn thông tin chính xác cho tên ngôn ngữ đích, nút radio giọng nói GUI và giọng nói dự phòng CLI khi `--voice` bị bỏ qua.

Ghi chú Claude/bảo trì dự án phản ánh vị trí này trong `CLAUDE.md` trong **Voice Catalog Source Of Truth**, để các tác nhân mã trong tương lai biết nơi cập nhật giọng nói và nơi README trỏ đến người dùng.

## Công cụ dịch thuật

| Động cơ | thiết lập | Giới hạn | chất lượng |
|--------|-------|--------|---------|
| **Google Translate** *(mặc định)* | không có | Quét không chính thức - có thể được điều chỉnh trên các video lớn | ★★★★ |
| **MarianMT** | Không có - tải xuống ~298 MB mỗi cặp ngôn ngữ trong lần sử dụng đầu tiên | Không có - hoàn toàn ngoại tuyến sau khi tải xuống | ★★★★ |
| **DeepL Free** | Khóa API miễn phí tại [deepl.com](https://www.deepl.com/pro-api) | 500k ký tự/tháng | ★★★★★ |
| **Ollama LLM** *(được khuyến nghị để lồng tiếng - tính năng mới trong v2.0)* | Tự động cài đặt trong lần sử dụng đầu tiên (~1 GB kiểu Ollama + 5 GB) | Không có - hoàn toàn cục bộ | ★★★★★ |

> **MarianMT** sử dụng các mô hình [Helsinki-NLP/opus-mt](https://huggingface.co/Helsinki-NLP), được lưu vào bộ nhớ đệm cục bộ sau lần tải xuống đầu tiên. Yêu cầu ngôn ngữ nguồn rõ ràng (tự động phát hiện không được hỗ trợ - chọn ngôn ngữ nguồn theo cách thủ công). Các gói Python bắt buộc (`sacremoses`, `sentencepiece`) được cài đặt tự động trong lựa chọn đầu tiên nếu bị thiếu.

> **Ollama LLM** *(mới ở phiên bản 2.0)* là công cụ được khuyên dùng để lồng tiếng vì nó tạo ra các bản dịch có tính đến khoảng thời gian mục tiêu. Trong đó MarianMT dịch theo nghĩa đen và tạo ra tiếng Ý / tiếng Tây Ban Nha / tiếng Pháp dài hơn tiếng Anh ~ 25% (buộc phải nén âm thanh có thể nghe được trên TTS), LLM được nhắc giữ từng phân đoạn ngắn gọn và tự nhiên để truyền đạt bằng giọng nói, đạt được tỷ lệ ký tự điển hình là 0,85-0,95 so với nguồn. Model mặc định là `qwen3:8b` (5,2 GB trên đĩa, ~6 GB VRAM); `qwen3:4b-instruct` (~3 GB) là tùy chọn nhẹ, `qwen3:14b` là tùy chọn chất lượng cao hơn. Đường dẫn tự động phát hiện tệp nhị phân Ollama, tự động cài đặt nó thông qua trình cài đặt chính thức trong lần sử dụng đầu tiên (với cửa sổ bật lên có sự đồng ý), khởi động trình nền và lấy mô hình đã chọn - không cần thiết lập thủ công. Tự động chuyển sang Google Translate nếu thiếu bất cứ thứ gì.

## Nhân bản giọng nói (XTTS v2)

Khi được bật, ứng dụng sẽ trích xuất giọng nói của người nói từ video gốc và sử dụng nó làm tham chiếu để sao chép giọng nói bằng ngôn ngữ đích.

- Ngôn ngữ được hỗ trợ: AR, ZH, CS, DE, EN, ES, FR, HI, HU, IT, JA, KO, NL, PL, PT, RU, TR (17/26)
- Đối với 9 ngôn ngữ còn lại, Edge-TTS được sử dụng tự động làm dự phòng
- Model (~1,8 GB) được tự động tải xuống trong lần sử dụng đầu tiên vào `~/.local/share/tts/`
- **Tham chiếu được lọc VAD** (v1.4): 10-15 giây giọng nói liên tục được chọn từ âm thanh gốc qua [silero-vad](https://github.com/snakers4/silero-vad) để có chất lượng sao chép giọng nói tốt hơn
- **Tốc độ tạo** có thể định cấu hình (`xtts_speed`, `1.25` mặc định): giá trị cao hơn giúp giảm hiện tượng nén âm thanh sau xử lý khi văn bản dịch dài hơn khe nguồn. Điều chỉnh qua `~/.config/videotranslatorai/config.json` hoặc CLI `--xtts-speed`
- Chạy trên CUDA hoặc CPU

## nhận dạng người đang nói (ghi nhật ký) (pyannote-audio)

Khi được bật, ứng dụng sẽ xác định ai đang nói trong từng phân đoạn. Kết hợp với Nhân bản giọng nói, giọng nói của mỗi người nói được sao chép riêng biệt - lý tưởng cho các cuộc phỏng vấn, podcast và video nhiều người.

- Yêu cầu [HuggingFace token](https://huggingface.co/settings/tokens) miễn phí (đăng ký một lần)
- **Mã thông báo được lưu trữ an toàn** (v1.4) thông qua khóa hệ điều hành: Windows Credential Manager, macOS Keychain, Linux Secret Service. Tự động di chuyển từ bộ lưu trữ JSON văn bản gốc trước đó
- Sau lần tải xuống đầu tiên, hoạt động hoàn toàn ngoại tuyến
- Model: `pyannote/speaker-diarization-3.1`

## Đồng bộ khẩu hình (Wav2Lip)

Khi được bật, ứng dụng sẽ áp dụng Wav2Lip GAN để đồng bộ hóa cử động miệng của đối tượng với âm thanh được lồng tiếng - người đó dường như nói ngôn ngữ đã dịch.

- Model (~416 MB) và repo được sao chép tự động trong lần sử dụng đầu tiên vào `~/.local/share/wav2lip/`
- Chạy trên CUDA (được khuyến nghị) hoặc CPU
- Tăng đáng kể thời gian xử lý
- Hoạt động hiệu quả nhất trên những video có một khuôn mặt duy nhất, rõ ràng

## Mô hình cho máy này

Cài đặt nâng cao > Mô hình > **Mô hình cho máy này** mở một cửa sổ đọc phần cứng (CPU, RAM, GPU và VRAM dùng được, dung lượng đĩa trống) mà không thay đổi gì và gợi ý một mô hình cho mỗi bước: nhận dạng giọng nói cho tệp và trực tiếp, dịch và giọng.

- Chọn **Tốc độ**, **Cân bằng** hoặc **Chất lượng**: mỗi gợi ý đều nêu lý do.
- Mọi tùy chọn khác vẫn chọn được và được đánh giá cho máy này: vừa, sát giới hạn, quá lớn, thiếu dung lượng hoặc dịch vụ trực tuyến.
- **Tải xuống** lấy mô hình Whisper còn thiếu, có tiến trình và nút Hủy, rồi kiểm tra từng tệp bằng mã kiểm tra của Hugging Face; không có gì được tải trước khi bạn nhấn.
- **Đo hiệu năng** đo mô hình đã chọn trên video đang mở (tải, câu đầu, tốc độ); âm thanh không bao giờ rời khỏi máy.
- **Áp dụng** đặt các mô hình; **Khôi phục lựa chọn trước** đưa lựa chọn trước đó trở lại. GPU NVIDIA được dùng qua CUDA; GPU AMD (ROCm) và Apple được hiển thị nhưng ở đó các mô hình giọng nói chạy trên CPU.

## Voicebox (nhân bản giọng qua máy chủ cục bộ)

[Voicebox](https://github.com/jamiepine/voicebox) (MIT) là một chương trình riêng để nhân bản giọng. Hãy tự cài và khởi động nó; ứng dụng này chỉ gọi API cục bộ của nó và không bao giờ cài đặt nó.

- Cài đặt nâng cao > Nhân bản giọng nói > **Voicebox**: đặt địa chỉ (mặc định `http://127.0.0.1:17493`), bộ máy (mặc định `chatterbox`) rồi nhấn **Kiểm tra**.
- Với mỗi video, một giọng tạm thời được nhân bản từ mẫu sạch của người nói (mỗi người nói một giọng khi phân biệt người nói) và bị xóa sau đó.
- Chỉ chấp nhận địa chỉ trên máy này, vì API của Voicebox không có xác thực.
- Nếu Voicebox không phản hồi hoặc không hỗ trợ ngôn ngữ đích, video được lồng tiếng bằng Edge-TTS.

## Trích xuất âm thanh

Trích xuất âm thanh từ một tệp cục bộ hoặc một URL thay vì dịch nó. Chọn một định dạng (MP3, M4A, Opus, OGG, FLAC hoặc WAV) và, với các định dạng có mất dữ liệu, một bitrate. Chế độ chỉ nhạc nền loại bỏ giọng nói bằng Demucs và chỉ giữ lại phần nhạc.

Từ dòng lệnh:

```bash
python video_translator_gui.py video.mp4 --extract-audio --audio-format mp3 --audio-bitrate 320
python video_translator_gui.py video.mp4 --extract-audio --instrumental --audio-format flac
```

Trong giao diện đồ họa, các điều khiển trích xuất âm thanh nằm trong thẻ Đầu vào: chọn định dạng và bitrate, bật tùy chọn chỉ nhạc nền để chỉ giữ lại phần nhạc, rồi nhấn Trích xuất.

## Yêu cầu

- Python 3.10+ (trình cài đặt Windows tự động cung cấp 3.11.9)
- Windows 10/11 (x64), Linux hoặc macOS
- **Khuyến nghị sử dụng GPU NVIDIA** - xem bảng GPU bên dưới
- Dung lượng đĩa trống 20 GB để cài đặt đầy đủ (PyTorch CUDA, Whisper big-v3, XTTS, Wav2Lip)

> **ffmpeg và tất cả các gói Python được cài đặt tự động** trong lần khởi chạy đầu tiên nếu thiếu. Không cần thiết lập thủ công.

**Phụ thuộc hệ thống tùy chọn** - `rubberband-cli` (Linux: `sudo apt install rubberband-cli`, macOS: `brew install rubberband`). Khi được cài đặt, nó được sử dụng để duy trì cao độ, kéo dài thời gian trong dải chất lượng do cấu hình kiểm soát (mặc định 1,15-1,50, tối đa 1,65 đối với nội dung cứng), loại bỏ hiệu ứng "chipmunk" còn sót lại trên các giọng XTTS nhân bản. Đường dẫn chạy không thay đổi nếu không có nó (tự động chuyển sang ffmpeg `atempo`). Cấu hình chất lượng hiện ưu tiên thử lại bản dịch ngắn hơn là tăng tốc âm thanh cực cao.

### hỗ trợ GPU

Quy trình sử dụng năm thành phần tăng tốc GPU (faster-whisper, Demucs, XTTS, Wav2Lip, pyannote). Phạm vi phủ sóng GPU không đồng nhất giữa các nhà cung cấp:

| GPU | Windows | Linux | Ghi chú |
|-----|---------|-------|-------|
| **NVIDIA** (RTX 20xx trở lên, trình điều khiển CUDA 12.4) | ✅ Tăng tốc tối đa | ✅ Tăng tốc tối đa | **Được khuyến nghị.** Tất cả 5 thành phần đều chạy trên GPU. |
| **AMD** (Radeon) | ⚠️ chưa đầy đủ (DirectML không hỗ trợ XTTS và faster-whisper) | ⚠️ một phần (ROCm hoạt động cho Demucs/XTTS/pyannote nhưng faster-whisper chỉ hỗ trợ CUDA) | Hoạt động nhưng phiên mã Whisper vẫn tồn tại trên CPU và chiếm ưu thế trong tổng thời gian. |
| **Intel Arc** | ⚠️ Hỗ trợ XPU PyTorch chưa hoàn thiện | ⚠️ giống nhau | Chưa được thử nghiệm. |
| **Không (chỉ CPU)** | ✅ hoạt động | ✅ hoạt động | Dự kiến **chậm hơn 10-20×** so với thời gian thực. Một clip dài 5 phút có thể mất hơn 50 phút chỉ để phiên âm bằng Whisper big-v3. |

**VRAM NVIDIA được đề xuất:**

| VRAM | Các card đồ họa phổ biến | Kinh nghiệm |
|------|---------------|-----------|
| 6 GB | GTX 1660, RTX 2060 | Dùng được, không thể chạy đồng thời XTTS + Wav2Lip |
| 8 GB | RTX 3060 Ti, 4060 | Đường dẫn đầy đủ, không có lợi nhuận |
| **12 GB++** | **RTX 3060 12GB, 4070, 4080** | **Khuyến nghị - thoải mái** |
| 24GB | RTX 3090, 4090 | Công suất dự phòng cho lô lớn |

## Cài đặt

### Windows

Từng bước một, không cần dòng lệnh. Đã được thử nghiệm trên một PC Windows 11 sạch.

1. **Tải xuống** dự án: nút **Code** màu xanh lá → **Download ZIP**, hoặc tệp zip mới nhất từ [Bản phát hành GitHub](https://github.com/HeartB1t/VideoTranslatorAI/releases). Giải nén vào bất kỳ thư mục nào, ví dụ như màn hình nền.
2. **Cài đặt**: nhấp chuột phải vào `setup_windows.bat` → **Chạy với tư cách quản trị viên** → nhấn `1` (Cài đặt). Nếu SmartScreen báo "Windows đã bảo vệ PC của bạn", nhấp vào **Thông tin khác** → **Vẫn chạy**: tập lệnh này là văn bản thuần túy, bạn có thể mở nó bằng Notepad.
3. **Chờ đợi**: trên một PC sạch với kết nối nhanh, quá trình này mất khoảng 15 phút và 8 GB dung lượng đĩa. Trình cài đặt tải xuống và thiết lập, theo thứ tự này:
   - Python 3.11 (toàn hệ thống) và thời gian chạy Microsoft Visual C++, nếu còn thiếu
   - các gói Python: PyTorch (bản CUDA 12.4 khi có GPU NVIDIA, nếu không thì bản CPU), faster-whisper, Demucs, coqui-tts, pyannote và ngăn xếp Wav2Lip
   - Git for Windows (cho Wav2Lip), ffmpeg và trình phát video tích hợp (libmpv trong `mpv-runtime`; tùy chọn, mọi thứ khác vẫn hoạt động nếu không có nó)
   - một **lối tắt trên màn hình nền** cho mọi tài khoản Windows trên PC và một thư mục trong **menu Bắt đầu** chứa ứng dụng cùng mục **Cập nhật Video Translator AI**
4. **Khởi động** ứng dụng từ lối tắt trên màn hình nền hoặc từ menu Bắt đầu. Không có GPU NVIDIA, ứng dụng vẫn chạy trên CPU, chỉ chậm hơn: hãy chọn một mô hình Whisper nhỏ.

> Mọi thứ được cài đặt trên toàn hệ thống trong `%ProgramFiles%\VideoTranslatorAI`, vì vậy mọi người dùng Windows trên máy đều thấy lối tắt sẵn sàng. Mỗi lần chạy `setup_windows.bat` sẽ ghi một nhật ký vào `%USERPROFILE%\VideoTranslatorAI-setup.log`: hãy đính kèm nó khi bạn báo cáo sự cố. Nếu trình cài đặt kết thúc với thông báo **CÀI ĐẶT KHÔNG HOÀN TẤT**, hãy chạy lại và chọn `[2] Repair / Update`. Không cần đến Công cụ xây dựng VS C++: nhánh `coqui-tts` được duy trì đi kèm các gói bánh xe đã biên dịch sẵn.

### Linux/macOS

```bash
# Cần Python 3.11 đến 3.13 (PyTorch chưa có gói cho 3.14): trên bản phân phối có python3 là 3.14, hãy dùng python3.13 trong các lệnh bên dưới
# Sao chép kho lưu trữ
git clone https://github.com/HeartB1t/VideoTranslatorAI.git
cd VideoTranslatorAI

# Tùy chọn: cài đặt trước NVIDIA CUDA 12.4 PyTorch đã được thử nghiệm
pip install --break-system-packages --index-url https://download.pytorch.org/whl/cu124 -r requirements/gpu-cu124.txt

# Tùy chọn: cài đặt sẵn tất cả các gói thời gian chạy Python thay vì để GUI
# cài đặt các gói bị thiếu trong lần chạy đầu tiên
pip install --break-system-packages -r requirements.txt

# Tùy chọn: trình phát video tích hợp (libmpv từ bản phân phối, python-mpv từ PyPI)
sudo apt install libmpv2        # Fedora: mpv-libs, Arch: mpv, openSUSE: libmpv2
pip install --break-system-packages -r requirements/player.txt

# Tùy chọn: cài đặt dự án dưới dạng gói Python có thể chỉnh sửa
pip install --break-system-packages --no-deps -e .

# Khởi chạy từ nguồn
python video_translator_gui.py

# Hoặc, sau khi cài đặt gói/có thể chỉnh sửa
videotranslatorai
videotranslatorai --preflight
```

> Để chạy từ mã nguồn, Python, Tkinter và pip phải được cài đặt sẵn. Tính năng tự động cài đặt các thư viện phụ thuộc hoạt động trong GUI; CLI thông báo các thư viện còn thiếu.

> Trong lần khởi chạy đầu tiên, GUI sẽ phát hiện mọi gói bị thiếu (faster-whisper, Demucs, Edge-TTS, v.v.) và tự động cài đặt chúng, truyền dữ liệu đầu ra tới cửa sổ nhật ký. ffmpeg cũng được cài đặt tự động thông qua `apt-get`/`dnf`/`pacman` (Linux) hoặc tải xuống từ GitHub (Windows). Nếu được khởi động bằng một Python mà PyTorch không hỗ trợ, ứng dụng tự khởi động lại bằng một Python được hỗ trợ tìm thấy trên máy.

> Tiêu đề hiển thị huy hiệu **Người chơi**. Khi thiếu libmpv hoặc python-mpv, khung bên trái sẽ cho biết nội dung còn thiếu và cung cấp **Cài đặt trình phát**: trên Linux, nó sử dụng trình quản lý gói thông qua pkexec (sau đó là `sudo -n`) và hiển thị lệnh thủ công khi cả hai đều không hoạt động; trên Windows nó hỏi trước khi tải xuống libmpv cho người dùng hiện tại (khoảng 32 MB).

### Hồ sơ yêu cầu

Giữ thư mục `requirements/` cùng với `requirements.txt` và `setup_windows.bat`. Các hồ sơ này cần thiết cho việc cài đặt và sửa chữa. Tệp `requirements.txt` ở thư mục gốc bao gồm mọi hồ sơ phục vụ chạy chương trình; `requirements/dev.txt` chỉ dành cho phát triển và kiểm thử.

| Tập tin | Mục đích |
|------|---------|
| `requirements.txt` | Cài đặt thời gian chạy đầy đủ, tương thích ngược. |
| `requirements/core.txt` | Các gói đường dẫn mặc định được GUI/CLI sử dụng. |
| `requirements/optional.txt` | XTTS, mã thông báo MarianMT, nhật ký, VAD, móc khóa. |
| `requirements/wav2lip.txt` | Thời gian chạy Wav2Lip và ngăn xếp nhận diện khuôn mặt (`new-basicsr`, `facexlib`, `dlib`). |
| `requirements/gpu-cu124.txt` | Ngăn xếp PyTorch đã được thử nghiệm với bánh xe NVIDIA CUDA 12.4. |
| `requirements/player.txt` | Trình phát video tích hợp: python-mpv (cần libmpv từ hệ thống hoặc từ trình cài đặt Windows). |
| `requirements/dev.txt` | Các phần phụ thuộc nhẹ được CI/kiểm thử đơn vị sử dụng. |

## Cập nhật

### Windows

Menu Bắt đầu → **Video Translator AI** → **Cập nhật Video Translator AI** (yêu cầu quyền quản trị viên), hoặc chạy `setup_windows.bat` với quyền quản trị viên và chọn `[2] Repair / Update`. Trình cài đặt kiểm tra [Bản phát hành GitHub](https://github.com/HeartB1t/VideoTranslatorAI/releases): khi có phiên bản mới hơn, nó tải xuống bản phát hành, xác minh tổng kiểm tra SHA256 và cài đặt; nếu không, nó sửa chữa các tệp hiện tại. Cài đặt, khóa đã lưu, mô hình đã tải xuống và video đã dịch của bạn vẫn được giữ nguyên. Nếu không có kết nối internet, việc cập nhật sẽ bị bỏ qua và quá trình sửa chữa vẫn tiếp tục.

### Linux/macOS

```bash
cd VideoTranslatorAI
git pull
pip install --break-system-packages -r requirements.txt
```

## Gỡ cài đặt

### Windows

Chạy `setup_windows.bat` (nhấp chuột phải → **Chạy với tư cách quản trị viên**) và chọn `[3] Uninstall` từ menu. Ba chế độ phụ gỡ cài đặt được cung cấp:

| Chế độ | Yêu cầu quản trị viên | Phạm vi |
|------|----------------|-------|
| **[1] Gỡ cài đặt hoàn toàn - một cú nhấp chuột** | ✅ | Xóa thư mục ứng dụng, lối tắt trên màn hình nền và các mục trong menu Bắt đầu, ffmpeg khỏi máy PATH, bộ đệm mô hình HF của mọi người dùng (Whisper/XTTS) và cấu hình (`HF token`) cũng như tất cả các gói Python AI được trình cài đặt cài đặt. Cuối cùng, nó cũng hỏi (chọn tham gia) xem có nên gỡ cài đặt âm thầm **Python 3.11** và **Git for Windows** thông qua chuỗi gỡ cài đặt yên tĩnh đăng ký của họ hay không. Khi gỡ Python 3.11, các gói mà pip đã cài cho nó vào thư mục của người dùng hiện tại (`%APPDATA%\Python\Python311`) cũng bị xóa, trừ khi vẫn còn một bản Python 3.11 khác được cài đặt. |
| **[2] Chỉ người dùng hiện tại** | ❌ | Chỉ xóa cấu hình VTAI, bộ đệm HF/XTTS của người dùng đang chạy và cài đặt cũ cho mỗi người dùng. **Giữ nguyên cài đặt trên toàn hệ thống** để các tài khoản Windows khác trên PC có thể tiếp tục sử dụng ứng dụng. |
| **[3] Tùy chỉnh - chi tiết** | ✅ cho các mục hệ thống, ❌ cho các mục người dùng | Lời nhắc Y/N cho từng danh mục: thư mục ứng dụng, lối tắt, PATH của máy, số lượt cài đặt cũ của mỗi người dùng, cấu hình/bộ nhớ đệm của mỗi người dùng, sau đó nhóm các gói Python (TTS, ngăn xếp PyTorch, Whisper+ctranslate2, Demucs, Wav2Lip deps, pyannote, các tiện ích đường ống) và cuối cùng là Python 3.11 và Git tùy chọn. |

Mọi chế độ cũng xóa những gì chương trình lưu cho người dùng: cấu hình và nhật ký hằng ngày (`%APPDATA%\VideoTranslatorAI`), dữ liệu chương trình gồm runtime của trình phát, JavaScript và Wav2Lip (`%LOCALAPPDATA%\VideoTranslatorAI`), tệp tạm của chế độ thời gian thực (`%TEMP%\VideoTranslatorAI`), các mô hình MarianMT và các khóa đã lưu (token HF, ElevenLabs) trong Trình quản lý thông tin xác thực của Windows. Khóa được lưu theo từng tài khoản Windows: mỗi tài khoản tự xóa khóa của mình bằng `[2]`.

**Không bao giờ bị xóa tự động:** Công cụ xây dựng Visual Studio C++ (nếu có từ các lần chạy cũ hơn) và thời gian chạy Microsoft Visual C++, được các chương trình khác dùng chung. Sử dụng *Ứng dụng và tính năng* trong Cài đặt Windows để xóa chúng theo cách thủ công nếu muốn. Nhật ký cài đặt `%USERPROFILE%\VideoTranslatorAI-setup.log` được giữ lại một cách có chủ đích.

### Linux/macOS

Không có trình gỡ cài đặt chuyên dụng - xóa thủ công:

```bash
# Các gói Python được cài đặt bởi trình cài đặt tự động của GUI
pip uninstall -y faster-whisper demucs soundfile edge-tts deep-translator pydub \
    yt-dlp pyloudnorm sentencepiece sacremoses pyannote.audio torchcodec \
    coqui-tts transformers torch torchaudio torchvision new-basicsr basicsr facexlib dlib ctranslate2 mpv

# Dữ liệu người dùng và bộ đệm mô hình
rm -rf ~/.cache/huggingface/hub/models--*whisper*
rm -rf ~/.cache/huggingface/hub/models--*XTTS* ~/.cache/huggingface/hub/models--*coqui*
rm -rf ~/.cache/huggingface/hub/models--*pyannote*
rm -rf ~/.local/share/tts ~/.local/share/wav2lip ~/.cache/wav2lip
rm -rf ~/.config/videotranslatorai          # config (chủ đề, thứ tự bảng điều khiển, cài đặt)
rm -rf ~/.local/share/fonts/VideoTranslatorAI   # phông chữ của giao diện vui nhộn
rm -rf ~/.cache/huggingface/hub/models--Helsinki-NLP--opus-mt*   # mô hình dịch MarianMT
rm -rf ~/.local/share/VideoTranslatorAI                          # dữ liệu chương trình (runtime JavaScript cho yt-dlp)
rm -rf "${TMPDIR:-/tmp}/VideoTranslatorAI"                       # tệp tạm của thời gian thực
# khóa đã lưu (token HF, ElevenLabs)
python3 -c "import keyring; [keyring.delete_password('VideoTranslatorAI', u) for u in ('hf_token', 'elevenlabs_api_key') if keyring.get_password('VideoTranslatorAI', u)]"
rm -f  ~/.videotranslatorai_config.json     # cấu hình cũ của phiên bản <= 1.9, nếu có
```

## Cách sử dụng

### Chẩn đoán

```bash
python video_translator_gui.py --preflight
python video_translator_gui.py --preflight --preflight-lipsync
python video_translator_gui.py --preflight --preflight-player
python -m videotranslator --preflight
```

Chạy chẩn đoán môi trường cục bộ mà không cần bắt đầu dịch hoặc cài đặt bất cứ thứ gì. `--preflight-lipsync` xử lý các gói khuôn mặt Wav2Lip theo yêu cầu, điều này rất hữu ích trước khi bật **Lip Sync**. GUI hiển thị kiểm tra cơ sở tương tự từ nút **Chẩn đoán** của bảng nhật ký. `--preflight-player` xử lý trình phát video tích hợp (python-mpv và libmpv có thể tải) theo yêu cầu. `python -m videotranslator.libmpv_runtime check` chỉ thăm dò libmpv (thoát 0 sẵn sàng, 2 không khả dụng).

**Tệp nhật ký:** mọi thứ bảng nhật ký hiển thị (mỗi lần nhấp và lựa chọn, kết quả, các bước xử lý, lỗi kèm chi tiết) cũng được lưu vào `logs/videotranslator.log` cạnh tệp cấu hình: `~/.config/videotranslatorai/logs/` trên Linux, `%APPDATA%\VideoTranslatorAI\logs\` trên Windows. Mỗi ngày một tệp, giữ 7 ngày gần nhất; nút **Chẩn đoán** hiển thị đường dẫn. Hãy đính kèm khi báo lỗi. Khóa API và văn bản nhập vào các ô không bao giờ được ghi lại. Mỗi dòng cho biết thời gian, mức độ (thông tin, cảnh báo, lỗi, theo ngôn ngữ giao diện, cảnh báo và lỗi được tô màu trong bảng) và khu vực, ví dụ [ui] cho các lần nhấp, [job] cho bản dịch, [live] cho thời gian thực; mỗi lần khởi động sẽ ghi một phần đầu gồm phiên bản, hệ thống, GPU và cài đặt.

### GUI

```bash
python video_translator_gui.py
```

**Bố cục:** cài đặt dịch hàng loạt nằm trong cột bên phải, dưới dạng một nhóm các bảng cài đặt: **Đầu vào**, **Dịch**, **Hồ sơ quy trình công việc**, **Bắt đầu** và các phần nâng cao có thể thu gọn (kiểu máy, công cụ dịch thuật, âm thanh, nhân bản giọng nói, đồng bộ khẩu hình, nhật ký hóa, tùy chọn, từ nóng). Khu vực lớn bên trái là **trình phát video tích hợp** (truyền tải, danh sách phát, âm thanh gốc A/B và lồng tiếng, phụ đề, ảnh chụp nhanh, toàn màn hình), với thanh **bản dịch thời gian thực** bên dưới. Kéo thẻ theo tiêu đề hoặc bằng tay cầm **≡** để di chuyển thẻ lên hoặc xuống cột; đơn hàng được lưu (`ui_panel_order`) và được khôi phục ở lần bắt đầu tiếp theo. Bảng nhật ký ở phía dưới có thể được ẩn bằng **Ẩn nhật ký**. Khi bắt đầu, cửa sổ sẽ mở ở giữa màn hình hiện tại (màn hình bên dưới con trỏ) và được phóng to, do đó, cửa sổ này hoạt động tốt trên thiết lập nhiều màn hình.

**Điều khiển trình phát video video:** các biểu tượng sử dụng màu sắc chức năng nhất quán trong mọi chủ đề, độc lập với màu nhấn đã chọn:

| Kiểm soát | Màu sắc |
|---------|--------|
| Phát video | màu xanh lá cây |
| Tạm dừng (thay thế Chơi trong khi chơi) | Hổ phách |
| Dừng phát lại | Màu đỏ san hô |
| Trước / lùi 10 giây / tiến 10 giây / tiếp theo | Màu xanh |
| Ảnh chụp nhanh | màu tím |
| Mở thư mục | Vàng |

Di chuột sẽ thêm nền có tông màu tinh tế. Các điều khiển không khả dụng là trung tính; điều hướng danh sách phát vẫn có thể sử dụng được sau khi dừng. Chú giải công cụ và chỉ báo tiêu điểm bàn phím vẫn có sẵn, vì vậy màu sắc không phải là cách duy nhất để xác định hành động.

**Từ các tập tin cục bộ:**
1. Nhấp vào **Thêm** để chọn một hoặc nhiều tệp video
2. Chọn ngôn ngữ nguồn và đích
3. Mở phần **Mẫu** và chọn mẫu Whisper (`small` là sự cân bằng tốt giữa tốc độ/độ chính xác)
4. Chọn giọng nói và điều chỉnh tốc độ TTS nếu cần
5. *(Tùy chọn)* Trong **Công cụ dịch** chọn **Google** (mặc định), **MarianMT** (cục bộ/ngoại tuyến), **DeepL Free** hoặc **Ollama LLM** (địa phương, được khuyên dùng để lồng tiếng)
6. *(Tùy chọn)* Bật **Nhân bản giọng nói** (XTTS v2) và/hoặc **nhận dạng người đang nói (ghi nhật ký)**
7. *(Tùy chọn)* Bật **Đồng bộ hóa môi** (Wav2Lip)
8. Nhấp vào **Bắt đầu dịch**

**Từ YouTube (hoặc bất kỳ trang web được hỗ trợ nào):**
1. Dán một hoặc nhiều URL vào trường **URL** (một URL trên mỗi dòng)
2. Cấu hình ngôn ngữ, model và giọng nói như bình thường
3. Nhấp vào **⬇ Tải xuống và dịch**

> yt-dlp hỗ trợ YouTube, Vimeo, Twitter/X, TikTok và [hơn 1000 trang web khác](https://github.com/yt-dlp/yt-dlp/blob/master/supportedsites.md).

> ⚠️ **Thông báo sử dụng hợp lý:** Việc tải video xuống qua yt-dlp được các nền tảng như YouTube coi là quyền truy cập tự động và có thể vi phạm Điều khoản dịch vụ của họ. Việc sử dụng nhiều hoặc nhiều lần từ cùng một địa chỉ IP có thể dẫn đến chặn tạm thời (lỗi HTTP 429/yêu cầu đăng nhập). Sử dụng VPN hoặc thay đổi IP của bạn nếu bạn gặp lỗi tải xuống. Công cụ này chỉ dành cho mục đích sử dụng cá nhân, phi thương mại. Việc phân phối lại nội dung đã dịch có thể vi phạm bản quyền - luôn tôn trọng quyền của người sáng tạo ban đầu. Lỗi 403 vẫn còn dù đã dùng VPN và đăng nhập trình duyệt thường là do PO token: xem ghi chú dưới bảng khắc phục sự cố bên dưới.

### Dịch thuật thời gian thực (phụ đề và lồng tiếng thử nghiệm)

Xem tệp cục bộ hoặc liên kết video theo yêu cầu đã được giải quyết với phụ đề đã dịch và bản dịch giọng nói tùy chọn. Sử dụng thanh bên dưới trình phát:

**Từ một liên kết:**

1. Dán liên kết vào trường **URL**
2. Đặt ngôn ngữ nguồn và đích, chọn giọng nói và điều chỉnh thanh trượt **Độ trễ**
3. Chọn **Giọng lồng tiếng** và/hoặc **Phụ đề**
4. Để chỉ nghe giọng nói đã dịch, hãy chọn **Tắt âm thanh gốc** trước khi bắt đầu (bằng tiếng Ý: **Silenzia originale**, bên cạnh hộp kiểm phụ đề)
5. Nhấp vào **Dịch trong thời gian thực** - liên kết được giải quyết và quá trình dịch bắt đầu

**Từ tệp đã tải:** tải video trong trình phát (Đầu vào -> Thêm, sau đó chọn video đó), để trống trường URL, chọn cài đặt trực tiếp tương tự và nhấp vào **Dịch trong thời gian thực**. URL được ưu tiên khi trường không trống.

- **Công cụ:** MarianMT (ngoại tuyến, mặc định), Google, DeepL hoặc Ollama. Nhận dạng giọng nói (Whisper) chạy cục bộ. Các mô hình ngoại tuyến cần tải xuống lần đầu.
- **Độ trễ:** với tệp ở chế độ trễ, số giây bản dịch được tích lại trước khi hình ảnh chạy tiếp sau khi dừng (ít nhất 8 giây khi có giọng, 4 giây khi chỉ có phụ đề). Nếu hình ảnh cứ dừng lại, phần đệm tăng thêm 4 giây cho tới 30 giây và thanh sẽ thông báo.
- **Lồng tiếng:** thử nghiệm phát lại giọng nói Edge-TTS thông qua phiên bản mpv thứ hai. Nó yêu cầu truy cập internet và tách biệt với việc nhân bản giọng nói hàng loạt.
- **Giọng ElevenLabs:** tùy chọn, trong Cài đặt nâng cao > Nhân bản giọng nói > **Giọng trực tiếp ElevenLabs**. Nhập khóa API, kiểm tra, chọn một mô hình nói được ngôn ngữ đích và một giọng. Văn bản đã dịch được gửi tới ElevenLabs (tính phí theo ký tự); khóa được giữ trong chùm khóa của hệ thống. Nếu khóa hoặc hạn mức gặp lỗi, Edge-TTS sẽ tiếp tục. Cũng mở được từ nút **ElevenLabs…** của thanh thời gian thực; dòng của thanh cho biết giọng nào sẽ được dùng để lồng tiếng.
  - Gói miễn phí của ElevenLabs (kiểm tra ngày 27 tháng 9 năm 2026): qua API chỉ dùng được các giọng mặc định (Roger, Sarah, George, River...), với 10.000 ký tự mỗi tháng và tối đa 4 yêu cầu cùng lúc. Cửa sổ đánh dấu các giọng cần gói trả phí.
  - Giọng từ thư viện ElevenLabs, giọng nhân bản và thêm ký tự cần gói đăng ký ElevenLabs trả phí, mua từ ElevenLabs theo giá và điều khoản riêng của họ ([ElevenLabs pricing](https://elevenlabs.io/pricing)). VideoTranslatorAI vẫn miễn phí, không liên kết với ElevenLabs và không cần đến nó: Edge-TTS là giọng mặc định miễn phí.
  - Mô hình cho thời gian thực, âm thanh đầu tiên sau khoảng: Flash v2.5 0,2 giây, Turbo v2.5 0,2 giây, v3 Conversational 0,4 giây. Multilingual v2 (0,9 giây) và v3 (1-2 giây) nghe phong phú hơn nhưng chậm hơn video; Turbo v2 và Flash v2 chỉ nói tiếng Anh.
  - Khi ElevenLabs từ chối một câu (khóa, gói, không tìm thấy giọng hoặc mô hình, ngôn ngữ, hết ký tự, quá nhiều yêu cầu), thanh thời gian thực cho biết lý do và nhật ký lưu nguyên văn thông báo của ElevenLabs.
- **Tắt âm thanh gốc:** khả dụng cả trước khi bắt đầu và trong khi dịch. Nó làm im lặng toàn bộ nhạc nền gốc, bao gồm cả nhạc và hiệu ứng, nhưng vẫn để lại giọng nói được dịch. Nó không cô lập người nói trong âm thanh gốc. Tắt nó đi để khôi phục nhạc nền; nó đặt lại khi phiên trực tiếp kết thúc. Nút loa của máy nghe nhạc là nút tắt tiếng chung chứ không phải nút điều khiển độc lập này.
- **Tạm dừng và tìm kiếm:** các nút điều khiển trình phát video được kết nối với phiên trực tiếp; Đồng bộ hóa âm thanh từ đầu đến cuối vẫn cần các thử nghiệm chấp nhận dành riêng cho nền tảng.
- **Giới hạn hiện tại:** việc hiệu chỉnh thời gian âm thanh và kiểm thử chấp nhận trên Windows vẫn còn dang dở. Chưa hỗ trợ các buổi phát trực tiếp vẫn đang diễn ra; tên chế độ trực tiếp không có nghĩa là có thể nhận liên tục một buổi phát đang diễn ra.

Đối với video lồng tiếng đã lưu, hãy sử dụng **Tải xuống & Dịch** / **Bắt đầu dịch** thay vì xem trước trong thời gian thực.

### Khối công cụ dịch thuật và VPN

Hai khối khác nhau có thể xảy ra với các cách khắc phục khác nhau:

| Chặn | triệu chứng | sửa chữa |
|-------|---------|-----|
| **Tải xuống** (yt-dlp) | "Đăng nhập để xác nhận bạn không phải là bot", HTTP 429 / 403 | **VPN** / xoay IP hoặc đăng nhập vào YouTube trên trình duyệt của bạn (cookie được đọc tự động); hoặc đặt `yt_dlp_cookies_file` trong config.json thành tệp cookies.txt xuất từ trình duyệt |
| **Dịch** (điểm cuối miễn phí của Google) | "Google Translate không thể dịch... tốc độ yêu cầu bị giới hạn/bị chặn" | Sử dụng **MarianMT** (ngoại tuyến) hoặc **Ollama** (cục bộ) - không giới hạn tỷ lệ yêu cầu. VPN cũng có ích. Luồng hàng loạt hiện **tự động quay trở lại MarianMT** khi Google bị chặn. |

**PO token (lỗi 403 mà cả VPN lẫn đăng nhập trình duyệt đều không giải quyết được).** YouTube đang áp dụng theo từng đợt một token GVS Proof-of-Origin (PO) cho dữ liệu video: trang vẫn trích xuất bình thường, sau đó mọi luồng đều trả về HTTP 403, bất kể client nào. Cách khắc phục là một nhà cung cấp PO token cho yt-dlp, `bgutil-ytdlp-pot-provider`: một container Docker lắng nghe tại `127.0.0.1:4416` cùng một plugin pip trong chính môi trường Python mà ứng dụng sử dụng. Khi cả hai cùng chạy, `yt-dlp -v` hiển thị `PO Token Providers: bgutil` và lỗi 403 biến mất (đã kiểm chứng thực tế). Hai lưu ý trung thực. Thứ nhất, nó vượt qua chặn theo token, không phải kiểm tra bot gắn với IP: trên một IP đã bị gắn cờ, bạn vẫn có thể cần cookie trình duyệt được mô tả ở hàng trên. Thứ hai, nhà cung cấp này là phần mềm GPL-3.0 mà bạn tự cài khi chạy (giống runtime JS); nó không được đóng gói kèm ứng dụng này. Chi tiết thiết lập, phiên bản image và plugin: [PO Token Guide của yt-dlp](https://github.com/yt-dlp/yt-dlp/wiki/PO-Token-Guide) và README của chính nhà cung cấp.

```bash
docker run -d --name bgutil-provider --restart unless-stopped -p 127.0.0.1:4416:4416 brainicism/bgutil-ytdlp-pot-provider
pip install bgutil-ytdlp-pot-provider
```

### Chủ đề và sự xuất hiện

Nhấp vào biểu tượng bánh răng trong tiêu đề để mở **Cài đặt**:

- **Chủ đề**: Tự động (tuân theo chế độ tối/sáng của hệ điều hành), Graphite (mặc định), Slate, Light, Neon.
- **Giao diện vui nhộn**: Dex và Handheld (máy chơi game cầm tay, phông pixel, khung dày), CRT và CRT Amber (màn hình phốt pho thập niên 80; video cũng có độ cong và đường quét nhờ một shader của mpv). Mặc định vẫn là Graphite.
- **Màu nhấn**: mặc định theo chủ đề hoặc xanh lam, xanh mòng két, tím, xanh lá cây, hổ phách, hồng.
- **Kích thước văn bản**: nhỏ, bình thường, lớn, cực lớn.
- **Ngôn ngữ giao diện**: 26 ngôn ngữ.

Các thay đổi được áp dụng ngay lập tức mà không cần khởi động lại và được lưu trong tệp cấu hình (`ui_theme`, `ui_accent`, `ui_scale`, `ui_lang`). **Khôi phục mặc định** mang lại chủ đề Graphite, giọng mặc định, kích thước văn bản thông thường và thứ tự mặc định của bảng cài đặt.

### Dòng lệnh

```bash
python video_translator_gui.py video.mp4 --lang-target en
python -m videotranslator video.mp4 --lang-target en
videotranslatorai video.mp4 --lang-target en
```

**Tất cả các lựa chọn:**

| Tùy chọn CLI | Mô tả | Mặc định |
|------|-------------|---------|
| `--output` / `-o` | Không có nhiều trường trường chính chính chính chính chính trường trường chính chính giải giải trường trường chính chính chính trường. | auto |
| `--output-dir` | Không tìm thấy tập tin từ tập tin nằm nằm nằm trong tập tin nằm trong tập tin nằm nằm trong tập nằm nằm nằm nằm trong tập nằm nằm trong tập nằm nằm trong tập nằm nằm trong tập nằm nằm trong tập nằm trong tập nằm nằm trong tập nằm nằm trong tập nằm nằm trong tập nằm nằm trong tập nằm nằm trong tập nằm nằm trong tập nằm nằm trong tập nằm nằm nằm trong tập nằm nằm trong tập nằm trong vì vì vì vì vì vì vì vì vì vì vì vì vì vì vì nằm tập từ từ từ từ từ từ từ từ từ tập nằm trong tập khẩu từ tập đơnu khởi khởi khởi khởi khởi | `<videos>/VideoTranslatorAI` |
| `--preflight` | Comment | - |
| `--preflight-lipsync` | & chứa`--preflight`, cần thiết các gói Wav2Lrip (ddli, facex cur), cơ bản) | - |
| `--preflight-player` | & chứa`--preflight`không cung cần thiết vùng ghi (mpt- lt- mmpv & ngoạid & ngoạid & ngoại bộ) | - |
| `--model` | & mẫu`tiny`& Xuất ra danh sách`large-v3-turbo`__ __________________________________________________________________________________________________________________________ | `small` |
| `--lang-source` | %d dạng dạng dạng giản giản giản giản giản giản giản giản giản giản giản giản giản giản giản giản giản giản giản giản giản giản giản giản giản giản giản giản giản giản giản giản giản giản giản giản giản giản giản giản giản giản giản giản giản giản giản giản giản giản giản giản giản giản giản 16 giản giản giản giản giản giản giản giản giản giản giản giản giản giản giản giản giản giản giản giản giản giản giản giản giản giản giản giản giản giản giản giản giản giản giản giản giản giản 16 giản giản giản giản giản giản giản giản giản giản giản giản giản giản giản giản giản giản giản giản giản giản giản giản giản giản`auto`Tự động khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi khởi | `auto` |
| `--lang-target` | Đường dẫn đồ thị chuẩn (v. d.`it`_ chứa`fr`_ chứa`de`__ __________________________________________________________________________________________________________________________ | `it` |
| `--voice` | Không tìm tìm âm âm âm tìm cùng âm âm tìm âm âm âm tìm cùng âm tìm âm tìm âm âm tìm cùng tìm âm tìm âm tìm âm tìm âm tìm cùng tìm âm âm âm tìm âm âm âm tìm cùng tìm âm âm tìm âm âm âm tìm âm âm tìm cùng tìm âm âm âm âm âm tìm cùng tìm âm âm âm âm âm tìm âm tìm âm tìm âm âm tìm âm tìm âm tìm âm tìm cùng tìm âm tìm âm tìm âm tìm cùng tìm âm tìm cùngy âm âm âm âm âm âm âm tìm âm âm âm âm âm âm âm tìm âm âm âm âm tìm cùngy âm âm âm âm âm | auto |
| `--tts-rate` | Tốc độ tối đa (v. d.`+10%`_ chứa`-20%`__ __________________________________________________________________________________________________________________________ | `+0%` |
| `--subs-only` | Không có`.srt`mớit | - |
| `--no-subs` | & chứa`.srt`Thêm gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói gói | - |
| `--no-demucs` | nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ nhỏ | - |
| `--no-original-audio` | Không cho phép thêm động cơ băng tải | - |
| `--translation-engine` | `google`_ chứa`deepl`_ chứa`marian`________________ _______________ __________________ __________________________ __________________________________ _________ _`llm_ollama` | `google` |
| `--deepl-key` | Comment | - |
| `--ollama-model` | Mô | `qwen3:8b` |
| `--ollama-url` | Không tìm thấy URL qua Mạng qua MạngComment | `http://localhost:11434` |
| `--ollama-no-slot-aware` | Không thể mở rộng tham chiếu do trường giải riêng cho tới khi giải quyết phần mở rộng cho tới khi giải quyết phần mở rộng phần mềm | - |
| `--ollama-thinking` | Tự động khởi động chế độ đồng ý với tốc độ của mình (slower, càng ít, càng sớm giải quyết càng sớm càng tốt | off |
| `--no-document-context` | tắt cách thoát khỏi điều khoá quan hệ văn bản thiết lập thiết lập bộ nhắcComment | - |
| `--no-cove` | Tắt đường dẫn thứ hai gặp lỗi khi thoát không sẵn sàng | - |
| `--diarize` | Không khởi khởi khởi động khởi khởi động khởi động khởi động khởi động khởi động khởi động khởi động khởi động | - |
| `--hf-token` | Gặp ghi tránh ghi tránh ghi tránh ghi tránh ghi tránh ghi tránh ghi tránh ra ảnh ( quay lại tập tin tập tin lay động khởi chạy) | - |
| `--lipsync` | Không thể mở tập tin ảnh | - |
| `--xtts` | Không có giọng nói & đơn giản | - |
| `--xtts-speed` | Đơn giản cục cục cục cục cục cục cục cục cục cục cục cục cục cục cục cục bộ của máy tính mũ mũ của máy tính nhỏ nhất bán diện tích (không phải chia sẻ).); tự động- tự động- tự động- tự động- tự động- y môi môi môi môi môi môi môi trường trong vòng | auto |
| `--voicebox` | máy chủ qua một máy chủ máy chủ mạng | - |
| `--voicebox-url` | Ngày đêm đêm qua đêm đêm đêm qua đêm đêm đêm đêm đêm đêm đêm đêm đêm qua không không đêm đêm đêm qua đêm đêm đêm không không không không không không không đêm đêm đêm đêm đêm không không không không không không không không không không không không không không không không không không đêm đêm đêm đêm đêm đêm đêm không không không không không không không không không không không không không không không không không không không không không không không đêm đêm đêm đêm đêm đêm đêm đêm đêm đêm đêm không không không không không không không không không không không không không không không không không không không không không không không không không không không không | `http://127.0.0.1:17493` |
| `--voicebox-engine` | Comment`chatterbox`_ chứa`qwen`_, ... | `chatterbox` |
| `--hotwords` | ♪ Những lời ca hát khiêu vũ ca hát khiêu vũ ♪ Cho đến khi khiêu vũ ♪ | - |
| `--hotwords-file` | @ info/ rich | - |
| `--no-slot-expansion` | Comment | - |
| `--no-sentence-repair` | Cần điều có có Yes Yes Yes Yes Yes Yes Yes Yes Yes Yes Yes | - |
| `--no-whisper-sanity` | Không cho phép kiểm tra mật mã nào | - |
| `--no-overlap-fade` | Không phát giải, không phát, không xấu, không, giải, không khó khó khó khó khó-t giải giải giải giải giải giải giải giải, dựa trên những gì trên các giải | - |
| `--difficulty-override` | Gặp lỗi khi khởi động bộ nhớ tạm đĩa ảnh`easy`_ chứa`medium`_ chứa`hard`__ __________________________________________________________________________________________________________________________ | auto |
| `--no-difficulty-profile` | Tắt các ảnh chụp có phải không? | - |
| `--batch` | Không bao bao bao bao bao bao bao bao bao bao bao bao bao bao bao bao bao bao bao rất rất rất rất rất rất rất nhiều, rất rất rất rất rất rất nhiều, rất rất rất rất rất rất rất, rất rất rất rất rất rất rất rất, rất rất rất rất rất, rất rất rất rất rất rất rất, rất rất rất rất rất rất rất rất rất rất rất, rất rất rất rất rất rất rất rất rất rất rất rất, rất rất rất rất rất rất rất rất, rất rất rất rất rất, rất rất rất rất rất rất rất rất rất rất rất rất rất rất,,,, | - |
| `--extract-audio` | thu thu âm thay thế thu nhỏ thay thế thu nhỏ thay thế thu | - |
| `--audio-format` | Hiện trường trường trường trường trường trường trường trường trường không không không không không không không không không không không không không không không không không không không không không không không không không không không không không không không không không không không không không không không không không không không không không không không không không không không không không không không không không không không không không không không không không không không không không không không không không chúng không không không không không không không không không không không không không không không không không không không không không không không không không không không không không không không không không không không không không không không không không không`--extract-audio`& Xuất ra danh sách`mp3`& Xuất ra danh sách`m4a`& Xuất ra danh sách`opus`& Xuất ra danh sách`ogg`& Xuất ra danh sách`flac`& Xuất ra danh sách`wav`__ __________________________________________________________________________________________________________________________ | `mp3` |
| `--audio-bitrate` | Độ trên trên trên trên trên đầy ( ít ( ít) để làm mất thông tin ảnh để tìm tập chạy bộ phải trên trên cùng trên cùng trên nội bộ trên trên cùng trên bộ nội bộ phải trên bộ nội bộ trên trên cùng trên bộ nội bộ nội bộ ( còn đầy đơn đầy đơn đầy đơn đầy đơn đầy đơn giản bộ phải trên bộ nội bộ trên bộ nội bộ trên bộ nội bộ nội bộ nội bộ trên bộ nội bộ nội bộ nội bộ nội bộ nội bộ trên bộ nội bộ nội bộ nội bộ nội bộ nội bộ nội bộ nội bộ nội bộ nội bộ trên bộ trên đơn đầy đơn đầy đơn đầy đơn`--audio-format`(v. d. d.) | auto |
| `--instrumental` | & chứa`--extract-audio`, giữ chỉ các chữ viết hoa | - |

### kiểm thử tích hợp với mô hình thực

Bộ thử nghiệm mặc định tránh việc tải xuống mô hình thực và hoạt động GPU lâu. Để chạy kiểm tra thực nghiệm chọn tham gia cho ngăn xếp cục bộ đã cài đặt:

```bash
VTAI_RUN_HEAVY_SMOKE=1 python -m unittest discover -s tests -p "test_heavy_smoke.py" -v
```

Các bước kiểm tra này xác thực hoạt động nhập Wav2Lip thực, tính khả dụng của Torch CUDA, tính khả dụng của daemon Ollama và faster-Whisper trên giọng nói tổng hợp. Họ cố tình thất bại hoặc bỏ qua khi trạng thái trình điều khiển/daemon/mô hình cục bộ chưa sẵn sàng.

**Ví dụ:**

```bash
# Dịch video tiếng Ý sang tiếng Anh với MarianMT địa phương
# (tải xuống mô hình ~298 MB trong lần sử dụng đầu tiên, sau đó hoàn toàn ngoại tuyến)
python video_translator_gui.py video.mp4 --lang-source it --lang-target en --translation-engine marian

# Dịch bằng nhân bản giọng nói + nhận dạng người nói (ghi nhật ký)
python video_translator_gui.py interview.mp4 --lang-target en --diarize --hf-token hf_xxx

# Dịch bằng cách đồng bộ khẩu hình
python video_translator_gui.py video.mp4 --lang-target en --lipsync

# Chỉ có phụ đề (không lồng tiếng)
python video_translator_gui.py video.mp4 --lang-target fr --subs-only
```

## Các mẫu Whisper

| người mẫu | Kích thước | Tốc độ | Độ chính xác |
|-------|------|-------|----------|
| tiny | 75MB | ⚡⚡⚡⚡ | ★☆☆☆ |
| base | 145MB | ⚡⚡⚡ | ★★☆☆ |
| small | 465 MB | ⚡⚡ | ★★★☆ |
| medium | 1,5GB | ⚡ | ★★★★ |
| large-v2/v3 | 3 GB | 🐢 | ★★★★★ |
| large-v3-turbo | 1,6GB | ⚡⚡ | ★★★★½ |

> `large-v3-turbo` là phiên bản chắt lọc của `large-v3` (4 lớp giải mã so với 32) - chất lượng gần như lớn với tốc độ khoảng `medium`. Mặc định được đề xuất trên GPU hiện đại khi tốc độ sao chép có vấn đề; chất lượng giảm sút đối với tài liệu đa ngôn ngữ là không đáng kể.

> Các mô hình được tải xuống tự động trong lần sử dụng đầu tiên.

> Chưa biết mô hình nào hợp với máy của bạn? Mở **Mô hình cho máy này** trong phần cài đặt mô hình: nó gợi ý một mô hình theo phần cứng và có thể đo mô hình đó.

## CLI mô-đun độc lập

Gói mô-đun hiển thị bốn công cụ hướng tới người dùng có thể được gọi trực tiếp mà không cần khởi chạy toàn bộ quy trình:

```bash
# Chiếu trước một video về sự hiện diện của khuôn mặt (Wav2Lip sẽ bỏ qua nếu vắng mặt).
python3 -m videotranslator.face_detector path/to/video.mp4
# lối ra 0 = có mặt, lối ra 1 = không có mặt

# Phân tích *_metrics.csv do build_dubbed_track tạo ra.
# Báo cáo P50/P75/P90/P95 của pre_stretch_ratio, sự cố dải âm thanh,
# kéo dài mức sử dụng công cụ và N ngoại lệ tệ nhất với văn bản mục tiêu của chúng.
python3 -m videotranslator.metrics_csv path/to/video_metrics.csv

# Làm sạch văn bản cho TTS (viết lại dấu hai chấm, dấu chấm phẩy, dấu chấm lửng, dấu gạch ngang).
echo "alle 10:30 ho detto: andiamo!" | python3 -m videotranslator.tts_text_sanitizer

# Ước tính độ khó khi lồng tiếng từ tệp phân đoạn .srt hoặc .json TRƯỚC KHI chạy TTS.
python3 -m videotranslator.difficulty_detector path/to/video_it.srt --target-lang it --expansion 1.25
```

Mỗi công cụ đều có `-h`/`--help` để có đầy đủ các tùy chọn. Chúng độc lập và tái sử dụng cùng các mô-đun mà quy trình lồng tiếng dựa vào, do đó, đầu ra của chúng luôn nhất quán với thời gian chạy.

## Giấy phép

MIT

### Các thành phần của bên thứ ba

Mã kho lưu trữ là MIT. Trình cài đặt tải xuống các thành phần bên dưới từ nguồn riêng của họ tại thời điểm cài đặt; dự án không phân phối lại chúng.

- **libmpv** (https://github.com/mpv-player/mpv), công cụ của trình phát video tích hợp. Windows: bản dựng LGPL của zhongfly (https://github.com/zhongfly/mpv-winbuild) được thử trước tiên; bản dựng GPL được ghim bởi shinchiro (https://sourceforge.net/projects/mpv-player-windows/files/libmpv/) là bản dự phòng. `mpv-runtime\BUILD.txt` ghi lại nguồn, hương vị giấy phép và cam kết mpv, đồng thời văn bản giấy phép nằm bên cạnh tệp DLL. Linux: gói phân phối (`libmpv2`, `libmpv1`, `mpv-libs` hoặc `mpv`).
- **FFmpeg** bên trong libmpv (LGPL hoặc GPL, theo bản dựng libmpv).
- **python-mpv** (`mpv` trên PyPI), GPLv2+ hoặc LGPLv2.1+.
- **7-Zip `7zr.exe`** 26.03 (LGPL), được trình cài đặt Windows sử dụng để giải nén libmpv và xóa sau đó.
- **Trình tải Vulkan** (Khronos, MIT và Apache-2.0), chỉ được tải xuống trên Windows khi thiếu `vulkan-1.dll`.
- **edge-tts** (LGPLv3), được sử dụng bởi quy trình lồng tiếng.
- **Mẫu MarianMT** (Helsinki-NLP), được tải xuống từ Hugging Face Hub trong lần sử dụng đầu tiên theo giấy phép của riêng họ (Apache-2.0 dành cho mẫu `opus-mt`, CC-BY-4.0 dành cho `opus-mt-tc-big`).
- **Voicebox** (MIT, https://github.com/jamiepine/voicebox), tùy chọn, do người dùng cài riêng; các bộ máy của nó có giấy phép riêng (Chatterbox MIT có dấu nước âm thanh, trọng số TADA theo Llama 3.2 Community License).
- **ElevenLabs** (https://elevenlabs.io), dịch vụ trực tuyến tùy chọn, dùng với tài khoản và khóa API của chính người dùng theo điều khoản riêng của dịch vụ.
- Phông chữ **Pixelify Sans** và **VT323** (SIL Open Font License 1.1) do giao diện vui nhộn sử dụng: là các tệp bên thứ ba duy nhất đi kèm trong kho mã, nằm trong `assets/fonts` cùng văn bản giấy phép.
