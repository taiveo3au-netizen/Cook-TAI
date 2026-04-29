# Hướng dẫn deploy Bếp Nhà lên cloud (dùng được trên 4G/5G)

App có **2 chế độ chạy song song**:

| Chế độ | Backend | iPhone truy cập | Khi nào dùng |
|---|---|---|---|
| **Local** | Chạy `run.bat` trên PC | `http://<IP-PC>:8000` (cùng Wi-Fi) | Ở nhà, miễn phí, dữ liệu nằm trên PC anh |
| **Cloud** | Deploy lên Railway/Render/Fly | `https://<tên-app>.xxx.app` (mọi nơi) | Ngoài đường, 4G/5G, cần internet |

**Anh có thể dùng cả 2** — chỉ là DB sẽ tách riêng (công thức ở local không tự sync lên cloud và ngược lại). Nếu muốn dùng được cả ngoài đường, em **khuyến nghị chỉ dùng cloud mode** để dữ liệu thống nhất.

---

## TLDR — Chọn 1 trong 3

| Provider | Mức độ dễ | Free tier | DB | Recommend |
|---|---|---|---|---|
| **Railway** | ⭐⭐⭐ Dễ nhất | $5 credit/tháng | Postgres free | ✅ Khuyến nghị |
| **Render** | ⭐⭐ Dễ | Web service free, DB free 90 ngày | Postgres free | OK |
| **Fly.io** | ⭐ Cần CLI | 3 VM nhỏ free, volume free | Volume cho SQLite | OK nếu quen CLI |

---

## Chuẩn bị (làm 1 lần)

### 1. Cài Git và push code lên GitHub

```bash
cd "C:\Users\TAI\Documents\Claude\Projects\ghi chu cac ki nang cooking"
git init
git add .
git commit -m "init"
```

Lên <https://github.com/new> tạo repo mới (đặt **Private** vì có code AI key trong README), rồi:

```bash
git remote add origin https://github.com/<username>/bep-nha.git
git branch -M main
git push -u origin main
```

### 2. Lấy API key Minimax

Đăng ký <https://www.minimax.io/> → Console → API Keys → tạo mới → copy lại để dùng dưới.

### 3. Tự nghĩ một mật khẩu mạnh để đặt cho `AUTH_PASSWORD`

Để app không bị người lạ trên internet vào phá. Vd: `BepNha2026@xyz`

---

## Cách 1 — Railway (khuyến nghị)

### Bước 1: Tạo project

1. Vào <https://railway.app/> → đăng nhập bằng GitHub.
2. **New Project** → **Deploy from GitHub repo** → chọn repo `bep-nha` → **Deploy Now**.
3. Railway tự đọc `Dockerfile` và build. Đợi 2-3 phút.

### Bước 2: Thêm Postgres

1. Trong project vừa tạo → **+ New** → **Database** → **Add PostgreSQL**.
2. Postgres service được tạo. Click vào nó → tab **Variables** → copy giá trị `DATABASE_URL` (dạng `postgresql://...`).

### Bước 3: Cấu hình env vars

Quay về service `bep-nha` → tab **Variables** → **+ New Variable**, thêm các biến sau:

| Key | Value |
|---|---|
| `AI_PROVIDER` | `minimax` |
| `MINIMAX_API_KEY` | (key anh lấy ở Minimax) |
| `MINIMAX_BASE_URL` | `https://api.minimax.io/v1` |
| `MINIMAX_MODEL` | `MiniMax-Text-01` |
| `AUTH_USERNAME` | `tai` (hoặc tên anh thích) |
| `AUTH_PASSWORD` | (mật khẩu mạnh anh tự đặt) |
| `DATABASE_URL` | (paste URL Postgres ở bước 2) — **hoặc** dùng reference `${{Postgres.DATABASE_URL}}` |

Railway sẽ auto-redeploy sau khi đổi env.

### Bước 4: Lấy URL public

Trong service → tab **Settings** → **Networking** → **Generate Domain**. Anh sẽ có URL kiểu `https://bep-nha-production.up.railway.app`.

### Bước 5: Cài lên iPhone

1. Mở Safari iPhone → vào URL trên → browser hỏi user/password → nhập `AUTH_USERNAME` / `AUTH_PASSWORD`.
2. **Share** → **Add to Home Screen** → đặt tên "Bếp Nhà".
3. Xong! Giờ dùng được mọi nơi qua 4G/5G.

---

## Cách 2 — Render

### Bước 1: Tạo Blueprint

1. Push code lên GitHub (như phần Chuẩn bị).
2. Vào <https://render.com/> → đăng nhập GitHub.
3. **New +** → **Blueprint** → chọn repo `bep-nha` → Render đọc `render.yaml` tự động và đề xuất 1 web service + 1 database.
4. Click **Apply**. Đợi build 3-5 phút.

