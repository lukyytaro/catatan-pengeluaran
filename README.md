# Catatan Pengeluaran

Aplikasi Android (Capacitor, debug) untuk mencatat pengeluaran mingguan.

- Budget Rp100.000/minggu, saldo awal Rp103.400, minggu berjalan 1–7 Des 2026.
- Kategori: Makan, Bensin, Data, Kopi, Jajan, Lainnya.
- Catat cepat per kategori, chip jumlah instan, pilihan Hari ini/Kemarin,
  filter per kategori, navigasi antar minggu, ubah/hapus pengeluaran,
  pengaturan budget, saldo awal, dan patokan per kategori.
- Data tersimpan di localStorage (di HP, tanpa server).

## Build

```sh
npm ci
npx cap sync android
cd android && gradle assembleDebug
```

APK hasil: `android/app/build/outputs/apk/debug/app-debug.apk`

Build otomatis juga berjalan di GitHub Actions (`.github/workflows/build-apk.yml`)
setiap push ke `main`.
