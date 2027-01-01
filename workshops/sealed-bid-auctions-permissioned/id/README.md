# Lelang Tawaran Tertutup di L1 Berizin

## Ringkasan

Bagian 1 membangun lelang tawaran tertutup di chain publik, membobolnya dengan membaca setiap tawaran "privat" langsung dari storage, lalu memperbaikinya dengan commit-reveal. Bagian itu berakhir dengan sebuah pertanyaan: *jika seluruh dunia dapat membaca tawaran, mengapa tidak menjalankan lelangnya di chain kita sendiri?*

Bagian ini melakukan tepat hal itu. Anda meluncurkan Avalanche L1 berizin (permissioned) di mesin Anda, menentukan siapa yang boleh menggunakannya, dan menjalankan kontrak dari Bagian 1 secara identik byte-demi-byte: hanya chain-nya yang berubah. Lalu Anda akan mengetahui apa yang didapat dari langkah itu, dan apa yang tidak.

> **Publik vs privat bukan soal kerahasiaan. Ini soal siapa yang berada di dalam ruangan.**

Genesis L1 dan antarmuka precompile allowlist berada di [`assets/`](../assets/). Kontraknya adalah milik Bagian 1, tidak diubah: [`NaiveAuction.sol`](../../sealed-bid-auctions/assets/NaiveAuction.sol) dan [`SealedBidAuction.sol`](../../sealed-bid-auctions/assets/SealedBidAuction.sol). Proyek lengkap (pengujian, skrip deploy, justfile) dan slide berada di [repositori kode](https://github.com/ahmedali8/avalancheteam1-builders-brunch-workshops/tree/main/packages/sealed-bid-auctions/part2-permissioned-l1).

## Tujuan Pembelajaran

- Meluncurkan Avalanche L1 lokal berizin dari file genesis dengan avalanche-cli.
- Mengontrol siapa yang boleh bertransaksi dan siapa yang boleh men-deploy menggunakan precompile allowlist milik Subnet-EVM.
- Menjelaskan mengapa allowlist transaksi tidak menyembunyikan storage dari akun-akun yang diizinkan masuk.
- Menjelaskan mengapa commit-reveal tetap dibutuhkan di chain privat.

## Prasyarat

- Telah menyelesaikan [Sealed-bid Auctions on a Public Blockchain](../../sealed-bid-auctions/en/README.md) (dalam bahasa Inggris).
- Peralatan dari Bagian 1: [Foundry](https://getfoundry.sh), [Bun](https://bun.com/docs/installation), dan [just](https://just.systems/man/en/packages.html).
- [avalanche-cli](https://github.com/ava-labs/avalanche-cli), dikunci ke versi yang diuji 1.9.7: `curl -sSfL https://raw.githubusercontent.com/ava-labs/avalanche-cli/main/scripts/install.sh | sh -s -- v1.9.7`. Alat ini terinstal di `~/bin`, jadi tambahkan folder tersebut ke `PATH` Anda.
- [jq](https://jqlang.org/download/): `brew install jq` di macOS, `sudo apt install jq` di Debian, Ubuntu, atau WSL.
- `openssl`, untuk `just salt` (sudah terinstal di macOS dan sebagian besar distribusi Linux).

> **avalanche-cli berada dalam mode pemeliharaan.** Sejak Desember 2025 ia hanya menerima patch keamanan dan perbaikan bug kritis. Stack-nya dibekukan pada Subnet-EVM v0.8.0 di atas AvalancheGo v1.14.0, sebelum upgrade Helicon. Subnet-EVM kini disertakan di dalam AvalancheGo, dan precompile allowlist yang digunakan lab ini tidak berubah di sana.

## Workshop

### Bagian 1: Ambil kode dan jalankan pengujian

```sh
git clone https://github.com/ahmedali8/avalancheteam1-builders-brunch-workshops
cd avalancheteam1-builders-brunch-workshops
bun install                    # satu instalasi di root mencakup setiap package
cd packages/sealed-bid-auctions/part2-permissioned-l1
just test                      # 20 pengujian yang sama seperti Bagian 1
```

Ada empat tokoh dalam cerita ini. Mereka adalah akun-akun anvil yang terkenal (kunci publik, khusus lokal, sama seperti Bagian 1), dan Anda merujuk masing-masing dengan namanya di setiap perintah:

| Nama | Peran |
| --- | --- |
| `admin` | Menjalankan chain. Menentukan siapa yang boleh masuk. Men-deploy lelang dan menjual aset. |
| `alice` | Penawar yang diundang. |
| `bob` | Penawar lain yang diundang, sekaligus pesaing Alice. |
| `carol` | Penawar yang tidak diundang siapa pun. Ia punya uang, tetapi tidak punya undangan. |

### Bagian 2: Bangun ruangannya

Seluruh chain dijelaskan oleh satu file, [`genesis.json`](../assets/genesis.json). File ini dimulai dari default avalanche-cli untuk L1 proof-of-authority, yang membawa kontrak validator manager, lalu mengubah empat hal:

- **Siapa yang boleh bertransaksi.** Allowlist transaksi menunjuk `admin` sebagai satu-satunya admin dan mengaktifkan `alice` serta `bob`. Ia juga mengaktifkan satu akun lagi, `0x8db9…52FC`: kunci lokal terkenal milik avalanche-cli, "ewoq". Saat men-deploy L1, CLI menandatangani transaksi penyiapan kontrak validator manager dengan kunci tersebut, jadi tanpanya deploy akan gagal. Akun ini bisa bertransaksi tetapi tidak bisa memasukkan orang lain. Private key-nya bersifat publik, jadi siapa pun yang memilikinya dapat bertransaksi di L1 lokal ini. Tidak ada orang lain yang dapat mengirim transaksi.
- **Siapa yang boleh men-deploy.** Allowlist deployer hanya mencantumkan `admin`.
- **Siapa yang memulai dengan dana.** Keempat akun mendapatkan 1000 BRUNCH, token asli chain ini, termasuk `carol`, agar jelas bahwa uang saja tidak membuat Anda bisa masuk.
- **Biaya transaksi.** Batas bawah base fee adalah 1 wei dan biaya gas blok dinonaktifkan, sehingga tidak ada yang membutuhkan faucet.

Kedua allowlist adalah *precompile*: kontrak di alamat tetap, dibangun langsung di dalam chain dan diaktifkan di genesis. Tidak ada Solidity di baliknya (logikanya berupa kode Go di dalam node), tetapi mereka berbicara menggunakan ABI kontrak biasa yang dituliskan di [`IAllowList.sol`](../assets/IAllowList.sol). Chain ID-nya adalah 1717.

Jalankan:

```sh
just l1-up
```

Proses ini memakan waktu sekitar satu menit: ia memulai jaringan Avalanche lokal, membuat L1 di atasnya, dan menyalakan validatornya. `just l1-rpc` mencetak URL RPC-nya; setiap resep lain menemukannya secara otomatis.

> **Jaringan lokal digunakan bersama.** avalanche-cli menjalankan satu jaringan lokal per pengguna mesin, dan setiap L1 lokal yang pernah Anda deploy berada di sana, termasuk dari lab lain. `l1-stop` dan `l1-start` menjeda dan melanjutkan semuanya, sedangkan `l1-reset` menghapus seluruh state-nya (lihat [Merawat chain](#merawat-chain)). Jalankan workshop ini di lingkungan sementara di mana tidak ada L1 lokal lain yang penting bagi Anda, seperti pengguna mesin baru atau VM.

### Bagian 3: Deploy kontrak yang sama

Admin men-deploy lelang naif dari Bagian 1, tanpa diubah:

```sh
just deploy-naive
```

Catat alamat yang dicetak: alamat itu menjadi `<auction>` di bawah ini. Sekarang coba deploy sebagai Alice:

```sh
just deploy-naive alice        # Transaction Failure
just roles alice               # deploy : none
```

Ia diundang untuk menawar, bukan untuk memasang kontraknya sendiri di chain. Itulah hal pertama yang diberikan chain Anda sendiri yang tidak bisa diberikan Fuji.

### Bagian 4: Carol di depan pintu

Carol memiliki 1000 BRUNCH. Ia mencoba menawar:

```sh
just roles carol
just bid <auction> 5ether carol
# cannot issue transaction from non-allow listed address: 0x90F7…b906
```

Node menolak transaksi bahkan sebelum mencapai kontrak lelang. Saldo tidak berpengaruh; allowlist-lah yang menentukan. Admin dapat memasukkannya melalui precompile allowlist transaksi di `0x0200…0002`:

```sh
just allow carol
just bid <auction> 5ether carol    # berhasil
just revoke carol                  # dan dikeluarkan lagi
```

Sejauh ini, chain berizin melakukan tepat apa yang dijanjikannya.

### Bagian 5: Bob membaca tawaran Alice

Alice, yang diundang, mengajukan tawarannya:

```sh
just bid <auction> 3ether alice
```

Bob juga diundang. Ia menjalankan serangan Bagian 1, tanpa perubahan:

```sh
just peek <auction> 0x70997970C51812dc3A010C7d01b50e0d17dc79C8
# bid    : 3000000000000000000 wei  =  3.000000000000000000 BRUNCH
```

Allowlist mencegah orang asing *mengirim transaksi*. Membaca storage bukanlah transaksi, dan Bob bukan orang asing. Chain Anda sendiri menentukan siapa yang berada di dalam ruangan; ia tidak menyembunyikan apa pun dari orang-orang di dalamnya. Dalam lelang, orang-orang di dalam ruangan justru adalah orang-orang yang tidak boleh melihat tawaran Anda.

Lebih buruk lagi: Anda bahkan tidak perlu berada di dalam ruangan. `peek` tidak menandatangani apa pun dan tidak mengirim transaksi, sehingga tidak berjalan *sebagai* siapa pun. Carol, yang masih tidak bisa bertransaksi, mendapatkan jawaban yang sama:

```sh
just roles carol               # transact : none
just peek <auction> 0x70997970C51812dc3A010C7d01b50e0d17dc79C8
# bid    : 3000000000000000000 wei  =  3.000000000000000000 BRUNCH
```

Allowlist mengontrol siapa yang boleh *menulis*. Ia tidak mengautentikasi panggilan RPC atau membuat jaringan menjadi privat: siapa pun yang dapat menjangkau endpoint RPC dapat membaca seluruh state chain, masuk allowlist atau tidak. Mencegah orang luar membaca membutuhkan kontrol akses di depan RPC, yang merupakan urusan infrastruktur, bukan sesuatu yang diatur oleh genesis chain.

### Bagian 6: Commit-reveal tetap berlaku

Jadi perbaikan Bagian 1 tetap digunakan tanpa perubahan. Deploy lelang tertutup dengan fase singkat:

```sh
COMMIT_SECONDS=120 REVEAL_SECONDS=120 just deploy-sealed
```

Setiap penawar membuat salt rahasia, membangun komitmen secara lokal (komputasi tersebut tidak pernah menyentuh chain), lalu mengomitkannya bersama deposit 0,01 BRUNCH. `just salt` mencetak 32 byte acak dari `openssl rand -hex 32` sebagai `bytes32` berawalan `0x`, sumber yang aman secara kriptografi: nilai tawaran yang masuk akal jumlahnya terbatas, jadi salt yang mudah ditebak memungkinkan siapa pun menebak tawaran dari komitmen dengan brute-force.

```sh
just salt                                              # simpan output-nya
just commit <auction> $(just commit-hash alice 3ether <salt>) alice
```

Bob mencoba `peek` lagi. Slot 0 dari kontrak ini menyimpan komitmen, sehingga ia menemukan hash, bukan tawaran.

Setelah tenggat commit lewat, setiap penawar membuka tawarannya dan membayarnya. Setelah tenggat reveal lewat, siapa pun dapat menutup lelang, dan semua orang menarik haknya: yang kalah mengambil kembali tawarannya, semua orang mengambil depositnya, dan admin mengambil tawaran pemenang:

```sh
just reveal <auction> 3ether <salt> alice
just finalise <auction>
just withdraw <auction> alice
just withdraw <auction> admin
```

**Jebakan (Gotcha): chain yang sepi memiliki jam yang lama.** L1 ini hanya membuat blok ketika ada transaksi masuk. Setelah fase commit yang sepi, blok terakhir masih blok yang memuat commit terakhir, sehingga timestamp-nya masih berada di dalam fase commit. `cast send` memperkirakan gas terhadap blok tersebut, dan reveal gagal saat estimasi dengan `NotInRevealPhase` meskipun tenggat sudah jelas lewat. Itulah sebabnya `reveal` dan `finalise` meneruskan gas limit tetap: ini melewati estimasi, dan transaksi masuk ke blok baru yang dicap dengan waktu saat ini. Bagian 1 tidak pernah mengalami ini karena `just anvil` menambang blok setiap detik ada transaksi atau tidak.

### Bagian 7: Apa yang dibeli L1, dan apa yang tidak

Periksa berapa biaya semua ini bagi admin:

```sh
just roles admin               # balance : 1002.9999999999989… BRUNCH
```

Itu adalah 1000 BRUNCH awal milik admin, ditambah 3 BRUNCH tawaran pemenang Alice, dikurangi sekitar 0,000000000001 BRUNCH biaya untuk semua yang dikirim admin. Satu tawaran berbiaya sekitar 90.000 wei. Ini bukan nol (setiap transaksi tetap membayar base fee 1 wei per unit gas), tetapi tidak ada yang memerlukan faucet. Satu catatan: node tetap *menyarankan* tip 150 gwei, dan dompet mengikuti saran itu. Resep-resep ini tidak meminta tip, itulah sebabnya biayanya hampir nol.

| Yang dibeli chain Anda sendiri | Yang tidak dibelinya |
| --- | --- |
| Siapa yang bisa bertransaksi, men-deploy, dan memvalidasi | Kerahasiaan dari siapa pun yang bisa mengakses RPC |
| Biaya yang dipilih operator | Alasan untuk meninggalkan commit-reveal |
| Chain yang bisa Anda reset, upgrade, dan konfigurasi | |

Hashing menyembunyikan tawaran sampai dibuka (reveal). Menyembunyikannya selamanya membutuhkan enkripsi.

### Merawat chain

```sh
just l1-stop                   # jeda jaringan lokal, menyimpan state-nya
just l1-start                  # lanjutkan dalam hitungan detik
just l1-reset                  # hapus jaringan lokal dan boot ulang L1 ini dari genesis
```

Ketiganya bekerja pada seluruh jaringan lokal, bukan hanya L1 ini. `l1-reset` menjalankan `avalanche network clean`, yang menghentikan jaringan dan menghapus state dari **setiap** L1 lokal yang di-deploy di dalamnya, termasuk dari lab lain. Jalankan hanya di lingkungan sementara di mana tidak ada hal lain di jaringan lokal yang penting bagi Anda.

## Sumber Daya

- [Slide](https://github.com/ahmedali8/avalancheteam1-builders-brunch-workshops/blob/main/packages/sealed-bid-auctions/part2-permissioned-l1/builders-brunch-20261007.pdf)
- [Repositori kode](https://github.com/ahmedali8/avalancheteam1-builders-brunch-workshops/tree/main/packages/sealed-bid-auctions/part2-permissioned-l1)
- [Part 1: Sealed-bid Auctions on a Public Blockchain](../../sealed-bid-auctions/en/README.md) (dalam bahasa Inggris)
- [avalanche-cli](https://github.com/ava-labs/avalanche-cli)
- [Dokumentasi Avalanche](https://go.team1.network/docs)
- [Buku Foundry](https://getfoundry.sh)
