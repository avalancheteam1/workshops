# Persiapan Hackathon dengan Avalanche

## Ringkasan

Workshop ini mempersiapkan sebuah proyek Avalanche sebelum acara dimulai. Anda mulai dari brief acara, membangun produk kecil namun lengkap di Avalanche, dan mendemonstrasikan state onchain yang dapat diverifikasi. Workshop ini juga membahas fondasi yang Anda perlukan untuk menjelaskan *mengapa* desain tersebut bekerja: buku besar bersama (shared ledger), hash, tanda tangan digital, konsensus, Avalanche Primary Network, dan Solidity.

Materi ini bersifat modular. Gunakan jalur yang sesuai dengan sesi Anda:

- **Pembukaan (singkat):** Bagian 1–2, 5–6, 13. Pengantar Team1/tuan rumah serta kerangka proyek dan bounty.
- **Workshop pengantar:** Bagian 1–2, 3–8, 9–12, 13. Fondasi ditambah lab Fuji dan Foundry.
- **Workshop pengembang:** Bagian 1–2, 3–12, 13. Menambahkan deployment Foundry dan verifikasi state.
- **Lab L1 (opsional):** Bagian 6, 10, 14–15. Membutuhkan proyek Counter dan dompet uji coba yang telah disiapkan.

## Tujuan Pembelajaran

- Mengubah brief acara menjadi proyek dengan cakupan jelas dan rencana demo.
- Menjelaskan buku besar (ledger), hash, tanda tangan, dan konsensus tanpa melebih-lebihkannya.
- Menjelaskan Avalanche Primary Network, sampling Snowman, dan aturan validator.
- Menggunakan Core dan Fuji C-Chain dengan akun uji coba khusus.
- Mengompilasi, menguji, men-deploy, dan memanggil kontrak Solidity dengan Foundry.
- Memutuskan apakah prototipe sebaiknya tetap berada di C-Chain atau membutuhkan Avalanche L1.
- Memverifikasi hasil secara onchain alih-alih sekadar mempercayai pesan sukses di UI.

## Prasyarat

