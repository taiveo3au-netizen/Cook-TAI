# 🍲 Bếp Nhà — Sổ tay công thức nấu ăn

Web app: **dán URL Instagram → AI tự động trích xuất công thức → duyệt → lưu**.

Hỗ trợ **2 chế độ chạy**:

| Chế độ | Khi nào dùng | Cách cài |
|---|---|---|
| 🏠 **Local** (cùng Wi-Fi) | Ở nhà, miễn phí, dữ liệu nằm trên PC | Chạy `run.bat` trên PC, iPhone Safari mở `http://<IP-PC>:8000` |
| ☁️ **Cloud** (4G/5G mọi nơi) | Ngoài đường, dùng anywhere | Deploy lên Railway/Render/Fly — xem [DEPLOY.md](./DEPLOY.md) |

Cả 2 mode đều cài được lên iPhone qua **Safari → Add to Home Screen** (PWA).

## Tính năng

- Dán URL post / reel Instagram, app tự lấy caption + metadata công khai.
- AI (mặc định **Minimax**, có thể đổi sang OpenAI / Gemini / Ollama / LM Studio) trích xuất ra JSON theo schema chuẩn (tiếng Việt).
- Lưu vào nháp trước, anh review / sửa / duyệt / từ chối.
- Tìm kiếm, chỉnh sửa, xóa công thức đã duyệt.
- PWA: cài được lên iPhone home screen.
- Có ô dán caption thủ công khi Instagram chặn không lấy được caption.

## Stack

| Thành phần | Công nghệ |
|---|---|
| Backend | Python FastAPI + SQLModel |
| DB | SQLite (file `recipes.db`) |
| Frontend | HTML + CSS + JS thuần (không build tool) |
| AI | Minimax mặc định, tương thích OpenAI, Gemini, Ollama, LM Studio |

## Cấu trúc

```
.
├── backend/
│   ├── app.py              # FastAPI app + routes
│   ├── config.py           # Đọc .env
│   ├── db.py               # SQLite/Postgres + SQLModel
│   ├── auth.py             # HTTP Basic Auth (cho cloud mode)
│   ├── schemas.py          # Pydantic schemas
│   ├── instagram_fetch.py  # Lấy metadata IG
│   └── llm.py              # AI provider abstraction
├── frontend/
│   ├── index.html          # UI
│   ├── style.css
│   ├── app.js
│   ├── manifest.json       # PWA manifest
│   ├── sw.js               # Service worker
│   └── icon-192.png / icon-512.png
├── requirements.txt
├── .env.example
├── run.bat                 # Windows launcher (LOCAL mode)
├── run.sh                  # macOS/Linux launcher (LOCAL mode)
├── Dockerfile              # CLOUD mode
├── railway.toml            # Deploy Railway
├── render.yaml             # Deploy Render
├── fly.toml                # Deploy Fly.io
└── DEPLOY.md               # Hướng dẫn deploy cloud step-by-step
```

---

# 🏠 LOCAL MODE — chạy trên PC, iPhone cùng Wi-Fi

## Cài đặt nhanh (Windows)

1. Cài Python 3.10+ từ <https://www.python.org/downloads/>. Khi cài nhớ tick **Add Python to PATH**.
2. Mở thư mục dự án trong Explorer, double-click `run.bat`. Lần đầu sẽ:
   - Tạo virtualenv `.venv`
   - Cài dependencies từ `requirements.txt`
   - Tự copy `.env.example` → `.env`
