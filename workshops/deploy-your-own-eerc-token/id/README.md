# Deploy Token eERC Anda Sendiri

## Ringkasan

Pada ERC-20 biasa, siapa pun dapat membaca setiap saldo dan setiap jumlah transfer. eERC (Encrypted ERC) adalah standar token Avalanche di mana jumlahnya dienkripsi dan chain hanya memeriksa bukti (proof) bahwa setiap operasi valid.

Dalam workshop ini, Anda menginstal toolchain eERC, menjalankan pengujiannya, men-deploy token privat lengkap ke testnet Fuji, mendaftarkan dua akun, mencetak (mint) token, membaca saldo yang hanya dapat Anda dekripsi, dan mengirim transfer privat. Setiap langkah adalah satu perintah. Di bawah setiap perintah, Anda melihat tampilan output yang diharapkan serta apa yang dilakukan perintah tersebut.

![Tiga lapisan: mesin Anda memegang kunci dan membuat proof, kontrak token menyimpan saldo terenkripsi, verifier memeriksa proof](../assets/architecture.svg)

## Tujuan Pembelajaran

- Menginstal repositori eERC dan menjelaskan apa yang dibangun oleh `npm install` untuk Anda.
- Men-deploy delapan kontrak ke Fuji dan menjelaskan fungsi masing-masing kontrak.
- Mendaftarkan kunci, melakukan mint, membaca saldo, dan mentransfer tanpa ada satu pun jumlah yang terlihat di on-chain.
- Menjelaskan dengan bahasa sederhana apa itu circuit, proof, verifier, dan auditor dalam eERC.
- Menyebutkan dua hal yang belum dimiliki deployment testnet ini sebelum digunakan untuk nilai nyata.

## Prasyarat