- Telah menyelesaikan [Getting Started with Avalanche](../../getting-started/en/README.md) (dalam bahasa Inggris), termasuk Core wallet di Fuji dengan AVAX uji coba.
- Brief acara: aturan, format pengumpulan, tenggat waktu, dan rubrik penilaian.
- Terminal, editor teks, dan Foundry yang diinstal dari [panduan resmi](https://getfoundry.sh/introduction/installation).
- Dompet uji coba khusus. Jangan pernah menggunakan dompet yang berisi dana asli dalam workshop.

## Workshop

### Bagian 1: Baca brief acara (10 menit)

Baca brief sebelum memilih stack atau fitur. Catat:

- Masalah pengguna atau komunitas yang harus diselesaikan oleh proyek.
- Integrasi yang diwajibkan, hasil akhir (deliverables), dan format pengumpulan.
- Tenggat waktu serta aturan seputar ukuran tim, kelayakan, lisensi, atau karya yang sudah ada.
- Bukti yang harus dilihat penilai dalam demo.

Anggap daftar ini sebagai batasan proyek. Penyelenggara acara menentukan aturan; workshop ini tidak menggantikannya.

### Bagian 2: Definisikan satu alur lengkap (15 menit)

Tulis pernyataan proyek dalam satu kalimat dengan format ini:

> Untuk **[pengguna]**, memungkinkan **[tindakan]** sehingga mereka dapat mencapai **[hasil]**, dengan **[komponen Avalanche]** menyediakan perubahan state yang dapat diverifikasi.

Kemudian buat daftar rute terpendek dari tindakan pengguna hingga bukti:

1. Pengguna memulai tindakan di antarmuka atau terminal.
2. Aplikasi menyiapkan dan menandatangani transaksi di Fuji C-Chain.
3. Kontrak mengubah state atau mentransfer aset uji coba.
4. Demo menampilkan tanda terima (receipt), state akhir, dan instruksi repositori.

Hindari membangun landing page sebelum jalur ini berfungsi. Satu tindakan ringkas dan andal jauh lebih bermakna daripada prototipe luas tanpa hasil yang dapat diverifikasi.

### Bagian 3: Dari buku besar bersama hingga pesan bertanda tangan (15 menit)

Buku besar terpusat dipelihara oleh satu operator, dan pengguna bergantung pada kebijakan akses serta koreksi operator tersebut. Blockchain berbeda dalam hal *siapa yang memverifikasi*: node memeriksa transaksi secara independen, dan konsensus memilih riwayat yang diterima. Kepercayaan tetap bergantung pada kode, validator, dan penyimpanan kunci; desentralisasi bergantung pada jaringan konkretnya.

**Hash** membuat perubahan dapat dideteksi. Hash kriptografi mengubah input apa pun menjadi sidik jari deterministik dengan panjang tetap, dan tautan antar blok mengungkap setiap perubahan:

| Sifat | Apa yang ingin dicegah oleh hash yang aman |
|---|---|
| Preimage resistance | Menemukan kembali input yang tidak diketahui dari hash-nya |
| Second preimage resistance | Mengganti input tertentu dengan input lain yang memiliki hash sama |
| Collision resistance | Menemukan dua input berbeda dengan hash yang sama |

Ketahanan ini bersifat komputasional, bukan kemustahilan matematis. SHA-256 menghasilkan digest 256-bit. Tautan hash saja tidak mencegah penulisan ulang riwayat; konsensuslah yang membuat penulisan ulang menjadi mahal.

**Tanda tangan digital** mengotorisasi pesan. Private key menandatangani pesan, dan tanda tangan tersebut mengikat otorisasi ke byte yang persis sama; public key memverifikasinya. Tanda tangan yang valid membuktikan kontrol atas sebuah kunci. Ia tidak mengidentifikasi seseorang dan tidak dengan sendirinya membuat pembayaran menjadi final. Bitcoin menggunakan ECDSA dan, di bawah Taproot, tanda tangan Schnorr; transaksi EVM tradisional menggunakan ECDSA.

**Tanda tangan membutuhkan konsensus.** Dua transaksi yang saling bertentangan sama-sama dapat membawa tanda tangan valid: node juga memeriksa saldo atau unspent output serta aturan protokol, dan konsensus memutuskan riwayat valid mana yang diterima jaringan. Bitcoin menggunakan UTXO; C-Chain menggunakan akun dan nonce. Tanda tangan, transaksi valid, dan hasil final adalah tiga hal yang berbeda.

### Bagian 4: Konsensus: Bitcoin, Proof of Work, dan Proof of Stake (15 menit)

Di Bitcoin, penambang mengumpulkan transaksi dan mencari hash blok yang valid. Header blok mengikat transaksi dan blok sebelumnya. Node memverifikasi aturan dan mengikuti chain valid dengan **kerja kumulatif** terbesar — bukan yang memiliki jumlah node atau jumlah blok terbanyak. Lebih banyak konfirmasi mengurangi risiko reorganisasi; enam konfirmasi adalah konvensi risiko, bukan jaminan mutlak. Biaya modern umumnya dinyatakan dalam sat/vB.

| Pertanyaan | Proof of Work | Proof of Stake |
|---|---|---|
| Apa yang membatasi pengaruh? | Kerja komputasional | Stake ekonomi |
| Siapa yang berpartisipasi? | Penambang dan node verifikasi | Validator dan node verifikasi |
| Bagaimana kesepakatan dicapai? | Aturan pemilihan chain | Protokol khusus jaringan |
| Apa yang membayar operator? | Subsidi dan biaya transaksi | Aturan imbalan khusus jaringan |

PoW dan PoS terutama menjelaskan ketahanan Sybil dan partisipasi. Konsensus tidak identik di semua jaringan PoS: jangan berasumsi setiap node yang melakukan stake mengusulkan setiap blok, atau setiap jaringan menerapkan slashing.

### Bagian 5: Avalanche, Snowman, dan validator (20 menit)

Avalanche adalah jaringan blockchain untuk aplikasi dan aset digital. C-Chain menjalankan smart contract yang kompatibel dengan Ethereum, Avalanche L1 memungkinkan pembangun menetapkan aturan jaringan mereka sendiri, dan AVAX membayar biaya transaksi di C-Chain. AVAX adalah token asli (native), bukan stablecoin.

**Primary Network**, yang divalidasi oleh staker AVAX, memiliki tiga chain:

| Chain | Tujuan |
|---|---|
| P-Chain | Koordinasi validator dan operasi Avalanche L1 |
| X-Chain | Pembuatan dan transfer Avalanche Native Tokens |
| C-Chain | Kontrak Solidity dan aplikasi EVM — tempat workshop ini membangun |

**Snowman** mencapai kesepakatan melalui sampling berulang yang dibobot oleh stake: validator memverifikasi blok terhadap aturan chain, sampel menanyakan preferensi validator, dan kesepakatan berulang yang cukup mengarah pada penerimaan. Dalam protokol, `k` adalah ukuran sampel, `alpha` adalah ambang kesepakatan, dan `beta` adalah ambang keyakinan. Aplikasi harus membedakan hasil pending, diterima, dan gagal. Sejak upgrade Helicon (September 2026), C-Chain mengurutkan blok sebelum mengeksekusinya: receipt muncul setelah eksekusi, dan tag RPC `finalized` berarti telah diselesaikan (settled). Gossip (penyebaran) bukanlah konsensus (keputusan), dan finalitas konsensus bukanlah total waktu respons dompet.

**Validator dan stake.** Di Primary Network, stake AVAX membobot sampling validator, partisipasi yang benar berpengaruh pada imbalan, dan stake tidak terkena slashing berdasarkan aturan Primary Network saat ini. Avalanche L1 kustom berbeda: masing-masing menentukan kebijakan validator sendiri, keanggotaan dapat dikendalikan oleh kontrak Validator Manager, dan keamanannya bergantung pada kumpulan validator L1 itu sendiri. Validator L1 tidak memvalidasi Primary Network: mereka hanya melacak P-Chain dan membayar biaya berkelanjutan ke P-Chain. Jangan terapkan aturan staking Primary Network ke setiap L1.

### Bagian 6: C-Chain atau Avalanche L1 kustom? (10 menit)

| | C-Chain | Avalanche L1 |
|---|---|---|
| Infrastruktur | Infrastruktur EVM bersama | Aturan validator dan jaringan sendiri |
| Peralatan | Solidity dan perangkat Ethereum yang familier | Ekonomi gas atau eksekusi kustom |
| Biaya | Siap digunakan | Infrastruktur tambahan untuk dioperasikan |

L1 kustom berguna saat Anda membutuhkan aturan jaringan tertentu, tetapi menambah pekerjaan operasional, dan setiap L1 membawa keamanannya sendiri alih-alih secara otomatis mewarisi keamanan Primary Network. Untuk prototipe hackathon biasa, Fuji C-Chain sudah memadai.

### Bagian 7: Smart contract dan dasar-dasar Solidity (25 menit)

Solidity dikompilasi menjadi bytecode yang dieksekusi oleh EVM. Sebuah kontrak menyimpan state dan mengekspos fungsi yang dapat dipanggil, transaksi dapat mengubah state dan mengonsumsi gas, serta pembacaan RPC dapat memeriksa state tanpa mengirim transaksi. Kontrak tidak berjalan sendiri: panggilan atau transaksi yang memicu eksekusi. Kode di sebuah alamat biasanya tetap, meskipun arsitektur proxy dapat mengubah perilaku.

**Tipe yang akan Anda gunakan:**

| Tipe | Contoh penggunaan |
|---|---|
| `uint256` / `int256` | Kuantitas bilangan bulat tanpa tanda / bertanda |
| `bool` | Flag kelayakan: true atau false |
| `address` | Alamat dompet atau kontrak |
| `string` / `bytes32` | Label teks / pengenal berukuran tetap |
| `array` | Daftar penerima atau ID aset |
| `mapping(address => uint256)` | Kuantitas yang dikaitkan dengan setiap alamat |

Solidity memiliki tipe data ketat dan peka huruf besar/kecil. ERC-20 merepresentasikan jumlah dengan bilangan bulat dan `decimals`, bukan floating point. `mapping` bukan daftar yang dapat dienumerasi secara otomatis.

**Visibilitas fungsi** (ini berkaitan dengan fungsi): `public` dapat dipanggil di dalam kontrak dan melalui antarmuka eksternalnya; `external` hanya melalui antarmuka eksternal; `internal` di dalam kontrak dan kontrak turunannya; `private` hanya di dalam kontrak yang mendefinisikannya. Untuk variabel state, `public` menghasilkan getter tetapi bukan setter otomatis, dan `private` **tidak** menyembunyikan data onchain.

**Baca, tulis, dan nilai:**

| Deklarasi | Arti |
|---|---|
| `view` | Membaca state tanpa mengubahnya |
| `pure` | Tidak membaca maupun mengubah state kontrak |
| `payable` | Menerima nilai asli (native value) bersama panggilan |
| Fungsi pengubah state | Dapat memperbarui storage dan harus ditransaksikan agar tersimpan |

`view` dan `pure` tidak menjamin nol gas ketika dipanggil dari dalam transaksi, dan `eth_call` adalah simulasi offchain yang tidak memublikasikan apa pun. `payable` berkaitan dengan nilai asli — AVAX di C-Chain, atau token asli L1 — bukan token ERC-20 secara otomatis.

**Konteks panggilan dan blok:**

| Ekspresi | Apa yang dikembalikan |
|---|---|
| `msg.sender` | Pemanggil langsung fungsi ini (bisa berupa kontrak) |
| `msg.value` | Nilai asli yang dikirim bersama panggilan ini, dalam wei |
| `address(this)` | Alamat kontrak saat ini |
| `block.timestamp` | Waktu blok dalam detik |
| `block.chainid` | Chain ID jaringan EVM |

`msg.value` adalah AVAX dalam wei di C-Chain, atau token asli di sebuah L1; akhiran `ether` mengalikan dengan 10^18 dan tidak memilih mata uang. `block.timestamp` bukanlah sumber keacakan yang aman.

### Bagian 8: Gas dan token ERC-20 (10 menit)

Dua hal berbeda sedang berperan. **AVAX uji coba** adalah aset gas: ia membayar biaya C-Chain untuk men-deploy kontrak dan mengirim transaksi. **ERC-20 demo** adalah kontrak yang melacak saldo dan transfer; ia tidak memiliki nilai moneter dan bukan stablecoin yang didukung aset. Saldo ERC-20 tidak membayar gas. ERC-20 adalah standar, bukan jaminan patokan nilai (peg), cadangan, atau hak ekonomi.

### Bagian 9: Penyiapan Core wallet dan Fuji (10 menit)

1. Instal Core dari situs web resmi atau daftar ekstensinya.
2. Gunakan dompet uji coba khusus dan amankan metode pemulihannya secara offline.
3. Aktifkan Testnet Mode dan pilih Avalanche Fuji C-Chain.
4. Hubungkan ke faucet Builder Hub dan minta AVAX uji coba.

| Kolom | Nilai |
|---|---|
| Network name | Avalanche Fuji C-Chain |
| RPC URL | `https://api.avax-test.network/ext/bc/C/rpc` |
| Chain ID | `43113` |
| Currency symbol | `AVAX` |
| Explorer | `https://build.avax.network/explorer/fuji/c-chain` |

Siapkan dua akun uji coba di bawah kendali Anda sendiri (pengirim A dan penerima B) sebelum sesi dimulai. Layar onboarding dapat berubah; minta AVAX di chain yang benar. Lab L1 opsional juga membutuhkan AVAX uji coba di P-Chain, yang terpisah dari saldo C-Chain. Jangan pernah meletakkan seed phrase atau private key di slide, repositori, atau chat.

### Bagian 10: Bangun dan uji Counter dengan Foundry (20 menit)

Foundry memberi Anda tiga alat: **Forge** mengompilasi Solidity, menjalankan unit dan fuzz test, men-deploy kontrak, dan menjalankan skrip; **Cast** membaca state RPC dan mengirim panggilan kontrak; **Anvil** menjalankan jaringan EVM lokal. Instal Foundry dari instruksi resmi dan buka ulang terminal sesuai petunjuk installer. Lalu jalankan `foundryup`.

Buat proyek lokal dan salin tiga file pendamping:

```sh
mkdir -p hackathon-prep/src hackathon-prep/test
cd hackathon-prep
cp /path/to/Counter.sol src/Counter.sol
cp /path/to/Counter.t.sol test/Counter.t.sol
cp /path/to/foundry.toml foundry.toml
forge --version
cast --version
anvil --version
forge build
forge test -v
forge fmt --check
```

[Kontrak Counter](../assets/Counter.sol) sengaja dibuat terbuka: siapa saja dapat mengubahnya. Baca [Counter.t.sol](../assets/Counter.t.sol) sebelum mengubah kontrak; pengujian ini mencakup nilai awal, perubahan state, urutan fuzz, dan perilaku overflow menggunakan `foundry.toml` yang telah dikunci. Perhatikan perbedaannya: `forge test` mengeksekusi pengujian, sementara `forge script --broadcast` mengirimkan transaksi.

Ini adalah latihan, bukan templat proyek untuk dana asli. Tujuannya adalah mempraktikkan siklus lengkap: kompilasi, uji, deploy, panggil, dan verifikasi state.

### Bagian 11: Deploy di Fuji C-Chain (20 menit)

Gunakan hanya akun uji coba khusus. Impor keystore akan meminta private key secara lokal; jangan menampilkan atau menempelkan kunci tersebut ke chat, slide, repositori, atau berbagi layar.

```sh
export AVALANCHE_RPC="https://api.avax-test.network/ext/bc/C/rpc"
cast chain-id --rpc-url "$AVALANCHE_RPC"
# Diharapkan: 43113. Berhenti jika jaringannya berbeda.

cast wallet import hackathon-demo --interactive
forge create src/Counter.sol:Counter \
  --rpc-url "$AVALANCHE_RPC" \
  --account hackathon-demo --broadcast
```

Simpan alamat kontrak dan hash transaksi yang dikembalikan Foundry. `--broadcast` mengirimkan transaksi testnet dan mengonsumsi AVAX uji coba untuk gas. Instruksi ini ditujukan bagi Anda, bukan bukti bahwa deployment sudah terjadi.

### Bagian 12: Baca, tulis, verifikasi (10 menit)

Atur `COUNTER` ke alamat yang dikembalikan oleh deployment Anda sendiri:

```sh
export COUNTER=0x...

cast call "$COUNTER" "number()(uint256)" \
  --rpc-url "$AVALANCHE_RPC"
cast send "$COUNTER" "increment()" \
  --rpc-url "$AVALANCHE_RPC" --account hackathon-demo
cast call "$COUNTER" "number()(uint256)" \
  --rpc-url "$AVALANCHE_RPC"
```

Counter baru mengembalikan `0`; satu kali increment yang berhasil mengubahnya menjadi `1`. `cast call` membaca tanpa transaksi; `cast send` membutuhkan tanda tangan dan gas. Periksa receipt dan state akhir di Fuji explorer, bukan hanya output terminal. Perintah yang sukses saja tidak cukup menjadi bukti bagi penilai.

### Bagian 13: Ubah latihan menjadi proyek (15 menit)

Gunakan Counter hanya sebagai titik awal. Ganti tindakan `increment()` yang terbuka dengan alur kerja terkecil yang berguna untuk acara tersebut:

- Prototipe stablecoin dapat menampilkan pembayaran uji coba, langkah penggajian, persetujuan kas (treasury), atau status penyelesaian.
- Prototipe aset ter-tokenisasi dapat menampilkan penerbitan, kebijakan kelayakan atau transfer, serta penyelesaian dengan data uji coba.
- Tema lain dapat menggunakan struktur yang sama: tindakan pengguna, logika kontrak, transaksi, state yang diperbarui, dan penjelasan jelas mengapa Avalanche menjadi bagian dari solusi.

Antarmuka swap generik, atau landing page dan dashboard saja, tidak mendemonstrasikan alur yang lengkap. Sebelum menambahkan fitur lain, buat repositori dapat digunakan oleh orang lain: README singkat, langkah penyiapan, perintah pengujian, perintah deployment, dan cara mereproduksi demo.

### Bagian 14: Lab Avalanche L1 opsional (30+ menit)

Gunakan Avalanche L1 ketika proyek membutuhkan aturan jaringan, kebijakan validator, konfigurasi biaya, atau lingkungan eksekusi sendiri. Tentukan sebelum mengklik:

| Keputusan | Pilihan umum workshop |
|---|---|
| Eksekusi | Subnet-EVM untuk peralatan Solidity yang familier |
| Jaringan | Hanya testnet |
| Gas | Token uji coba kustom dan akun yang sudah didanai |
| Akses | Izin deployer dan transaksi yang eksplisit |
| Operasional | Node uji coba, endpoint RPC, dan penyiapan validator |

Kemudian ikuti alur Console, dengan menjaga setiap pengenal tetap berbeda pada setiap langkah:

1. **Buat subnet.** Hubungkan Core dalam Testnet Mode, danai operasi P-Chain, buat subnet, dan simpan Subnet ID. Ini membuat catatan dan otoritas kendali di P-Chain; belum ada blockchain yang berjalan.
2. **Konfigurasikan genesis.** Tentukan nama chain dan EVM chain ID, token asli serta alokasinya, parameter gas dan biaya, allowlist, dan kontrak predeploy apa pun. EVM chain ID, Blockchain ID, dan Subnet ID adalah pengenal yang berbeda.
3. **Buat chain.** Tinjau genesis, VM, dan Subnet ID, lalu gunakan Create Chain dan periksa transaksi dompet. Transaksi yang terkonfirmasi tidak berarti sebuah node sudah menjalankan chain tersebut.
4. **Mulai node uji coba.** Pilih subnet di bawah Managed Testnet L1 Nodes, buat node uji coba atau ikuti jalur Docker, dan tunggu node sehat dengan endpoint RPC yang merespons. Sumber daya terkelola (managed) dapat kedaluwarsa.
5. **Konfigurasikan manajemen validator.** Tinjau Validator Manager dan kumpulan validator awal, selesaikan langkah Convert to L1, konfirmasi transaksi P-Chain, dan inisialisasi kumpulan validator. Konversi bersifat tidak dapat dibatalkan, jadi tetap di testnet dan periksa ulang ID serta validator. Setiap validator L1 membayar biaya berkelanjutan dari saldo P-Chain-nya; ketika saldo habis, validator menjadi tidak aktif dan chain dengan validator tunggal akan berhenti.
6. **Hubungkan Core ke chain yang benar.** Tambahkan jaringan dan periksa RPC URL, EVM chain ID, Blockchain ID, Subnet ID, dan simbol token asli sebelum menyetujui. Jangan gunakan ulang `43113` milik Fuji untuk L1 kustom.
7. **Gunakan ulang proyek Solidity yang sama.** Arahkan Foundry ke RPC baru:

```sh
export L1_RPC="<endpoint RPC L1 Anda>"
cast chain-id --rpc-url "$L1_RPC"
forge create src/Counter.sol:Counter \
  --rpc-url "$L1_RPC" \
  --account hackathon-demo --broadcast
```

Kode Solidity yang sama, dengan RPC, chain ID, token gas, dan alamat kontrak yang berbeda. Gunakan alamat yang baru dikembalikan, dan periksa gas dalam token asli serta keanggotaan allowlist jika diaktifkan.

**Pesan antar L1 (opsional, 2 menit).** Interchain Messaging (ICM) memungkinkan pengiriman pesan antar chain: kontrak sumber memancarkan pesan dan validatornya menandatanganinya, relayer mengirimkannya, lalu tujuan memverifikasi pesan bertanda tangan dan mengeksekusi logika penerima. Kontrak ICM, yang sering disebut Teleporter, menyediakan antarmuka dan penanganan pesan; ICTT adalah aplikasi transfer token yang dibangun di atas ICM. Verifikasi identitas chain dan pengirim, konfigurasi validator, serta relayer; jangan menyebutnya trustless tanpa asumsi.

### Bagian 15: Ketika sebuah langkah gagal (10 menit)

| Gejala | Pemeriksaan pertama |
|---|---|
| Tidak ada respons RPC | Status node, URL, dan masa berlaku node uji coba |
| Deployment revert | Saldo gas asli dan allowlist deployer |
| Dompet tidak menampilkan dana | Chain yang dipilih dan alokasi genesis |
| Konversi tidak selesai | Receipt P-Chain, manager, dan inisialisasi validator |
| Pembacaan tidak mengembalikan nilai | Alamat kontrak dan bytecode pada chain yang tepat ini |
| Chain berhenti setelah beberapa hari | Isi ulang saldo validator L1 (Console → L1 Validators → Validator Balance) |

Di Fuji, jaringan yang salah, gas yang kurang, dan token yang belum diimpor adalah kegagalan umum: beralih ke 43113, periksa saldo AVAX uji coba, dan impor token berdasarkan alamat kontraknya. Explorer yang kosong bukan berarti kegagalan — kueri RPC dan periksa kode di alamat tersebut. Simpan output dari setiap operasi, dan jangan mengirim transaksi kedua sebelum memeriksa state transaksi pertama.

## Latihan

1. **Pernyataan proyek.** Tulis pernyataan satu kalimat untuk tim Anda dan identifikasi transaksi yang membuktikan bahwa itu bekerja.
2. **Batas hash dan tanda tangan.** Sebutkan satu hal yang dibuktikan oleh tanda tangan valid dan satu hal yang tidak dibuktikannya.
3. **Cek Chain ID.** Panggil `eth_chainId` dan konversi hasil heksadesimal ke desimal. Apakah sesuai dengan tabel jaringan Anda?
4. **Serah terima repositori.** Minta peserta lain mengikuti README Anda dari terminal bersih. Catat instruksi hilang pertama yang mereka temukan.
5. **Gladi resik demo.** Presentasikan masalah pengguna, tindakan lengkap, integrasi Avalanche, dan bukti dalam waktu yang diizinkan oleh acara.
6. **Arsitektur L1 opsional.** Jelaskan satu kebutuhan spesifik yang tidak dapat dipenuhi C-Chain dan bagaimana L1 mengatasinya. Sertakan tradeoff validator dan operasionalnya.

## Langkah Selanjutnya

- Bangun produk pertama Anda yang terhubung ke browser dengan [Build Your First dApp](../../build-your-first-dapp/en/README.md) (dalam bahasa Inggris).
- Lanjutkan melalui [Avalanche Academy](https://go.team1.network/academy).
- Gunakan [Builder Console](https://build.avax.network/console/layer-1/create) untuk eksperimen testnet L1.
- Ubah brief acara menjadi README publik sebelum tim memulai sesi pembangunan akhir.

## Sumber Daya

- [Avalanche Academy](https://go.team1.network/academy)
- [Avalanche Builder Hub](https://go.team1.network/italy-builder)
- [Dokumentasi Primary Network](https://build.avax.network/docs/primary-network)
- [Dokumentasi Avalanche L1](https://build.avax.network/docs/avalanche-l1s)
- [Konsensus Snowman](https://build.avax.network/docs/primary-network/avalanche-consensus)
- [Dokumentasi Solidity](https://docs.soliditylang.org/en/latest/)
- [Buku Foundry](https://getfoundry.sh)
- [Fuji explorer](https://build.avax.network/explorer/fuji/c-chain)
