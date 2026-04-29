# Notes — Build APK cho Bếp Nhà

## Thông tin signing key (PWA Builder)

| Trường | Giá trị |
|---|---|
| Key alias | `cook-TAI` |
| Key full name | `cook-TAI` |
| Key organization | `Bếp Nhà - Sổ tay công thức` |
| Key organizational unit | `Engineering` |
| Key country code | `US` |

**Quan trọng**: file `signing.keystore` + `signing-key-info.txt` (chứa mật khẩu) được PWA Builder tạo cùng lúc build APK. **Phải lưu 2 file này mãi mãi** — nếu mất thì sau này muốn cập nhật APK sẽ phải uninstall app rồi cài lại từ đầu (Android không cho update APK với key khác).

Nên lưu backup ở:
- Google Drive folder riêng
- OneDrive
- USB

## Thông tin app

| Trường | Giá trị |
|---|---|
| App name | `Bếp Nhà` |
| Short name | `Bếp Nhà` |
| Package ID | `com.tai.bepnha` |
| URL nguồn (cloudflare tạm) | `https://oakland-pointer-benz-backup.trycloudflare.com` |
| URL nguồn (cloudflare manifest) | `https://oakland-pointer-benz-backup.trycloudflare.com/manifest.json` |

## Workflow build APK lần sau

1. Mở PC, chạy `run.bat` để khởi động backend
2. Mở cmd, chạy:
   ```
   "C:\Users\TAI\Downloads\cloudflared-windows-amd64.exe" tunnel --url http://localhost:8000
   ```
3. Copy URL `https://xxx.trycloudflare.com` từ output
4. Vào https://www.pwabuilder.com → paste URL → Start
5. Package For Stores → Android → Other Android tab
6. All Settings → Signing key → **Use mine** (upload lại keystore cũ + nhập mật khẩu từ `signing-key-info.txt`)
7. Download Package → trong zip có `app-release-signed.apk`

## Các URL khác

- App local trên PC: http://localhost:8000
- App qua wifi (cho iPhone/Android cùng wifi): http://192.168.20.58:8000 hoặc http://192.168.1.102:8000 (IP thay đổi tuỳ wifi)

## Cấu hình AI provider hiện tại

- Provider: Minimax
- Model: MiniMax-M2.7 (plan Starter, 1500 requests / 5 giờ)
- Endpoint: https://api.minimax.io/v1
- Dashboard: https://www.minimax.io → Subscribe → Token Plan
