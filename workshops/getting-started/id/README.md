# Memulai dengan Avalanche

## Ringkasan

Dalam workshop ini, Anda akan menyiapkan dompet, mendapatkan AVAX uji coba dari faucet testnet Fuji, mengirim transaksi pertama Anda, dan membacanya kembali di block explorer. Di akhir workshop, Anda akan memahami apa itu Primary Network, mengapa Avalanche memiliki lebih dari satu chain, dan di mana smart contract berada.

## Tujuan Pembelajaran

- Menjelaskan Primary Network dan ketiga chain-nya (P-Chain, X-Chain, C-Chain) masing-masing dalam satu kalimat.
- Menginstal Core wallet dan mengalihkannya ke testnet Fuji.
- Mengisi saldo alamat dari faucet dan mengirim transaksi.
- Menemukan transaksi dan alamat di Fuji explorer.
- Menambahkan Fuji C-Chain ke dompet EVM mana pun menggunakan RPC URL dan chain ID.

## Prasyarat

- Laptop dengan Chrome, Brave, atau Firefox.
- Tidak perlu pengalaman blockchain sebelumnya. Tidak perlu dana sebelumnya.

## Workshop

### Bagian 1: Apa itu Avalanche? (10 menit)

Avalanche adalah jaringan blockchain. **Primary Network**, yang divalidasi oleh para staker AVAX, memiliki tiga chain:

| Chain | Tujuan | Kegunaan untuk Anda |
|---|---|---|
| P-Chain | Platform: validator, staking, pembuatan blockchain baru | Staking, meluncurkan L1 |
| X-Chain | Exchange: transfer aset cepat | Jarang digunakan saat ini |
| C-Chain | Contract: chain EVM | Hampir segalanya: dApp, token, NFT |

Di luar Primary Network, siapa pun dapat meluncurkan **Avalanche L1** mereka sendiri (sebelumnya disebut Subnet) dengan validator, token gas, dan aturan sendiri. Validator L1 hanya melacak P-Chain dan membayar biaya P-Chain. Workshop `build-your-first-dapp` tetap berada di C-Chain. Workshop-workshop berikutnya akan membahas L1.

Ada dua jaringan yang penting untuk Anda:

- **Mainnet**: AVAX asli, bernilai nyata.
- **Testnet Fuji**: AVAX uji coba gratis, perangkat lunak yang sama. Semua hal dalam workshop ini dilakukan di Fuji.

### Bagian 2: Instal Core wallet (10 menit)

1. Instal ekstensi browser Core dari <https://go.team1.network/core>.
2. Buat dompet baru. Catat frasa pemulihan (recovery phrase) di atas kertas. Jangan pernah mengetiknya di situs web.
3. Klik ikon roda gigi (Settings) → aktifkan **Testnet mode**. Saldo sekarang menampilkan Fuji.
4. Salin alamat C-Chain Anda (dimulai dengan `0x`).

Jika Anda sudah menggunakan MetaMask atau dompet EVM lain, tambahkan Fuji secara manual:

| Kolom | Nilai |
|---|---|
| Network name | Avalanche Fuji C-Chain |
| RPC URL | `https://api.avax-test.network/ext/bc/C/rpc` |
| Chain ID | `43113` |
| Currency symbol | `AVAX` |
| Explorer | `https://testnet.snowtrace.io` |

### Bagian 3: Buat akun Builder Hub (5 menit)

Avalanche Builder Hub adalah tempat dokumentasi, kursus akademi, dan faucet berada. Buat akun di https://go.team1.network/builderhub lalu masuk. Anda memerlukannya untuk langkah berikutnya dan untuk setiap workshop selanjutnya.

### Bagian 4: Dapatkan AVAX uji coba (5 menit)

1. Buka faucet di https://go.team1.network/faucet lalu masuk.
2. Hubungkan Core (pastikan Testnet mode aktif). Klik **Request tokens** pada kartu Fuji **C-Chain**. Token akan dikirim ke dompet yang terhubung.
3. Dalam satu menit, saldo di Core akan diperbarui.

Faucet mengirim 0,5 AVAX, sekali per akun per 24 jam, dan hanya ke alamat yang memiliki saldo 1 AVAX atau kurang. Workshop-workshop berikutnya akan menggunakan kembali dompet ini, jadi simpan dengan baik.