### Bước 2: Điền API key

Vào service `bep-nha` (web) → **Environment** tab → điền 2 biến đang trống:

- `MINIMAX_API_KEY` = key Minimax
- `AUTH_PASSWORD` = mật khẩu anh đặt

(`AUTH_USERNAME` mặc định là `admin`, anh có thể đổi tại đây luôn.)

Service sẽ auto-redeploy.

### Bước 3: Lấy URL + cài iPhone

URL có sẵn ở dashboard, dạng `https://bep-nha.onrender.com`. Mở Safari, Add to Home Screen như Railway.

**Lưu ý Render free tier:**
- Service free tự **sleep sau 15 phút** không có request → request đầu tiên sau khi sleep sẽ chậm ~30 giây.
- DB free Postgres có hạn **90 ngày** → sau đó phải tạo lại hoặc trả phí.

---

## Cách 3 — Fly.io

Cần cài **flyctl** trên PC trước: <https://fly.io/docs/hands-on/install-flyctl/>

```bash
cd "C:\Users\TAI\Documents\Claude\Projects\ghi chu cac ki nang cooking"

# Đăng nhập (mở browser xác thực)
flyctl auth signup
# hoặc nếu đã có account: flyctl auth login

# Khởi tạo app (đọc fly.toml). Bỏ qua câu hỏi tạo Postgres nếu không cần.
flyctl launch --no-deploy

# Tạo volume 1GB cho SQLite
flyctl volumes create data --size 1 --region sin

# Set secrets (không log lại trong source)
flyctl secrets set \
  AI_PROVIDER=minimax \
  MINIMAX_API_KEY=sk-xxx \
  MINIMAX_MODEL=MiniMax-Text-01 \
  AUTH_USERNAME=tai \
  AUTH_PASSWORD=BepNha2026 \
  DATABASE_URL="sqlite:////data/recipes.db"

# Deploy!
flyctl deploy
```

URL sẽ là `https://bep-nha.fly.dev`. Cài lên iPhone như trên.

---

## Sau khi deploy: kiểm tra

1. Truy cập `https://<your-url>/api/health` (sau khi nhập user/pass) → phải trả về JSON có `"status": "ok"`.
2. `https://<your-url>/docs` → trang Swagger với tất cả endpoints.
3. Vào trang chủ → thử dán 1 URL Instagram → đợi AI phân tích → kiểm tra DB có lưu draft không.

---

## Chuyển dữ liệu local → cloud

Nếu trước đó anh đã thêm công thức ở local SQLite và muốn đẩy lên Postgres cloud:

1. Trên PC, dump data:
   ```bash
   sqlite3 recipes.db .dump > backup.sql
   ```
2. Mở `backup.sql`, chỉnh sửa cú pháp cho khớp Postgres (xóa `PRAGMA`, đổi `AUTOINCREMENT` → SERIAL nếu cần).
3. Connect Postgres cloud (Railway/Render/Fly cung cấp connection string) và `psql ... < backup.sql`.

Hoặc đơn giản: dùng API duplicate — viết script Python gọi `GET /api/recipes` từ local, rồi `POST` lên cloud.

---

## Bảo mật

- ⚠️ **Đừng commit `.env` lên Git** — `.gitignore` đã exclude sẵn.
- ⚠️ Khi deploy public, **PHẢI set** `AUTH_USERNAME` + `AUTH_PASSWORD`. Nếu để trống, ai cũng vào phá được + tốn API credit của anh.
- ⚠️ Free tier có giới hạn (CPU/RAM/bandwidth). Nếu app nhiều người dùng cùng lúc, có thể tốn ngân sách.

---

## Troubleshooting

**Build Docker fail trên Railway/Render** → Check logs ở dashboard. Thường do `requirements.txt` thiếu lib hoặc lỗi network khi pip install. Build lại lần nữa thường OK.

**DB không persist** → Render free disk reset khi restart. Phải dùng Postgres (đã setup sẵn trong `render.yaml`). Không lưu vào SQLite trên Render free.

**iPhone báo "Cannot connect to server"** → Mở browser thường (Chrome/Safari) thử URL trên PC trước. Nếu PC vào được mà iPhone không vào → kiểm tra 4G có vào HTTPS bình thường không (đôi khi mạng có lock, thử Wi-Fi khác).

**Browser hỏi đăng nhập liên tục** → Đảm bảo nhập đúng user/pass đã set trong env. Có thể cần xóa cache Safari và đăng nhập lại.

**App chạy chậm sau 1 lúc không dùng (Render)** → Đó là free tier sleep. Nâng cấp plan hoặc chuyển sang Railway.