3. Mở file `.env` bằng Notepad, điền `MINIMAX_API_KEY` (lấy từ <https://www.minimax.io/>).
4. Chạy lại `run.bat`. App sẽ chạy ở:
   - `http://localhost:8000` (mở trên PC)
   - `http://<IP-cua-PC>:8000` (mở trên iPhone cùng Wi-Fi — `run.bat` sẽ in IP ra giúp anh)

## Cài đặt nhanh (macOS / Linux)

```bash
chmod +x run.sh
./run.sh
```

Lần đầu sẽ tự tạo venv + cài deps + tạo `.env`. Sau đó mở `.env` điền API key, rồi chạy lại.

## Mở trên iPhone (PWA)

1. PC và iPhone cùng Wi-Fi.
2. Trên iPhone, mở Safari, gõ `http://<IP-cua-PC>:8000`.
3. Tap nút **Share** (ô vuông + mũi tên) → **Add to Home Screen** → đặt tên "Bếp Nhà".
4. Từ giờ icon Bếp Nhà nằm trên màn hình chính iPhone, mở ra như app thật.

> ⚠️ Chỉ dùng được khi PC bật + cùng Wi-Fi. Ra ngoài đường (4G/5G) không vào được.
> Nếu muốn dùng được mọi nơi, xem **[CLOUD MODE](#-cloud-mode--dùng-được-mọi-nơi-qua-4g5g)** ở dưới.

---

# ☁️ CLOUD MODE — dùng được mọi nơi qua 4G/5G

Deploy backend lên cloud miễn phí, iPhone vào URL HTTPS, dùng được kể cả khi PC tắt và đang ở ngoài đường.

**Tóm tắt:**
1. Push code lên GitHub.
2. Vào Railway/Render → connect GitHub repo → thêm Postgres + env vars (Minimax key, AUTH_USERNAME, AUTH_PASSWORD).
3. Deploy → có URL HTTPS public → mở Safari trên iPhone → **Add to Home Screen**.

👉 **Hướng dẫn chi tiết từng bước (có ảnh + lệnh):** xem **[DEPLOY.md](./DEPLOY.md)**

**Recommend:** Railway — dễ nhất, có $5 credit/tháng free, đủ cho app cá nhân.

⚠️ Khi deploy public **bắt buộc** phải set `AUTH_USERNAME` và `AUTH_PASSWORD` trong env, không thì cả thế giới sẽ vào phá + tốn API credit của anh.

---

## Cấu hình AI provider

Trong `.env`, đổi `AI_PROVIDER` thành 1 trong:

| Giá trị | Mô tả |
|---|---|
| `minimax` (mặc định) | Cần `MINIMAX_API_KEY`. Endpoint mặc định `https://api.minimax.io/v1`. |
| `openai` | Cần `OPENAI_API_KEY`. |
| `gemini` | Cần `GEMINI_API_KEY` (Google AI Studio). |
| `ollama` | Chạy local Ollama (`ollama serve` ở port 11434), không cần API key. |
| `lmstudio` | Chạy LM Studio local server ở port 1234, không cần API key. |
| `custom` | Bất kỳ endpoint OpenAI-compatible nào — set `CUSTOM_BASE_URL`, `CUSTOM_API_KEY`, `CUSTOM_MODEL`. |

## Instagram metadata

App thử 2 cách (theo thứ tự):

1. **oEmbed chính thức**: nếu anh có `FACEBOOK_APP_ACCESS_TOKEN` (App ID|App Secret từ Facebook for Developers), app sẽ gọi `graph.facebook.com/v18.0/instagram_oembed`. Đây là cách compliant nhất.
2. **Fallback HTML public**: tải HTML của post và bóc Open Graph meta tags (`og:title`, `og:description`, `og:image`).

Instagram càng ngày càng chặn scraping với người chưa đăng nhập. Khi không lấy được caption, app vẫn lưu nháp với confidence = 0 và có ô "Phân tích từ text" để anh paste caption thủ công.

## API endpoints (theo spec)

| Method | Path | Mô tả |
|---|---|---|
| POST | `/api/import/instagram` | Nhập URL → fetch + AI → lưu nháp |
| POST | `/api/ai/analyze-recipe` | Phân tích text bất kỳ → lưu nháp |
| GET | `/api/recipes/drafts` | List nháp pending |
| GET | `/api/recipes/drafts/{id}` | Lấy 1 nháp |
| POST | `/api/recipes/drafts/{id}/approve` | Duyệt (có thể kèm body chỉnh sửa) |
| POST | `/api/recipes/drafts/{id}/reject` | Bỏ nháp |
| GET | `/api/recipes` | List công thức đã duyệt |
| GET | `/api/recipes/{id}` | Lấy 1 công thức |
| PUT | `/api/recipes/{id}` | Cập nhật |
| DELETE | `/api/recipes/{id}` | Xóa |
| GET | `/api/health` | Healthcheck + AI provider hiện tại |

Docs tự động: <http://localhost:8000/docs>

## Recipe JSON schema

```json
{
  "name": "Cơm gà Hội An",
  "category": "Món chính",
  "cuisine": "Việt",
  "servings": 2,
  "cookTimeMinutes": 45,
  "difficulty": "Trung bình",
  "ingredients": [
    { "name": "Đùi gà", "amount": "2 cái" },
    { "name": "Gạo dẻo", "amount": null }
  ],
  "steps": [
    "Luộc gà với gừng và hành...",
    "Vo gạo, nấu với nước luộc gà..."
  ],
  "notes": "Ăn kèm rau răm và tương ớt.",
  "confidence": 0.82,
  "missingInfo": ["Lượng gạo cụ thể"]
}
```

## Quy tắc AI

- Trả về **JSON only**, tiếng Việt.
- Không bịa định lượng nếu caption không nói rõ → để `amount: null`.
- Nếu không đủ thông tin: `confidence` thấp + liệt kê thiếu sót vào `missingInfo`.
- URL Instagram gốc luôn được lưu cùng draft.

## Troubleshooting

**`run.bat` báo "python không được nhận diện"** → Cài lại Python và tick "Add Python to PATH".

**Instagram trả về caption rỗng** → Bình thường. IG chặn nhiều với non-logged-in. Dùng ô "Phân tích từ caption thủ công" — copy caption từ app IG dán vào.

**iPhone không kết nối được tới `http://<IP-PC>:8000`** → Tắt firewall Windows cho port 8000, hoặc thêm rule cho python.exe. Đảm bảo PC và iPhone cùng Wi-Fi.

**AI trả lỗi authentication** → Kiểm tra lại API key trong `.env`. Với Minimax cần đăng ký tài khoản ở minimax.io và lấy key.

## License

Tự do dùng cá nhân.