### Bagian 5: Kirim transaksi (5 menit)

1. Cari pasangan. Bertukar alamat.
2. Di Core, klik **Send**, tempel alamat pasangan Anda, kirim 0,1 AVAX.
3. Catat hash transaksi yang ditampilkan Core.
4. Buka https://testnet.snowtrace.io dan tempel hash tersebut. Temukan:
   - nomor blok
   - gas yang digunakan dan biaya yang dibayarkan
   - alamat `from` dan `to`
5. Klik alamat Anda. Sekarang Anda dapat melihat setiap transaksi yang pernah melibatkannya. Ini bersifat publik, selamanya.

Diskusi: apa arti "finality" di sini, dan berapa lama waktu yang dibutuhkan?

**Fasilitator:** Sejak upgrade Helicon (September 2026, ACP-194), C-Chain menerima blok terlebih dahulu lalu mengeksekusinya segera setelah itu. Diterima (accepted) berarti final: blok tidak dapat dibatalkan. Tanda terima (receipt) muncul setelah blok dieksekusi. Di JSON-RPC, `latest` adalah blok terakhir yang dieksekusi dan `finalized` adalah blok terakhir yang diselesaikan (settled). Settled tertinggal dari executed minimal 5 detik, sehingga `finalized` tertinggal beberapa blok dari `latest`.

### Bagian 6: Baca chain tanpa dompet (10 menit)

Setiap dompet berkomunikasi dengan node melalui JSON-RPC. Anda dapat melakukan hal yang sama dengan `curl`:

```sh
curl -s https://api.avax-test.network/ext/bc/C/rpc \
  -H 'content-type: application/json' \
  -d '{"jsonrpc":"2.0","id":1,"method":"eth_getBalance","params":["0xALAMAT_ANDA","latest"]}'
```

Hasilnya adalah saldo Anda dalam wei, sebagai string heksadesimal. Bagi dengan 10^18 untuk mendapatkan AVAX.

Coba juga `eth_blockNumber` dan `eth_chainId`. Setiap frontend dApp yang akan Anda bangun melakukan hal persis seperti ini di balik layar.

## Latihan

1. **Cek Chain ID.** Panggil `eth_chainId` dan konversi hasil heksadesimal ke desimal. Apakah sesuai dengan tabel di Bagian 2?
2. **Hitungan biaya.** Untuk transaksi Bagian 5 Anda, hitung biaya = gas digunakan × harga gas dari halaman explorer. Bandingkan dengan biaya yang ditampilkan.
3. **Berburu di explorer.** Temukan blok terbaru di Fuji. Berapa banyak transaksi yang ada di dalamnya? Berapa detik sejak blok sebelumnya?
4. **Tantangan tambahan.** Tambahkan Fuji ke dompet kedua (MetaMask) dan impor frasa pemulihan yang sama. Pastikan kedua dompet menampilkan alamat dan saldo yang sama. Setelah itu, hapus kembali dompet tersebut.

**Fasilitator (Latihan 2):** Sejak Helicon, sebuah transaksi membayar setidaknya setengah dari gas limit-nya: gas yang ditagihkan = max(gas digunakan, gas limit / 2). Nilai "gas used" di receipt dan di explorer sudah merupakan gas yang ditagihkan ini, jadi perhitungannya tetap cocok. Dompet yang mengatur gas limit tinggi akan membayar setidaknya setengahnya.

## Langkah Selanjutnya

- Lanjutkan ke [Build Your First dApp](../../build-your-first-dapp/en/README.md) (dalam bahasa Inggris): deploy smart contract ke Fuji dan panggil dari halaman web.
- Baca ringkasan arsitektur Avalanche di dokumentasi yang ditautkan di bawah.

## Sumber Daya

- [Dokumentasi Avalanche](https://go.team1.network/docs)
- [Core wallet](https://go.team1.network/core)
- [Builder Hub](https://go.team1.network/builderhub)
- [Faucet Fuji](https://go.team1.network/faucet)
- [Fuji explorer (Snowtrace)](https://testnet.snowtrace.io)
- [Endpoint RPC publik](https://build.avax.network/integrations#RPC%20Endpoints)
