# Halo, Interchain: Pesan Lintas-Chain Pertama Anda

## Ringkasan

Sebuah Avalanche L1 adalah chain-nya sendiri, dengan validator dan token gas sendiri. Dengan sendirinya, ia tidak dapat melihat C-Chain, dan C-Chain tidak dapat melihatnya. Interchain Messaging (ICM) adalah bagian dari Avalanche yang memungkinkan keduanya berkomunikasi. Fitur ini dibangun langsung ke dalam jaringan, sehingga tidak ada perusahaan bridge pihak ketiga yang memegang kunci.

Dalam workshop ini, Anda menjalankan sebuah L1 di laptop Anda, men-deploy satu kontrak di C-Chain dan satu lagi di L1 Anda, lalu mengirim string `hello` dari yang pertama ke yang kedua. Setelah itu, Anda menelusuri pesan tersebut melalui setiap langkah, dan mencoba tiga cara untuk merusaknya. Setiap langkah adalah satu perintah beserta output yang seharusnya muncul di bawahnya.

Ini adalah mekanisme yang sama yang digunakan [Tesseract](https://build.avax.network/integrations/tesseract), sebuah platform perdagangan, untuk menghubungkan likuiditas di C-Chain dengan likuiditas di L1. Bridge token pada dasarnya adalah pesan yang memuat sebuah angka jumlah. Pahami bagaimana string biasa berpindah, maka seluruh stack interchain lainnya (transfer token, panggilan lintas-chain) adalah hal yang sama dengan payload berbeda.

## Tujuan Pembelajaran

- Menjelaskan dengan bahasa sederhana empat langkah pesan ICM: tanda tangan (sign), kumpulkan (collect), kirim (deliver), dan verifikasi (verify).
- Menjalankan L1 lokal dengan ICM dan relayer menggunakan avalanche-cli.
- Mengirim pesan dari C-Chain ke L1 menggunakan `TeleporterMessenger`, dan menerimanya dengan `receiveTeleporterMessage`.
- Menulis tiga pemeriksaan yang dibutuhkan setiap receiver, dan menunjukkan apa yang terjadi jika sebuah pemeriksaan gagal.
- Menjelaskan apa yang bisa dilakukan relayer (menunda atau membuang pesan) dan apa yang tidak bisa dilakukannya (mengubah pesan).

## Prasyarat

- Telah menyelesaikan [Build Your First dApp](../../build-your-first-dapp/en/README.md) (dalam bahasa Inggris). Anda harus nyaman menggunakan `forge create`, `cast send`, dan `cast call`.
- macOS atau Linux. avalanche-cli tidak berjalan langsung di Windows, tetapi berjalan baik di dalam WSL, sistem Linux bawaan Windows. Pengguna Windows: ikuti [Khusus Windows: siapkan WSL terlebih dahulu](#khusus-windows-siapkan-wsl-terlebih-dahulu) di awal Bagian 2.
- [Foundry](https://getfoundry.sh). Diuji dengan versi 1.10.1.
- [jq](https://jqlang.org/download/): `brew install jq` di macOS, `sudo apt install jq` di Ubuntu dan WSL.
- Setidaknya 2 GB ruang disk kosong, untuk AvalancheGo dan data jaringan lokal.

Tidak perlu AVAX uji coba dan tidak perlu faucet. Semuanya berjalan di mesin Anda.

**Fasilitator:** Bagian 2 mengunduh avalanche-cli dan AvalancheGo. Minta peserta menyelesaikan Bagian 2 sebelum sesi dimulai, atau 15 menit pertama akan habis untuk Wi-Fi yang lambat. Pengguna Windows paling membutuhkannya: instalasi WSL membutuhkan restart, dan Anda tentu tidak ingin 20 laptop reboot di tengah sesi.

## Workshop

### Bagian 1: Bagaimana sebuah pesan berpindah (10 menit)

Dua chain, dua kontrak, dan tiga perantara di tengah:

| Komponen | Lokasi | Fungsi |
|---|---|---|
| `HelloSender` | C-Chain | Kontrak Anda. Menyerahkan pesan ke messenger. |
| `TeleporterMessenger` | Kedua chain, alamat yang sama | Kontrak ICM. Memberi nomor setiap pesan, mengirim dan menerimanya. |
| Validator | Chain sumber | Masing-masing menandatangani pesan dengan kunci BLS-nya (BLS adalah skema tanda tangan yang menggabungkan banyak tanda tangan menjadi satu). |
| Relayer | Program biasa, dijalankan siapa saja | Mengumpulkan tanda tangan dan mengirim pesan ke chain lain. |
| `HelloReceiver` | L1 Anda | Kontrak Anda. Menerima pesan dan menyimpannya. |

Perjalanan ini memiliki empat langkah. [Dokumentasi resmi](https://build.avax.network/docs/cross-chain/avalanche-warp-messaging/overview) menyebutnya penandatanganan (signing), agregasi (aggregation), pengiriman (delivery), dan verifikasi (verification):

1. **Sign (tanda tangan).** Transaksi Anda di C-Chain memancarkan pesan. Validator C-Chain (validator Primary Network) menandatanganinya.
2. **Collect (kumpulkan).** Relayer meminta tanda tangan dari validator dan menggabungkannya menjadi satu tanda tangan BLS, yang tetap pendek berapa pun jumlah validator yang menandatangani.
3. **Deliver (kirim).** Relayer mengirim transaksi di L1 Anda yang membawa pesan dan tanda tangan gabungan. Relayer membayar gas-nya.
4. **Verify (verifikasi).** L1 Anda memeriksa tanda tangan terhadap daftar validator yang dibacanya dari P-Chain. Jika validator yang memegang setidaknya 67% stake telah menandatangani, pesan dianggap asli dan messenger memanggil receiver Anda.

Hal yang perlu diingat: relayer adalah layanan pengiriman, bukan hakim. Ia bisa lambat. Ia bisa menolak mengirim. Ia tidak bisa mengubah pesan, karena tanda tangannya tidak akan cocok lagi.

Catatan soal nama. Dokumentasi kini menggunakan "ICM" untuk protokolnya (dulu disebut Avalanche Warp Messaging, AWM) dan "kontrak ICM" untuk kontraknya. Kontraknya sendiri masih bernama `TeleporterMessenger` dan `ITeleporterReceiver`, jadi Anda akan melihat kedua istilah tersebut.

### Bagian 2: Instal peralatan (15 menit, lakukan sebelum sesi)

#### Khusus Windows: siapkan WSL terlebih dahulu

Di macOS atau Linux, lewati langsung ke [avalanche-cli](#avalanche-cli) di bawah.

avalanche-cli hanya memiliki build untuk macOS dan Linux. Di Windows, Anda menginstal WSL (Windows Subsystem for Linux), yang menjalankan Ubuntu sungguhan di dalam Windows, dan mengerjakan seluruh workshop di terminalnya. Anda memerlukan Windows 10 versi 2004 (build 19041) atau lebih baru, atau Windows 11.

**1. Instal WSL.** Klik kanan PowerShell, pilih **Run as administrator**, lalu jalankan:

```powershell
wsl --install
```

Ini menginstal WSL 2 dengan Ubuntu sebagai bawaan. Restart komputer Anda setelah selesai.

Jika perintah hanya menampilkan teks bantuan, jalankan `wsl --list --online` untuk melihat sistem yang tersedia, lalu `wsl --install -d Ubuntu`. Jika unduhan tertahan di 0.0%, gunakan `wsl --install --web-download -d Ubuntu`.

**2. Buka Ubuntu.** Ketik "Ubuntu" di menu Start. Peluncuran pertama membongkar file selama satu menit, lalu meminta Anda membuat username dan password Linux. Keduanya terpisah dari login Windows Anda. Anda memerlukan password untuk `sudo`, dan layar tidak menampilkan karakter apa pun saat mengetik. Itu normal.

**3. Instal paket dasar** di dalam Ubuntu:

```sh
sudo apt update && sudo apt install -y curl git jq
```

**4. Bekerja di folder home Linux Anda.** Jalankan `cd ~` dan simpan file workshop di sana, bukan di bawah `/mnt/c/...` (drive Windows Anda). Saran Microsoft sendiri: "Untuk kecepatan performa tercepat, simpan file Anda di sistem file WSL jika Anda bekerja di command line Linux." Jaringan Avalanche lokal menulis banyak file kecil, jadi ini sangat berpengaruh.

Mulai dari sini, setiap perintah dalam workshop ini dijalankan di terminal Ubuntu, bukan di PowerShell. Shell Ubuntu adalah bash, jadi ketika sebuah langkah meminta menambahkan baris ke `~/.bashrc`, file itulah yang Anda edit.

#### avalanche-cli

**avalanche-cli** menjalankan jaringan Avalanche lengkap di laptop Anda, membuat L1 Anda, men-deploy kontrak ICM ke sana, dan menyalakan relayer. Instal versi 1.9.7:

```sh
curl -sSfL https://raw.githubusercontent.com/ava-labs/avalanche-cli/main/scripts/install.sh | sh -s -- v1.9.7
export PATH=~/bin:$PATH
avalanche --version
```

```text
avalanche version 1.9.7
```

Tambahkan baris `export PATH` ke `~/.zshrc` atau `~/.bashrc` Anda agar tetap berlaku di terminal baru.

Di macOS, installer juga menambahkan dua baris tab-completion ke `~/.zshrc`. Jika saat membuka terminal muncul `command not found: compinit`, berarti zsh belum memuat perintah itu. Itu tidak berbahaya, dan perbaikan satu baris ini mengatasinya:

```sh
sed -i '' 's|^rm -f ~/.zcompdump; compinit|autoload -Uz compinit; rm -f ~/.zcompdump; compinit|' ~/.zshrc
```

Perlu diketahui: sejak Desember 2025, avalanche-cli berada dalam mode pemeliharaan (maintenance mode). Alat ini masih berfungsi, dan menjadi satu-satunya alat yang menyiapkan L1 lokal dengan ICM dan relayer dalam satu perintah, itulah mengapa workshop ini menggunakannya. Ia hanya menerima perbaikan keamanan, dan halamannya telah dihapus dari dokumentasi Avalanche pada Oktober 2026. Jika Anda menemukan tutorial ICM lama yang menggunakan `avalanche teleporter msg`, tutorial tersebut sudah usang.

**Foundry**, jika Anda belum memilikinya dari workshop sebelumnya:

```sh
curl -L https://foundry.paradigm.xyz | bash
```

Installer meletakkan `foundryup` di `~/.foundry/bin` tetapi tidak menambahkan folder tersebut ke PATH Anda. Tambahkan sendiri (gunakan `~/.bashrc` alih-alih `~/.zshrc` di Linux dan WSL), lalu instal peralatannya:

```sh
echo 'export PATH="$PATH:$HOME/.foundry/bin"' >> ~/.zshrc
source ~/.zshrc
foundryup
forge --version
```

**File workshop.** Ambil kontrak dari repositori ini:

```sh
git clone --depth 1 https://github.com/avalancheteam1/workshops.git
cp -r workshops/workshops/hello-interchain/assets hello-interchain
cd hello-interchain
forge build
```

```text
Compiler run successful!
```

Sekarang Anda memiliki tiga kontrak di dalam `src/`: [HelloSender.sol](../assets/src/HelloSender.sol), [HelloReceiver.sol](../assets/src/HelloReceiver.sol), dan [ITeleporter.sol](../assets/src/ITeleporter.sol), yang mendeklarasikan dua fungsi ICM yang Anda panggil. [foundry.toml](../assets/foundry.toml) mengunci Solidity 0.8.24 dan versi EVM `shanghai`, target yang sama dengan kompilasi kontrak ICM itu sendiri.

### Bagian 3: Luncurkan L1 Anda (10 menit)

```sh
avalanche blockchain create hello --evm --proof-of-authority \
  --validator-manager-owner 0x8db97C7cEcE249c2b98bDC0226Cc4C2A57BF52FC \
  --proxy-contract-owner 0x8db97C7cEcE249c2b98bDC0226Cc4C2A57BF52FC \
  --test-defaults --icm --evm-chain-id 2468 --evm-token HELLO
```

Perintah ini menulis konfigurasi untuk sebuah L1 bernama `hello`: EVM, chain ID 2468, token gas HELLO, ICM aktif. Belum ada yang berjalan.

Alamat `0x8db9…52FC` adalah "ewoq", kunci uji coba yang diketahui setiap pengembang Avalanche. Private key-nya publik, sehingga hanya aman di jaringan lokal. `--test-defaults` memberinya 1.000.000 HELLO di L1 Anda, dan C-Chain lokal memberinya AVAX. Anda menggunakannya untuk semua transaksi hari ini.

Sekarang jalankan:

```sh
avalanche blockchain deploy hello --local
```

Proses ini memakan waktu satu atau dua menit. Pada output, cari baris-baris ini:

```text
ICM Messenger successfully deployed to ...
ICM Registry successfully deployed to ...
✓ ICM is successfully deployed
...
✓ Relayer is successfully deployed
...
✓ L1 is successfully deployed on Local Network
```

Satu perintah melakukan banyak hal. Ia menjalankan jaringan Avalanche lokal dengan C-Chain sendiri, membuat L1 Anda dan validatornya, men-deploy `TeleporterMessenger` dan registry di **kedua** chain, serta menyalakan relayer yang memantau keduanya. Di jaringan sungguhan, masing-masing adalah pekerjaan terpisah.

> **Jaringan lokal digunakan bersama.** avalanche-cli menjalankan satu jaringan lokal per pengguna di mesin Anda. Setiap L1 lokal yang pernah Anda deploy berada di dalamnya. `avalanche network clean` menghapus semuanya. Jika Anda mengikuti [workshop lelang tawaran tertutup berizin](../../sealed-bid-auctions-permissioned/en/README.md) (dalam bahasa Inggris), chain-nya berada di jaringan yang sama.

### Bagian 4: Kumpulkan alamat (5 menit)

Kontrak Anda perlu mengetahui di mana setiap komponen berada. Cetak detail C-Chain:

```sh
avalanche primary describe --local
```

Salin nilai `BlockchainID (HEX)`. Lalu cetak detail L1 Anda:

```sh
avalanche blockchain describe hello
```

Salin `BlockchainID (HEX)` dan `RPC Endpoint` dari output ini. Endpoint RPC mengarah ke node L1 Anda sendiri, biasanya pada port 9654, bukan port 9650 milik C-Chain. Sekarang atur di terminal Anda:

```sh
export PK=0x56289e99c94b6912bfc12adc093c9b51124f0dc54ac7a766b2bc5ccf558d8027   # ewoq, hanya lokal
export MESSENGER=0x253b2784c75e510dD0fF1da844684a1aC0aa5fcf
export C_RPC=http://127.0.0.1:9650/ext/bc/C/rpc
export L1_RPC=<RPC Endpoint milik hello>
export C_ID=<BlockchainID (HEX) milik C-Chain>
export L1_ID=<BlockchainID (HEX) milik hello>
```

Variabel-variabel ini hanya hidup di jendela terminal ini. Jika Anda membuka tab baru, semuanya hilang dan perintah akan gagal dengan `a value is required for '--rpc-url'`. Jalankan kembali seluruh blok di jendela baru, ditambah `SENDER` dan `RECEIVER` setelah Anda mendapatkannya di Bagian 5.

Ada dua jenis chain ID yang mudah tertukar. EVM chain ID (`2468`) adalah yang dipakai dompet untuk menandatangani transaksi. Blockchain ID adalah ID 32-byte yang diberikan P-Chain kepada chain Anda saat dibuat. ICM mengalamatkan chain menggunakan blockchain ID.

Periksa bahwa kedua chain merespons dan messenger berada di sana:

```sh
cast chain-id --rpc-url $C_RPC
cast chain-id --rpc-url $L1_RPC
cast code $MESSENGER --rpc-url $L1_RPC | head -c 20; echo
```

```text
1337
2468
0x6080...
```

`1337` adalah C-Chain lokal yang dijalankan avalanche-cli (baris `EVM Chain ID` pada `primary describe`). Baris terakhir adalah awal bytecode messenger: string heksadesimal panjang yang dipotong di sini. Jika hanya mencetak `0x`, berarti tidak ada kontrak di alamat tersebut dan ICM belum ter-deploy di L1 Anda. Ulangi Bagian 3.

Messenger memiliki alamat yang sama di setiap chain. Ia di-deploy dengan trik tertentu (transaksi sekali pakai yang ditandatangani oleh kunci sementara) yang menghasilkan alamat sama di mana pun, sehingga kontrak tidak pernah membutuhkan tabel pencarian.

### Bagian 5: Deploy kedua kontrak (10 menit)

Sender diletakkan di C-Chain:

```sh
forge create src/HelloSender.sol:HelloSender --rpc-url $C_RPC --private-key $PK --broadcast
```

```text
Deployer: 0x8db97C7cEcE249c2b98bDC0226Cc4C2A57BF52FC
Deployed to: 0x...
Transaction hash: 0x...
```

```sh
export SENDER=<alamat "Deployed to">
```

Receiver diletakkan di L1 Anda. Ia perlu tahu chain mana dan kontrak mana yang harus dipercaya, jadi Anda meneruskan keduanya ke constructor-nya. `--constructor-args` harus diletakkan paling akhir di baris perintah:

```sh
forge create src/HelloReceiver.sol:HelloReceiver --rpc-url $L1_RPC --private-key $PK --broadcast \
  --constructor-args $C_ID $SENDER
```

```sh
export RECEIVER=<alamat "Deployed to">
```

Buka [HelloReceiver.sol](../assets/src/HelloReceiver.sol) dan baca `receiveTeleporterMessage`. Fungsi ini melakukan tiga pemeriksaan sebelum menyimpan apa pun:

1. `msg.sender == MESSENGER`: hanya messenger yang boleh memanggilnya.
2. `sourceBlockchainID == trustedSourceChain`: pesan berasal dari C-Chain.
3. `originSenderAddress == trustedSender`: dan dari `HelloSender` Anda, bukan kontrak lain.

Messenger mengirimkan pesan untuk semua orang. Pemeriksaan 1 saja hanya berarti "ini lewat ICM", bukan "ini dari saya". Anda membutuhkan ketiganya. Bagian 8 menunjukkan alasannya.

### Bagian 6: Kirim hello (10 menit)

```sh
TX=$(cast send $SENDER "sendHello(bytes32,address,string)" $L1_ID $RECEIVER "hello from the C-Chain" \
  --rpc-url $C_RPC --private-key $PK --json | jq -r .transactionHash)
echo $TX
```

Itu adalah transaksi C-Chain biasa. Sender Anda memanggil messenger, messenger memancarkan pesan, dan di situlah bagian Anda berakhir. Tunggu sekitar lima detik, lalu baca receiver di chain seberang:

```sh
cast call $RECEIVER "lastMessage()(string)" --rpc-url $L1_RPC
cast call $RECEIVER "received()(uint256)" --rpc-url $L1_RPC
```

```text
"hello from the C-Chain"
1
```

Anda mengirim satu transaksi di C-Chain dan state di chain berbeda berubah. Tidak ada yang mengirim transaksi di L1 Anda dengan kunci Anda. Relayer-lah yang melakukannya.

Lihat apa yang diisi oleh [HelloSender.sol](../assets/src/HelloSender.sol):

| Kolom | Nilai | Alasan |
|---|---|---|
| `destinationBlockchainID` | `$L1_ID` | Chain tujuan |
| `destinationAddress` | `$RECEIVER` | Kontrak tujuan di chain tersebut |
| `feeInfo` | token `0x0`, jumlah `0` | Tip untuk relayer. Nol diizinkan: relayer ini milik Anda dan bekerja gratis. |
| `requiredGasLimit` | `200000` | Gas yang diterima receiver Anda di L1 |
| `allowedRelayerAddresses` | kosong | Relayer mana pun boleh mengirim |
| `message` | `abi.encode(text)` | Byte apa pun yang Anda inginkan. Receiver akan mendekodenya. |

### Bagian 7: Ikuti pesan (10 menit)

**Di C-Chain**, lihat daftar kontrak yang menulis log dalam transaksi Anda:

```sh
cast receipt $TX --rpc-url $C_RPC --json | jq -r '.logs[].address' | sort -u
```

```text
0x0200000000000000000000000000000000000005
0x253b2784c75e510dd0ff1da844684a1ac0aa5fcf
```

Dua kontrak menulis log. Tanpa `sort -u`, messenger bisa muncul dua kali: pada pesan pertama suatu chain, ia juga mencatat bahwa ia mencari tahu blockchain ID-nya sendiri.

`0x253b…5fcf` adalah messenger. `0x0200000000000000000000000000000000000005` adalah precompile Warp: kontrak yang dibangun ke dalam chain itu sendiri, dalam bahasa Go, pada alamat tetap. Log-nya adalah langkah 1 dari Bagian 1, yaitu pesan yang ditandatangani validator. Relayer memantau tepat log ini.

**Di L1 Anda**, temukan pengirimannya:

```sh
cast logs --rpc-url $L1_RPC --from-block 0 --address $MESSENGER "MessageExecuted(bytes32 indexed,bytes32 indexed)"
```

Satu log dikembalikan. Di bawah `decoded`, `param0` adalah ID pesan dan `param1` adalah blockchain ID sumber. Bandingkan `param1` dengan `echo $C_ID`: keduanya cocok. Kata `indexed` itu penting: tanpanya cast tetap menemukan log, tetapi memperingatkan bahwa ia tidak bisa mendekodenya. Salin `transactionHash` dari log itu dan tanyakan siapa pengirimnya:

```sh
cast tx <transactionHash> from --rpc-url $L1_RPC
```

Alamat itu bukan ewoq. Itu adalah kunci milik relayer sendiri, yang dibuat avalanche-cli dan didanai HELLO untuk gas. Langkah 3, pengiriman, dibayar oleh relayer.

Sekarang baca pengiriman yang sama dari sisi relayer:

```sh
avalanche interchain relayer logs --local --last 20
```

Keempat langkah dari Bagian 1 semuanya ada di sana secara berurutan: `Unpacked warp message` (ia menemukan log Anda di C-Chain, lengkap dengan alamat sender dan receiver Anda), `Created signed message` (ia mengumpulkan tanda tangan validator), `Sending transaction` lalu `Sent transaction` (dua baris berurutan, keduanya dari `senderAddress` miliknya sendiri yang baru saja ditampilkan `cast tx`), dan `Delivered message to destination chain`. Nilai `txID` cocok dengan `transactionHash` pada log `MessageExecuted`.

Anda mungkin juga melihat `⚠️ operation failed, retrying... error=not found` tepat setelah `Sent transaction`. Ini tidak berbahaya: relayer meminta receipt sesaat sebelum bloknya tersedia, lalu menemukannya pada percobaan berikutnya.

### Bagian 8: Coba merusaknya (15 menit)

Sebelum setiap pengujian, prediksi hasilnya: apakah akan gagal sebelum ada yang dikirim, gagal di L1, atau berhasil tanpa mengubah apa pun? Lalu jalankan.

**1. Lewati messenger.** Panggil receiver secara langsung, dengan chain ID dan sender yang benar sudah diisi. Prediksi dulu.

```sh
cast send $RECEIVER "receiveTeleporterMessage(bytes32,address,bytes)" \
  $C_ID $SENDER $(cast abi-encode "f(string)" "sneaky") \
  --rpc-url $L1_RPC --private-key $PK
```

```text
Error: Failed to estimate gas: ... execution reverted: only the messenger can deliver ...
```

cast mencoba panggilan saat mengestimasi gas, melihat revert, dan tidak pernah mengirim transaksi. Argumen hanyalah klaim. Satu-satunya hal yang tidak bisa dipalsukan pemanggil adalah `msg.sender`.

**2. Kirim melalui messenger, tetapi bukan dari sender Anda.** Kali ini ewoq memanggil messenger di C-Chain secara langsung, ditujukan ke receiver Anda. Pesan melewati ICM sungguhan, ditandatangani, dan dikirim. Prediksi dulu: apakah receiver akan menyimpan `fake hello`?

```sh
cast send $MESSENGER \
  "sendCrossChainMessage((bytes32,address,(address,uint256),uint256,address[],bytes))" \
  "($L1_ID,$RECEIVER,(0x0000000000000000000000000000000000000000,0),200000,[],$(cast abi-encode 'f(string)' 'fake hello'))" \
  --rpc-url $C_RPC --private-key $PK
```

Tunggu lima detik lalu baca receiver:

```sh
cast call $RECEIVER "lastMessage()(string)" --rpc-url $L1_RPC
cast call $RECEIVER "received()(uint256)" --rpc-url $L1_RPC
```

```text
"hello from the C-Chain"
1
```

Tidak ada yang berubah. Pesan tiba, lolos pemeriksaan 1 dan 2, lalu gagal pada pemeriksaan 3 (sender tidak dikenal). Log di bawah tidak memuat alasan revert, tetapi menunjukkan mengapa gagal. Tanpa pemeriksaan itu, siapa pun di C-Chain bisa menulis ke kontrak Anda.

Pengirimannya sendiri tidak revert. Messenger menandai pesan telah diterima dan mencatat kegagalannya:

```sh
cast logs --rpc-url $L1_RPC --from-block 0 --address $MESSENGER \
  "MessageExecutionFailed(bytes32 indexed,bytes32 indexed,(uint256,address,bytes32,address,uint256,address[],(uint256,address)[],bytes))"
```

Lihat `param2` di bawah `decoded`: itu adalah keseluruhan pesan. Kolom keduanya adalah `0x8db9…52FC`, dompet ewoq. Messenger mencatat siapa pun yang memanggilnya di C-Chain sebagai pengirim asal, dan di sini itu adalah sebuah dompet, bukan `HelloSender` Anda. Tidak ada yang bisa memalsukan kolom tersebut, itulah mengapa pemeriksaan 3 bekerja.

Beginilah cara ICM bekerja secara sengaja. Pesan dikirim sekali. Jika receiver revert, pesan disimpan sebagai gagal dan siapa pun dapat mencobanya lagi nanti dengan `retryMessageExecution`. Di sini percobaan ulang akan gagal lagi, persis seperti yang Anda inginkan.

**3. Hentikan relayer.** Prediksi dulu: jika Anda mengirim saat relayer mati lalu menyalakannya kembali, apakah pesan akan tiba?

```sh
avalanche interchain relayer stop --local
```

```text
✓ Local AWM Relayer successfully stopped for Local Network
```

```sh
cast send $SENDER "sendHello(bytes32,address,string)" $L1_ID $RECEIVER "are you there?" \
  --rpc-url $C_RPC --private-key $PK
```

Transaksi C-Chain berhasil. Tunggu sepuluh detik dan baca `lastMessage()` di L1: masih teks lama. Pesan sudah ditandatangani dan berada di dalam log C-Chain, tetapi tidak ada yang membawanya.

Jalankan kembali relayer dan periksa sekali lagi:

```sh
avalanche interchain relayer start --local
cast call $RECEIVER "lastMessage()(string)" --rpc-url $L1_RPC
```

```text
✓ Local AWM Relayer successfully started for Local Network
Logs can be found at ~/.avalanche-cli/runs/LocalNetwork/local-relayer/icm-relayer.log
"hello from the C-Chain"
```

Masih teks lama. Relayer yang dikonfigurasi avalanche-cli mulai dari blok terbaru saat boot (pengaturan `process-missed-blocks` bernilai `false`), sehingga melewati pesan Anda. Kirim pesan baru dan pesan itu akan tiba:

```sh
cast send $SENDER "sendHello(bytes32,address,string)" $L1_ID $RECEIVER "back online" \
  --rpc-url $C_RPC --private-key $PK
```

Pengiriman bergantung pada seseorang yang menjalankan relayer, dan bagaimana mereka mengonfigurasinya. Relayer produksi menyalakan `process-missed-blocks` agar mengejar ketertinggalan setelah restart, dan aplikasi sering menjalankan relayer sendiri atau membayar biaya agar lebih dari satu relayer bersedia mengirim.

### Bagian 9: Apa yang bukan merupakan ini (5 menit)

| Di sini | Di jaringan sungguhan |
|---|---|
| Satu validator, di laptop Anda | Validator L1 Anda, dan validator C-Chain. Kepercayaan bertumpu pada pemegang 67% stake chain sumber. |
| Relayer sendiri, tanpa biaya | Jalankan relayer sendiri, atau atur `feeInfo` agar relayer lain dibayar untuk mengirim. |
| Alamat messenger di-hardcode | Dokumentasi menyarankan `TeleporterRegistry`, agar kontrak Anda bisa berpindah ke versi messenger yang lebih baru. Messenger hanya berkomunikasi dengan versi yang sama. |
| Kunci ewoq, publik | Kunci yang benar-benar milik Anda sendiri. |

Untuk menghentikan jaringan dan menyimpan state-nya, jalankan `avalanche network stop`. `avalanche network start` melanjutkannya. `avalanche network clean` menghapus seluruh jaringan lokal, termasuk setiap L1 lokal lainnya.

#### Uji diri Anda

Jawab dari ingatan sebelum membuka setiap jawaban.

<details>
<summary>1. Sebutkan empat langkah pesan ICM secara berurutan.</summary>

Sign, collect, deliver, verify. Validator menandatangani pesan, relayer mengumpulkan tanda tangan menjadi satu, relayer mengirimkannya ke chain lain, dan chain tersebut memverifikasi tanda tangan sebelum messenger memanggil receiver.
</details>

<details>
<summary>2. Relayer mengubah satu byte pesan sebelum mengirimnya. Langkah mana yang menangkapnya?</summary>

Verify. Tanda tangan gabungan dibuat atas pesan asli, sehingga tidak lagi cocok dengan pesan yang diubah. Chain tujuan menolak pengiriman tersebut. Relayer dapat menunda atau membuang pesan, tetapi tidak dapat mengubahnya.
</details>

<details>
<summary>3. Di Bagian 8, pesan palsu melewati messenger asli. Mengapa pemeriksaan 3 tetap menghentikannya?</summary>

Messenger di C-Chain menulis siapa pun yang memanggilnya ke dalam pesan sebagai `originSenderAddress`. Dompet penyerang yang memanggilnya, jadi kolom tersebut berisi alamat dompet, bukan `HelloSender` Anda. Penyerang tidak bisa mengubah kolom itu, dan tanda tangan mencakupnya.
</details>

## Latihan

1. **Balas pesan.** Buat L1 membalas `got it` ke C-Chain. Petunjuk: deploy receiver kedua di C-Chain dan sender kedua di L1 Anda. Messenger memiliki alamat yang sama di L1 Anda, dan Anda sudah memiliki `$C_ID`. Relayer yang dimulai avalanche-cli menangani kedua arah. Anda selesai ketika `cast call <receiver C-Chain Anda> "lastMessage()(string)" --rpc-url $C_RPC` mencetak `"got it"`.
2. **Kurangi gas receiver.** Sebelum menjalankannya, prediksi apa yang terjadi jika `requiredGasLimit` bernilai `5000`. Petunjuk: menyimpan string membutuhkan gas lebih dari itu. Cari `MessageExecutionFailed`, bukan pengiriman yang revert.
3. **Percayai dua sender.** Ubah `HelloReceiver` agar menerima pesan dari daftar sender, bukan hanya satu. Petunjuk: gunakan `mapping(bytes32 => mapping(address => bool))` berdasarkan chain dan sender. Anda selesai ketika men-deploy `HelloSender` kedua, mempercayai keduanya, mengirim dari masing-masing, dan `received()` bertambah untuk keduanya.
4. **Temukan pesan Anda di relayer.** Jalankan `avalanche interchain relayer logs --local --last 50` dan temukan baris yang mengirimkan `back online`.

## Langkah Selanjutnya

- Lakukan hal yang sama di Fuji dengan [kursus Interchain Messaging](https://build.avax.network/academy/avalanche-l1/interchain-messaging) di Avalanche Academy. Kursus tersebut men-deploy L1 Anda sendiri di Fuji dan menggunakan relayer terkelola.
- Coba alat ICM di [Builder Console](https://build.avax.network/console/icm/messenger): deploy messenger dan relayer, lalu kirim pesan uji coba dari browser.
- Pindahkan token alih-alih string dengan [Interchain Token Transfer](https://build.avax.network/docs/cross-chain/interchain-token-transfer/overview), yang dibangun di atas pesan yang persis sama dengan yang Anda kirim hari ini.
- Ganti alamat messenger yang di-hardcode dengan `TeleporterRegistryApp` dari [kontrak ICM](https://github.com/ava-labs/icm-services/tree/main/icm-contracts/avalanche/teleporter).

## Sumber Daya

- [Apa itu ICM? (dokumentasi resmi)](https://build.avax.network/docs/cross-chain/avalanche-warp-messaging/overview)
- [Ringkasan kontrak ICM](https://build.avax.network/docs/cross-chain/icm-contracts/overview)
- [Alamat kontrak ICM](https://build.avax.network/docs/cross-chain/icm-contracts/addresses)
- [Repositori icm-services (kontrak dan relayer)](https://github.com/ava-labs/icm-services)
- [Kursus Interchain Messaging, Avalanche Academy](https://build.avax.network/academy/avalanche-l1/interchain-messaging)
- [Repositori avalanche-cli](https://github.com/ava-labs/avalanche-cli)
- [Buku Foundry](https://book.getfoundry.sh)
- [Dokumentasi Avalanche](https://go.team1.network/docs)
