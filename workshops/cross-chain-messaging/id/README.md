# Pesan Lintas-Chain Antar Dua L1

## Ringkasan

Jalankan dua Avalanche L1 di laptop Anda dan buat salah satunya mengirim pesan ke yang lain melalui Avalanche Interchain Messaging (ICM). Pertama hanya dengan CLI, lalu menggunakan kontrak Sender dan Receiver kita sendiri. Setelah itu, coba palsukan pengiriman pesan, dan lihat mengapa hanya Messenger yang layak dipercaya.

Kontraknya berada di [`assets/`](../assets/): [`Sender.sol`](../assets/Sender.sol), [`Receiver.sol`](../assets/Receiver.sol), dan salinan minimal dari dua antarmuka ICM yang digunakan di [`assets/icm/`](../assets/icm/). Proyek lengkap (pengujian, justfile dengan versi yang dikunci) dan slide tersedia di [repositori kode](https://github.com/ahmedali8/avalancheteam1-builders-brunch-workshops/tree/main/packages/cross-chain-messaging/two-local-l1s).

## Tujuan Pembelajaran

- Menjalankan dua Avalanche L1 lokal dengan ICM aktif menggunakan avalanche-cli.
- Mengirim pesan lintas-chain dengan CLI, lalu dari kontrak Anda sendiri.
- Menjelaskan alur perjalanan sebuah pesan: pesan Warp, tanda tangan BLS validator, relayer, Messenger tujuan.
- Menjelaskan mengapa receiver hanya boleh menerima pesan dari Messenger, serta apa yang bisa dan tidak bisa dilakukan oleh relayer.

## Prasyarat

- Telah menyelesaikan [Getting Started](../../getting-started/en/README.md) (dalam bahasa Inggris).
- [avalanche-cli](https://github.com/ava-labs/avalanche-cli/releases/tag/v1.9.7) v1.9.7.
- [Foundry](https://book.getfoundry.sh) v1.9.0, [Bun](https://bun.com/docs/installation), dan [just](https://just.systems/man/en/packages.html).
- `jq`, `curl`, dan `gpg`.

Diuji di macOS (Apple Silicon). Justfile mengunci komponen lainnya:

| Komponen | Versi | Alasan memilih versi ini |
| --- | --- | --- |
| AvalancheGo | v1.14.2 | versi terbaru yang dapat berkomunikasi dengan relayer dan signature aggregator macOS |
| Subnet-EVM | v1.14.2 | kini dirilis bersama AvalancheGo sehingga versinya selaras |
| ICM relayer | v1.7.4 | v1.7.5 menolak konfigurasi yang ditulis avalanche-cli; v1.8+ tidak memiliki build macOS |
| Signature aggregator | v0.5.4 | v0.6+ tidak memiliki build macOS dan menargetkan AvalancheGo v1.15 |
| ICM Messenger | v1.0.0 | versi kanonik, berada di alamat yang sama pada setiap chain |

avalanche-cli berada dalam mode pemeliharaan (maintenance mode) sejak Desember 2025. Alat ini masih hanya mengenali repositori Subnet-EVM mandiri yang lama, sehingga `just vm` mengunduh Subnet-EVM dari rilis AvalancheGo, memeriksa tanda tangan Ava Labs di atasnya, dan `l1-up` mengarahkan kedua L1 ke biner tersebut.

## Workshop

### Bagian 1: Ambil kode dan jalankan dua L1

> **Gunakan lingkungan macOS sementara**, seperti akun pengguna baru atau VM. `just l1-up` dapat menimpa konfigurasi `chainA` dan `chainB` yang sudah ada. Semua L1 lokal berbagi satu jaringan per pengguna mesin, termasuk L1 dari lab lain. `l1-stop` dan `l1-start` menjeda dan melanjutkan semua L1 pada jaringan itu, sedangkan `l1-reset` menghapus seluruh state lokalnya. Lihat [Merawat chain](#merawat-chain).

```sh
git clone https://github.com/ahmedali8/avalancheteam1-builders-brunch-workshops
cd avalancheteam1-builders-brunch-workshops
bun install                    # satu instalasi di root mencakup setiap package
cd packages/cross-chain-messaging/two-local-l1s
just test                      # Sender dan Receiver terhadap Messenger tiruan
just l1-up                     # sekitar tiga menit
```

`l1-up` membuat `chainA` (EVM chain ID 1001, token AAA) dan `chainB` (1002, BBB), keduanya dengan `--icm`, dan men-deploy-nya ke satu jaringan lokal. Pada setiap deploy, CLI juga:

- men-deploy ICM Messenger dan Registry ke L1 (dan ke C-Chain, sekali saja);
- (me)mulai ulang ICM relayer lokal yang memantau setiap L1 di jaringan, dan mendanainya.

Messenger ditempatkan di `0x253b2784c75e510dD0fF1da844684a1aC0aa5fcf` pada setiap chain. Kontrak ini di-deploy dari transaksi yang telah ditandatangani sebelumnya (metode Nick), sehingga deployer, nonce, dan alamatnya cocok di mana saja.

```sh
just l1-rpc                    # RPC URL masing-masing chain
just ids                       # blockchain ID 32-byte masing-masing chain, dari precompile Warp
just messenger                 # kode Messenger, pada alamat yang sama di kedua chain
```

Blockchain ID dibuat saat waktu deploy, sehingga berubah setiap kali Anda menjalankan `just l1-reset`.

### Bagian 2: Mengirim pesan, hanya dengan CLI

```sh
just ping                              # chainA → chainB
just ping chainB chainA "hello back"   # dan sebaliknya
just relayer-logs                      # pantau relayer mengambil dan mengirim pesan
```

`ping` membungkus perintah `avalanche interchain messenger sendMsg`. Perintah ini memerlukan `--genesis-key`, yang sudah disertakan oleh resep tersebut. Tanpa flag itu, CLI akan berhenti pada prompt kunci interaktif. Pesan tiba dalam waktu sekitar dua detik.

### Bagian 3: Kontrak kita sendiri

[`Sender.sol`](../assets/Sender.sol) berada di chain A dan menyerahkan sebuah string ke Messenger. [`Receiver.sol`](../assets/Receiver.sol) berada di chain B dan menyimpan pesan terakhir, tetapi hanya jika Messenger yang menjadi pemanggilnya.

```sh
just deploy-receiver           # di chain B: catat alamatnya sebagai R
just deploy-sender             # di chain A: catat alamatnya sebagai S
just send $S $R "gm chain B"
just read $R                   # sekitar dua detik kemudian
```

`read` menampilkan pesan, blockchain ID sumber (milik chain A), dan pengirim asal (`originSender`). Nilai itu adalah kontrak Sender, bukan akun yang memanggilnya.

### Bagian 4: Coba palsukan pengiriman

```sh
just forge-delivery $R
```

Perintah ini memanggil `receiveTeleporterMessage` secara langsung dengan mengklaim berasal dari chain A. Transaksi akan di-revert dengan `OnlyMessenger`. Hanya Messenger yang menyerahkan pesan yang telah diverifikasi oleh chain terhadap validator chain A, sehingga hanya kontrak itulah pemanggil yang layak dipercaya.

Receiver ini sengaja melewati pemeriksaan berikutnya: ia menerima pesan dari *kontrak mana pun* di *chain mana pun*. Kode produksi juga harus memeriksa `sourceBlockchainID` dan `originSenderAddress` terhadap chain dan kontrak yang diharapkan.

### Cara kerjanya

1. `Sender.send` memanggil `sendCrossChainMessage` pada Messenger chain A.
2. Messenger memancarkan pesan Warp melalui precompile Warp (`0x0200…0005`).
3. Relayer mengumpulkan tanda tangan BLS atas pesan tersebut dari validator chain A dan menggabungkannya menjadi satu.
4. Relayer mengirimkan pesan dan tanda tangan ke Messenger chain B, dikemas di dalam access list transaksi. Sebelum blok dijalankan, chain B memeriksa bahwa validator yang memegang setidaknya 67% stake chain A telah menandatangani, menggunakan kunci BLS yang dicatat P-Chain untuk mereka. Messenger lalu memeriksa bahwa pesan berasal dari Messenger di alamatnya sendiri dan belum pernah diterima sebelumnya.
5. Messenger memanggil `Receiver.receiveTeleporterMessage`.

Relayer dapat menunda pesan atau membuangnya. Ia tidak dapat mengubah atau mengarang pesan baru, karena ia tidak dapat menghasilkan tanda tangannya.

### Merawat chain

`l1-stop`, `l1-start`, dan `l1-reset` memengaruhi seluruh jaringan lokal. `l1-reset` menjalankan `avalanche network clean`, yang menghentikan jaringan dan menghapus state dari **setiap** L1 lokal yang di-deploy di dalamnya, termasuk yang berasal dari lab lain. Jalankan perintah ini hanya di lingkungan sementara di mana tidak ada hal lain di jaringan lokal yang penting bagi Anda.

```sh
just l1-stop                   # jeda, menyimpan state
just l1-start                  # lanjutkan
just l1-reset                  # hapus jaringan lokal dan mulai ulang kedua chain dari awal
```

## Sumber Daya

- [Slide](https://github.com/ahmedali8/avalancheteam1-builders-brunch-workshops/blob/main/packages/cross-chain-messaging/two-local-l1s/builders-brunch-20261104.pdf)
- [Repositori kode](https://github.com/ahmedali8/avalancheteam1-builders-brunch-workshops/tree/main/packages/cross-chain-messaging/two-local-l1s)
- [Kontrak ICM (ava-labs/icm-services)](https://github.com/ava-labs/icm-services/tree/main/icm-contracts)
- [avalanche-cli](https://github.com/ava-labs/avalanche-cli/releases/tag/v1.9.7)
- [Dokumentasi Avalanche](https://go.team1.network/docs)
- [Buku Foundry](https://book.getfoundry.sh)
