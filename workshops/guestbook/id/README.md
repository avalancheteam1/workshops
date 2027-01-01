# Buku Tamu On-chain

## Ringkasan

Anda akan men-deploy buku tamu on-chain yang sangat sederhana ke testnet Avalanche Fuji dan memasang aplikasi web live di depannya. Siapa saja dapat memanggil `sign(message)`; dinding pesan akan terisi secara langsung (live), lengkap dengan tautan transaksi ke Snowtrace jika tersedia. Setiap entri bersifat permanen, dapat dibaca oleh publik, dan dimiliki oleh dompet yang menulisnya. Tidak ada fungsi admin yang dapat mengedit atau menghapusnya.

Kontraknya adalah [`Guestbook.sol`](../assets/Guestbook.sol). Proyek lengkap (kontrak Foundry, pengujian, skrip deploy, dan aplikasi Next.js) berada di [repositori kode](https://github.com/ahmedali8/avalancheteam1-builders-brunch-workshops/tree/main/packages/guestbook):

```text
packages/guestbook/
├── contracts/     Foundry: Solidity 0.8.36, forge-std, dependensi yang dikelola bun
└── app/           Next.js + wagmi + RainbowKit + viem + Tailwind + Biome
```

## Tujuan Pembelajaran

- Membaca kontrak kecil yang menyimpan data milik pengguna dan memancarkan event pada setiap penulisan.
- Menguji, men-deploy, dan memverifikasi kontrak di Fuji dengan Foundry, tanpa menyimpan private key dalam teks biasa di disk.
- Menghubungkan aplikasi Next.js ke kontrak dengan wagmi dan RainbowKit.
- Membangun feed live dari pembacaan berhalaman (paginated read) ditambah langganan event, tanpa indexer.

## Prasyarat

- Telah menyelesaikan [Getting Started with Avalanche](../../getting-started/en/README.md) (dalam bahasa Inggris): dompet di Fuji dengan AVAX uji coba.
- Dompet **sementara (throwaway)** yang didanai dari [faucet Fuji](https://go.team1.network/faucet). Faucet memberikan satu klaim per akun per 24 jam, jadi jika Anda sudah mengklaim hari ini, kirimkan saja sedikit AVAX uji coba dari dompet Getting Started Anda. Jangan pernah menggunakan dompet yang berisi dana asli dalam workshop.
- [Foundry](https://getfoundry.sh) (`forge`, `cast`): `curl -L https://getfoundry.sh/install | bash`, lalu buka terminal baru dan jalankan `foundryup`
- [Bun](https://bun.com/docs/installation): `curl -fsSL https://bun.sh/install | bash`
- [just](https://just.systems/man/en/packages.html), task runner untuk kontrak: `brew install just` di macOS, `apt install just` di Debian 13 atau Ubuntu 24.04, atau `cargo install just`

## Workshop

### Bagian 1: Baca kontrak

Buka [`Guestbook.sol`](../assets/Guestbook.sol). Kontrak ini memiliki tiga bagian:

- **Storage.** Sebuah struct `Entry` (`signer`, `message`, `timestamp`) di dalam array privat. `signer` adalah `msg.sender`, inilah yang membuat setiap entri dimiliki oleh dompetnya.
- **`sign(string message)`.** Menolak pesan kosong dan pesan yang melebihi `MAX_MESSAGE_LENGTH` (280 byte), menambahkan entri, dan memancarkan event `Signed`. Batas panjang ini membatasi gas per pemanggilan.
- **Pembacaan.** `total()` untuk penghitung jumlah entri, dan `getEntries(offset, limit)` yang mengembalikan halaman dengan urutan terbaru terlebih dahulu. Paginasi menjaga setiap pembacaan tetap terbatas seberapa besar pun dinding pesan berkembang.

Perhatikan apa yang tidak ada: tidak ada owner, tidak ada `delete`, tidak ada upgrade. Tidak seorang pun, termasuk deployer, dapat mengubah entri setelah ditulis.

### Bagian 2: Ambil kode dan jalankan pengujian

Perintah Bun ini menginstal dependensi workspace dan mengunci aplikasi Guestbook ke Next.js 16.5.3, yang menyertakan [perbaikan keamanan Desember](https://nextjs.org/blog/december-2026-security-release).

```sh
git clone https://github.com/ahmedali8/avalancheteam1-builders-brunch-workshops
cd avalancheteam1-builders-brunch-workshops
bun add --cwd packages/guestbook/app --exact next@16.5.3 --ignore-scripts
cd packages/guestbook/contracts
just test                      # 7 pengujian, semuanya lulus
```

Bun juga menginstal dependensi Solidity. Foundry mencari `forge-std/` di `node_modules` menggunakan pengaturan pada `foundry.toml` dan `remappings.txt`.

### Bagian 3: Deploy ke Fuji

Impor kunci sementara Anda ke keystore terenkripsi milik Foundry agar tidak pernah tertulis ke `.env` atau repositori:

```sh
just wallet-import             # tempel kunci sekali, atur kata sandi
cp .env.example .env           # atur DEPLOYER_ADDRESS ke alamat yang ditampilkan wallet-import
```

`.env` hanya menyimpan nilai publik: `FUJI_RPC_URL` (endpoint publik dapat digunakan) dan `DEPLOYER_ADDRESS`. File ini diabaikan oleh git.

Simulasikan, lalu lakukan deploy:

```sh
just deploy-fuji               # simulasi (dry run), tidak ada transaksi yang dikirim
just deploy-fuji-live          # menampilkan "Guestbook deployed at: 0x…"
```

Salin alamat yang ditampilkan. Aplikasi membutuhkannya.

Verifikasi kode sumber di Snowtrace agar siapa pun dapat membaca apa yang akan mereka tanda tangani. Snowtrace didukung oleh Routescan, yang tidak memerlukan API key:

```sh
just verify-fuji 0xAlamatAnda
```

Verifikasi sengaja dijadikan langkah terpisah. Menggabungkan `--verify` ke dalam perintah deploy akan membuat API explorer yang tidak stabil menggagalkan resep meskipun kontrak sudah berada di chain.

Repositori ini mengompilasi dengan Solidity 0.8.36 dan `evm_version = "prague"`. C-Chain menjalankan Cancun. Untuk kontrak ini, `prague` dikompilasi menjadi bytecode yang sama dengan `cancun`, jadi kontrak yang di-deploy aman. Namun, `forge test` kemudian mensimulasikan fork yang tidak dijalankan Fuji, sehingga angka gas lokal bisa berbeda dari Fuji. Jika Anda ingin angkanya cocok, atur `evm_version = "cancun"` di `foundry.toml`.

### Bagian 4: Jalankan aplikasi

```sh
cd ../app
cp .env.local.example .env.local   # ganti nilai bawaan NEXT_PUBLIC_GUESTBOOK_ADDRESS_FUJI dengan alamat Anda
bun run dev                        # http://localhost:3000
```

File contoh berisi alamat kontrak milik penulis. Jika Anda membiarkannya, Anda akan menandatangani buku tamu penulis, bukan milik Anda.

Hubungkan dompet (Core atau MetaMask), ketik pesan, lalu klik **Sign**. Entri akan muncul di dinding setelah tanda terima dikonfirmasi, biasanya dalam beberapa detik di Fuji. Jika tautan transaksi muncul, klik untuk membuka Snowtrace. Jika tautan tidak ada, cari alamat kontrak Anda di [Snowtrace](https://testnet.snowtrace.io) dan buka transaksi dari daftarnya.

Feed ini tidak menggunakan indexer. Ia membaca `getEntries` secara langsung dan memantau event `Signed` untuk pembaruan langsung. Tautan transaksi berasal dari pemindaian log `Signed` sepanjang 2000 blok, karena sebuah kontrak tidak dapat mengembalikan hash transaksinya sendiri. Entri yang lebih lama dari itu ditampilkan tanpa tautan. RPC publik Fuji saat ini membatasi `eth_getLogs` hingga 100 blok (diperiksa pada 2026-12-09), sehingga dengan endpoint tersebut pemindaian gagal dan tidak ada entri yang mendapatkan tautan. Dinding pesan sendiri tetap berfungsi. Untuk mendapatkan tautan, atur `NEXT_PUBLIC_FUJI_RPC_URL` di `.env.local` ke URL RPC yang aman untuk browser, mengizinkan kueri log 2000 blok, dan tidak berisi kredensial rahasia.

**Fasilitator:** Sejak upgrade Helicon (September 2026, ACP-194), C-Chain menerima blok terlebih dahulu lalu mengeksekusinya segera setelah itu. Tanda terima muncul setelah blok dieksekusi, jadi dinding pesan tetap diperbarui dalam hitungan detik. Tag blok `finalized` sekarang tertinggal dari `latest` minimal 5 detik.

### Bagian 5: Tanda tangani bersama

Bagikan URL aplikasi (atau kode QR) ke ruangan dan minta semua orang menandatangani dari dompet mereka masing-masing. Lihat feed terisi secara langsung, dan buka tautan transaksi yang tersedia di Snowtrace untuk melihat siapa menandatangani apa. Jika tautan tidak tersedia, cari alamat kontraknya di sana.

### Opsional: Jalankan secara lokal di anvil

Tanpa faucet, tanpa testnet. Dua terminal di dalam `contracts/`:

```sh
just anvil                     # terminal 1: node lokal, chain id 31337, waktu blok 1 detik
just deploy-local              # terminal 2: deploy menggunakan akun dev publik #0 milik anvil
```

Pada anvil yang baru dimulai, alamatnya adalah `0x5FbDB2315678afecb367f032d93F642f64180aa3`. Masukkan ke `.env.local` sebagai `NEXT_PUBLIC_GUESTBOOK_ADDRESS_LOCAL`, lalu arahkan dompet Anda ke `http://127.0.0.1:8545` (chain id `31337`). Untuk memeriksa kontrak tanpa aplikasi, jalankan `just smoke-local 0x5FbDB2315678afecb367f032d93F642f64180aa3`.

## Latihan

1. **Uji kesalahan.** Panggil `sign("")` dengan `cast send` dan baca revert `InvalidMessageLength`.
2. **Paginasi.** Panggil `getEntries` dengan `cast call` menggunakan nilai `offset` dan `limit` yang berbeda-beda. Apa yang dikembalikannya ketika `offset` melewati batas akhir?
3. **Tantangan tambahan.** Tambahkan fitur `tip` agar penanda tangan dapat menyertakan AVAX pada entri mereka. Risiko baru apa yang muncul ketika kontrak menyimpan dana?

## Langkah Selanjutnya

- Bandingkan ini dengan [Build Your First dApp](../../build-your-first-dapp/en/README.md) (dalam bahasa Inggris), yang memanggil kontrak dari satu halaman HTML tanpa framework.
- Tambahkan indexer setelah dinding pesan melampaui jendela log 2000 blok.

## Sumber Daya

- [Repositori kode](https://github.com/ahmedali8/avalancheteam1-builders-brunch-workshops/tree/main/packages/guestbook)
- [Buku Foundry](https://getfoundry.sh)
- [Dokumentasi wagmi v2](https://2.x.wagmi.sh) (aplikasi menggunakan wagmi 2, karena RainbowKit 2 memerlukannya; wagmi.sh sekarang mendokumentasikan v3)
- [Dokumentasi RainbowKit](https://rainbowkit.com/docs/introduction)
- [Snowtrace testnet](https://testnet.snowtrace.io)
- [Faucet Fuji](https://go.team1.network/faucet)
- [Dokumentasi Avalanche](https://go.team1.network/docs)