- Telah menyelesaikan [Build Your First dApp](../../build-your-first-dapp/en/README.md) (dalam bahasa Inggris), termasuk Core wallet dengan AVAX uji coba Fuji dari [Getting Started with Avalanche](../../getting-started/en/README.md) (dalam bahasa Inggris).
- Node.js 22. Repositori mengunci `v22.14.0` di `.nvmrc`. Node 18 dan 20 tidak didukung.
- Git, terminal, dan editor teks.
- Dua akun uji coba khusus di Fuji. Akun 1 membutuhkan sekitar 0,5 AVAX uji coba: klaim dari [faucet](https://go.team1.network/faucet) dengan akun 1 terhubung. Faucet memberi 0,5 AVAX per klaim dan satu klaim per 24 jam, jadi kirimkan sekitar 0,05 AVAX ke akun 2 dari akun 1. Jangan pernah menggunakan dompet yang berisi dana asli.
- Setidaknya 4 GB ruang disk kosong. Mengompilasi circuit adalah langkah terberat.

Anda tidak perlu menguasai matematika zero-knowledge. Beberapa istilah yang diperlukan dijelaskan di tempat kemunculannya.

**Fasilitator:** Bagian 2 mengunduh beberapa ratus megabyte dan mengompilasi lima circuit. Di Wi-Fi kampus proses ini bisa memakan waktu 15 hingga 30 menit. Minta peserta menyelesaikan Bagian 2 dan 3 sebelum sesi dimulai.

## Workshop

### Bagian 1: Apa yang sedang Anda bangun (5 menit)

Tiga komponen, dalam bahasa sederhana:

| Komponen | Lokasi | Fungsi |
|---|---|---|
| Mesin Anda | Laptop | Menyimpan kunci rahasia Anda. Mengenkripsi jumlah dan membuat proof. |
| Kontrak token | Fuji | Menyimpan saldo terenkripsi. Tidak dapat membacanya. |
| Kontrak verifier | Fuji | Memeriksa validitas proof. Mengembalikan true atau false. |

Empat istilah yang akan sering Anda temui:

- **Circuit.** Program yang menggambarkan sebuah aturan, seperti "jumlah transfer ini tidak melebihi saldo saya." Ditulis dalam bahasa bernama Circom.
- **Proof.** Potongan data kecil yang menunjukkan Anda mematuhi aturan circuit, tanpa mengungkap angka-angka Anda. Anda membuatnya di mesin Anda.
- **Verifier.** Kontrak yang memeriksa sebuah proof. Dihasilkan dari circuit.
- **Auditor.** Satu akun yang kuncinya juga dapat mendekripsi setiap jumlah. Beginilah cara eERC mendukung kepatuhan (compliance). Anda dapat mendaftar tanpa auditor, tetapi tidak ada mint, transfer, atau burn yang berfungsi sampai auditor ditetapkan.

Yang tetap publik: siapa mengirim ke siapa, dan kapan. Yang tetap privat: berapa jumlahnya, dan setiap saldo.

### Bagian 2: Instalasi (20 hingga 30 menit)

```sh
node --version
```

Anda seharusnya melihat `v22.x.x`. Jika versi mayornya di bawah 22, berhenti dan instal Node 22.

```sh
git clone https://github.com/ava-labs/EncryptedERC.git
cd EncryptedERC
git checkout 8dc98cd
npm install
```

Ini memakan waktu agak lama. `npm install` melakukan lebih dari sekadar mengunduh paket: repositori memiliki langkah `postinstall` yang mengompilasi Solidity, mengunduh compiler Circom 2.1.9, mengunduh file Powers of Tau (data penyiapan bersama yang digunakan setiap proyek Groth16 di Circom), mengompilasi lima circuit, dan menghasilkan lima kontrak verifier. Harapkan output seperti:

```text
Compiled NN Solidity files successfully
> No proper compiler found, trying to download...
Compiling 5 circuits...
...
Generating verifiers...
```

Periksa hasilnya:

```sh
ls contracts/verifiers
```

```text
BurnCircuitGroth16Verifier.sol        RegistrationCircuitGroth16Verifier.sol  WithdrawCircuitGroth16Verifier.sol
MintCircuitGroth16Verifier.sol        TransferCircuitGroth16Verifier.sol
```

Lima verifier, satu per circuit: registration, mint, transfer, burn, withdraw. `git status` akan menampilkan kelima file ini sebagai dimodifikasi. Itu normal: setiap setup menggunakan keacakan baru, sehingga verifier Anda sedikit berbeda dari yang ada di commit. Jangan di-revert. Proof Anda hanya bekerja dengan verifier milik Anda.

**Jika `npm install` gagal dengan `Failed to download a Ptau file`:** plugin mengambil file dari bucket Google Cloud yang belakangan mengembalikan HTTP 403. Unduh salinan Team1 (36 MB), periksa hash-nya, lalu jalankan `npm install` lagi:

```sh
mkdir -p ~/.zkit/ptau
curl -L -o ~/.zkit/ptau/powers-of-tau-15.ptau https://cdn.team1.network/zkit/powers-of-tau-15.ptau
python3 -c "import hashlib; print(hashlib.blake2b(open('$HOME/.zkit/ptau/powers-of-tau-15.ptau','rb').read()).hexdigest())"
```

```text
982372c867d229c236091f767e703253249a9b432c1710b4f326306bfa2428a17b06240359606cfe4d580b10a5a1f63fbed499527069c18ae17060472969ae6e
```

Hash harus cocok dengan baris `hez_final_15` di [README snarkjs](https://github.com/iden3/snarkjs#7-prepare-phase-2); ini adalah file publik yang sama yang digunakan setiap proyek Groth16 di Circom, hanya di-host oleh Team1. Sumber asli: circom ([circom.info/powersOfTau28_hez_final_15.ptau](https://circom.info/powersOfTau28_hez_final_15.ptau)). Plugin mencari di `~/.zkit/ptau/` terlebih dahulu dan hanya mengunduh jika tidak ada file yang cukup besar di sana.

### Bagian 3: Jalankan pengujian (5 menit)

```sh
npx hardhat test test/EncryptedERC-Standalone.ts
```

Baris terakhirnya seharusnya:

```text
  54 passing (1m)
```

Angkanya mungkin berbeda satu atau dua; yang penting adalah `passing` tanpa `failing`. Ini menjalankan seluruh alur yang akan Anda lakukan di Fuji, pada chain lokal di dalam Hardhat: deploy, register, tetapkan auditor, mint, transfer, burn, dan kasus-kasus yang harus gagal. Lulus berarti toolchain Anda baik. Kegagalan di sini murah untuk diperbaiki; kegagalan di Fuji menghabiskan AVAX uji coba dan waktu.

### Bagian 4: Konfigurasikan Fuji (10 menit)

Repositori tidak menyertakan jaringan Fuji dan tidak pernah membaca private key, jadi Anda menambahkan keduanya.

**1. File `.env`.** Salin [.env.example](../assets/.env.example) ke `.env` di root repositori dan isi `PRIVATE_KEY` serta `PRIVATE_KEY_2` dengan dua akun uji coba Anda. Biarkan `REGISTRAR` dan `ENCRYPTED_ERC` kosong untuk saat ini.

**2. Jaringan.** Buka `hardhat.config.ts` dan tambahkan entri `fuji` di dalam `networks`, di samping entri `hardhat` yang sudah ada:

```ts
networks: {
  hardhat: {
    // leave the existing block as it is
  },
  fuji: {
    url: process.env.RPC_URL || "https://api.avax-test.network/ext/bc/C/rpc",
    chainId: 43113,
    accounts: [process.env.PRIVATE_KEY, process.env.PRIVATE_KEY_2].filter(
      (k): k is string => !!k,
    ),
  },
},
```

**3. Skrip.** Salin ketujuh file dari folder [assets/scripts](../assets/scripts/) workshop ini ke folder `scripts/` hasil clone Anda, dan jauhkan file kunci Anda dari git:

```sh
printf '\n.eerc-keys.json\n' >> .gitignore
```

**4. Pastikan Anda berkomunikasi dengan Fuji:**

```sh
(set -a; source .env; set +a; curl -s -X POST -H "Content-Type: application/json" \
  --data '{"jsonrpc":"2.0","method":"eth_chainId","params":[],"id":1}' "$RPC_URL")
```

```text
{"jsonrpc":"2.0","id":1,"result":"0xa869"}
```

`0xa869` adalah 43113 dalam desimal, yaitu Fuji C-Chain. Jika Anda melihat nilai lain, perbaiki `RPC_URL` sebelum melanjutkan.

Tanda kurung menjalankan pemeriksaan di subshell sementara, sehingga tidak ada variabel dari `.env` yang tertinggal di-export di terminal Anda. Itu penting: Hardhat membaca `.env` sendiri pada setiap eksekusi dan tidak akan menimpa variabel yang sudah diatur di shell, sehingga nilai lama yang ter-export akan menutupi alamat yang Anda tambahkan ke `.env` di Bagian 5.

Mulai dari sini, setiap perintah diawali dengan `npx hardhat run` dan diakhiri dengan `--network fuji`. Versi npm yang lebih baru mencetak dua baris `npm notice run ...` terlebih dahulu; abaikan saja.

| Kolom | Nilai |
|---|---|
| Network name | Avalanche Fuji C-Chain |
| RPC URL | `https://api.avax-test.network/ext/bc/C/rpc` |
| Chain ID | `43113` |
| Currency | `AVAX` |
| Explorer | `https://testnet.snowtrace.io` |

### Bagian 5: Deploy (10 menit)

```sh
npx hardhat run scripts/deploy.ts --network fuji
```

```text
Deployer: 0xYourFirstAccount
┌──────────────────────┬──────────────────────────────────────────────┐
│ registrationVerifier │ '0x...'                                      │
│ mintVerifier         │ '0x...'                                      │
│ withdrawVerifier     │ '0x...'                                      │
│ transferVerifier     │ '0x...'                                      │
│ burnVerifier         │ '0x...'                                      │
│ babyJubJub           │ '0x...'                                      │
│ registrar            │ '0x...'                                      │
│ encryptedERC         │ '0x...'                                      │
└──────────────────────┴──────────────────────────────────────────────┘

Add these two lines to .env:
REGISTRAR=0x...
ENCRYPTED_ERC=0x...
```

Tempel kedua baris tersebut ke dalam `.env`. Setiap skrip berikutnya membacanya.

Delapan kontrak telah di-deploy:

| Kontrak | Fungsi |
|---|---|
| Lima verifier | Masing-masing memeriksa satu jenis proof |
| `babyJubJub` | Pustaka matematika untuk kurva yang dipakai enkripsi. Di-deploy sekali, dipakai bersama oleh token |
| `registrar` | Buku telepon public key. Satu alamat, satu kunci |
| `encryptedERC` | Token-nya. Menyimpan saldo terenkripsi serta alamat registrar dan empat verifier. Menggunakan `babyJubJub` sebagai pustaka tertaut (linked library) |

Skrip ini men-deploy verifier yang Anda hasilkan di Bagian 2 (`deployVerifiers(deployer, false)`). `scripts/deploy-standalone.ts` bawaan repositori men-deploy set lama dari `contracts/prod/` yang tidak cocok dengan circuit saat ini, jadi jangan gunakan di sini. Nama dan simbol token Anda diambil dari `.env`.

### Bagian 6: Daftarkan kunci Anda (10 menit)

```sh
npx hardhat run scripts/register.ts --network fuji
```

```text
0xYourFirstAccount registered. tx: 0x...
  public key: [1234..., 5678...]
0xYourSecondAccount registered. tx: 0x...
  public key: [9012..., 3456...]
```

Setiap akun kini memiliki kunci enkripsi di dalam registrar. Skrip membuat pasangan kunci baru untuk setiap akun, menyimpan separuh privatnya di `.eerc-keys.json` (simpan file ini; tanpanya Anda tidak dapat mendekripsi saldo Anda), dan hanya mengirim separuh publik ditambah sebuah proof. Proof membuktikan Anda memegang private key yang cocok tanpa mengirimkannya. Jalankan skrip lagi maka akan tercetak `already registered, skipping`: satu alamat, satu pendaftaran.

### Bagian 7: Tetapkan auditor (5 menit)

```sh
npx hardhat run scripts/set-auditor.ts --network fuji
```

```text
Auditor set to 0xYourFirstAccount. tx: 0x...
  auditor public key: [1234..., 5678...]
```

Untuk workshop ini, akun pertama Anda juga menjadi auditor. Sebelum ini ditetapkan, setiap mint, transfer, dan burn gagal dengan `Auditor public key not set`. Inilah alasan paling umum mengapa deployment eERC baru terlihat rusak. Setiap proof mulai sekarang juga mengenkripsi jumlahnya di bawah kunci ini agar auditor dapat membacanya. Tidak ada orang lain yang bisa.

### Bagian 8: Mint (5 menit)

```sh
npx hardhat run scripts/mint.ts --network fuji
```

```text
Generating mint proof for 1000 units...
Minted 1000 units to 0xYourFirstAccount. tx: 0x...
  gas used: 761524
```

Jumlah dinyatakan dalam satuan terkecil. Dengan 2 desimal, 1000 berarti 10,00 token. Kirim jumlah berbeda dengan `AMOUNT=5000 npx hardhat run ...`.

Buka transaksi di [testnet.snowtrace.io](https://testnet.snowtrace.io) dan lihat input data-nya. Anda akan menemukan titik proof dan nilai terenkripsi. Angka 1000 tidak ada di sana. Event `PrivateMint` menampilkan siapa yang menerima token, bukan berapa banyak.

Hanya owner (akun deployer Anda) yang dapat melakukan mint. Setiap mint proof membawa tag sekali pakai yang disebut nullifier; mengirim proof yang sama dua kali gagal dengan `InvalidProof`.

### Bagian 9: Baca saldo Anda (5 menit)

```sh
npx hardhat run scripts/balance.ts --network fuji
```

```text
0xYourFirstAccount
  encrypted balance on-chain (c1): [1234...,5678...]
  decrypted balance:              1000 units
0xYourSecondAccount
  encrypted balance on-chain (c1): [0,0]
  decrypted balance:              0 units
```

Dua langkah terjadi. Pertama skrip mengambil ciphertext dari kontrak, yang dapat dilakukan siapa saja. Kemudian ia mendekripsi dengan private key dari `.eerc-keys.json`, yang hanya dapat dilakukan Anda. Kontrak itu sendiri tidak pernah mengetahui angka 1000.

Gunakan kunci yang salah maka dekripsi akan melempar error alih-alih mengembalikan angka yang salah. Itu memang disengaja.

### Bagian 10: Transfer privat (10 menit)

```sh
npx hardhat run scripts/transfer.ts --network fuji
```

```text
Sender balance: 1000 units. Transferring 250...
Transferred 250 units to 0xYourSecondAccount. tx: 0x...
  gas used: 1129196
```

Jalankan `scripts/balance.ts` lagi: 750 dan 250.

Apa yang ditunjukkan proof, dalam bahasa sederhana: "Saya memiliki kunci ini. Saldo terenkripsi saya terdekripsi menjadi suatu angka. Jumlahnya tidak melebihi angka tersebut. Saya mengenkripsi jumlah yang sama untuk penerima, untuk saya sendiri, dan untuk auditor." Kontrak kemudian mengurangi saldo terenkripsi Anda dan menambahkan ke saldo penerima tanpa mendekripsi keduanya. Ini dimungkinkan karena enkripsi yang digunakan memungkinkan penjumlahan dan pengurangan ciphertext secara langsung.

Gas: transfer pertama ini menghabiskan 1.129.196 di Fuji dan mint menghabiskan 761.524. Laporan gas repositori sendiri mencatat rata-rata 947.000 untuk transfer dan 722.000 untuk mint; transfer pertama Anda membayar ekstra karena storage saldo penerima ditulis untuk pertama kali. Transfer ERC-20 biasa sekitar 50.000 hingga 65.000. Sekitar 380.000 dari biaya transfer adalah pemeriksaan proof; sisanya adalah matematika kurva dan storage.

### Bagian 11: Coba merusaknya (10 menit)

**Belanjakan lebih dari yang Anda miliki.**

```sh
AMOUNT=999999 npx hardhat run scripts/transfer.ts --network fuji
```

Skrip gagal di mesin Anda saat menghasilkan proof. Tidak ada transaksi yang dikirim dan tidak ada gas yang terpakai. Aturan "jumlah tidak melebihi saldo" ditegakkan sebelum apa pun mencapai chain.

**Lewati auditor.** Jika Anda men-deploy stack baru dan menjalankan `mint.ts` sebelum `set-auditor.ts`, transaksi revert dengan `Auditor public key not set`. Bandingkan dengan proof yang buruk, yang revert dengan `InvalidProof`. Mengetahui lapisan mana yang menolak menghemat banyak waktu debugging.

**Hilangkan kunci Anda.** Ganti nama `.eerc-keys.json` lalu jalankan `balance.ts`. Skrip membuat kunci baru dan dekripsi gagal, karena saldo on-chain dienkripsi di bawah kunci lama. Kembalikan nama filenya. Tidak ada jalur pemulihan untuk kunci eERC yang hilang; dompet produksi menurunkannya dari tanda tangan alih-alih menyimpan kunci acak.

### Bagian 12: Apa yang bukan merupakan ini (5 menit)

Token Anda bekerja, dengan enkripsi sungguhan dan proof sungguhan, di testnet. Sebelum siapa pun menggunakannya untuk nilai nyata:

| Celah | Mengapa penting |
|---|---|
| Trusted setup | `npm install` menjalankan upacara pembuatan kunci di laptop Anda sendiri. Siapa pun yang mengendalikan mesin itu bisa memalsukan proof. Produksi membutuhkan upacara multi-pihak (multi-party ceremony) dengan transkrip terpublikasi. |
| Audit | Kode eERC diaudit pada Maret 2025 (laporan ada di folder `audit/` repositori). Circuit telah berubah sejak saat itu, termasuk perbaikan keamanan pada Agustus 2026. |
| Manajemen kunci | Kunci di sini tersimpan di file JSON. Jika hilang, saldo ikut hilang. |
| Siapa yang bisa melihat apa | Pengirim, penerima, dan waktu bersifat publik. Hanya jumlah yang privat. |
| Bug verifier | hardhat-zkit 0.5.18 memperbaiki bug pada verifier hasil generasi yang membiarkan proof cacat lolos. Repositori mengunci versi 0.5.15, jadi verifier Anda memiliki bug ini. Pemeriksaan nullifier hanya menutupinya sebagian. |

## Langkah Selanjutnya

- Baca [dokumentasi eERC di AvaCloud](https://docs.avacloud.io/encrypted-erc/welcome) untuk sisi kepatuhan dan kasus penggunaan.
- Deploy mode converter, di mana pengguna menyetor ERC-20 dan mendapatkan saldo terenkripsi, dengan lima circuit yang sama: salin `scripts/deploy-converter.ts`, ubah `deployVerifiers(deployer, true)` menjadi `false`, lalu jalankan dengan `--network fuji`. Skrip men-deploy ERC-20 uji coba baru di samping token; ia tidak membungkus token yang sudah Anda miliki. Skrip workshop ini hanya bekerja dengan mode standalone. Setoran dienkripsi dengan keacakan tetap, sehingga saldo converter belum privat hingga akun menerima transfer privat.
- Baca [laporan audit](https://github.com/ava-labs/EncryptedERC/tree/main/audit) sebelum menggunakan eERC di luar testnet.

## Sumber Daya

- [Repositori EncryptedERC](https://github.com/ava-labs/EncryptedERC)
- [Dokumentasi eERC di AvaCloud](https://docs.avacloud.io/encrypted-erc/welcome)
- [Plugin hardhat-zkit](https://github.com/dl-solarity/hardhat-zkit)
- [Dokumentasi Circom](https://github.com/iden3/circom/tree/master/mkdocs/docs)
- [Dokumentasi Avalanche](https://go.team1.network/docs)
- [Faucet Fuji](https://go.team1.network/faucet)
- [Fuji explorer (Snowtrace)](https://testnet.snowtrace.io)
