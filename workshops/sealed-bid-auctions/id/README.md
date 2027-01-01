# Lelang Tawaran Tertutup di Blockchain Publik

## Ringkasan

Anda akan membangun lelang tawaran tertutup harga-pertama (first-price sealed-bid auction) dalam dua tahap: setiap peserta mengirim satu penawaran tersembunyi, lalu penawar tertinggi menang dan membayar sebesar penawarannya. Versi pertama adalah pendekatan yang paling jelas. Anda akan membobolnya secara langsung dengan membaca setiap tawaran "tertutup" langsung dari storage kontrak. Versi kedua memperbaikinya dengan benar menggunakan skema commit-reveal, deposit yang membuat sikap diam menjadi mahal, komitmen yang terikat pada penawar, dan pengembalian dana dengan pola pull (pull refunds).

> **Publik vs privat bukan soal kerahasiaan. Ini soal siapa yang berada di dalam ruangan.**

Ini adalah Bagian 1 dari workshop dua bagian dan berjalan di chain publik (anvil lokal, lalu opsional di Fuji), tempat siapa pun dapat membaca tawaran. Kedua kontrak tersedia di [`assets/`](../assets/). Proyek lengkap (pengujian, skrip deploy, justfile) dan slide berada di [repositori kode](https://github.com/ahmedali8/avalancheteam1-builders-brunch-workshops/tree/main/packages/sealed-bid-auctions).

## Tujuan Pembelajaran

- Menjelaskan mengapa `private` di Solidity adalah aturan visibilitas, bukan enkripsi.
- Membaca slot storage kontrak secara langsung dengan `cast` dan memulihkan nilai yang tidak pernah diekspos kontrak.
- Membangun skema commit-reveal dan menjelaskan apa yang dilindungi oleh setiap bagiannya: hash, deposit, pengikatan penawar, dan salt.
- Menggunakan pembayaran pull (pull payments) agar satu penerima yang bermasalah tidak dapat memblokir peserta lainnya.

## Prasyarat

- Telah menyelesaikan [Getting Started with Avalanche](../../getting-started/en/README.md) (dalam bahasa Inggris).
- Nyaman membaca Solidity dan menjalankan pengujian Foundry.
- [Foundry](https://getfoundry.sh) (`forge`, `cast`, `anvil`): `curl -L https://getfoundry.sh/install | bash`, lalu buka terminal baru (atau `source ~/.bashrc` / `source ~/.zshrc`) dan jalankan `foundryup`
- [Bun](https://bun.com/docs/installation): `curl -fsSL https://bun.sh/install | bash`
- [just](https://just.systems/man/en/packages.html), task runner: `brew install just` di macOS, `cargo install just` di Linux atau WSL
- Untuk bagian opsional Fuji: dompet **sementara (throwaway)** yang didanai dari [faucet Fuji](https://go.team1.network/faucet). Jangan pernah menggunakan dompet yang berisi dana asli dalam workshop.

## Workshop

### Bagian 1: Ambil kode dan jalankan pengujian

```sh
git clone https://github.com/ahmedali8/avalancheteam1-builders-brunch-workshops
cd avalancheteam1-builders-brunch-workshops
bun install                    # satu instalasi di root mencakup setiap package
cd packages/sealed-bid-auctions/part1-public-blockchain
just test                      # 20 pengujian
just test-attacks              # hanya pengujian serangan: lulus berarti serangannya berhasil
```

Dependensi Solidity dikelola oleh bun: jalankan `bun install`, jangan pernah `forge install`.

`foundry.toml` pada repositori mengatur `evm_version = "prague"`, sedangkan C-Chain menjalankan Cancun: kedua kontrak ini dikompilasi menjadi bytecode yang sama pada keduanya, dan `cancun` adalah target untuk proyek Avalanche Anda sendiri.

### Bagian 2: Lelang naif

Buka [`NaiveAuction.sol`](../assets/NaiveAuction.sol). Penawar memanggil `submitBid(amount)`, nilainya disimpan di dalam mapping `private`, dan setelah tenggat waktu `winner()` mengembalikan tawaran tertinggi. Event sengaja tidak mencatat jumlah tawaran.

Pengujiannya lulus, tetapi kontraknya tetap rusak:

```sh
forge test --match-contract NaiveAuctionTest -vv
```

`private` hanya mencegah *kontrak lain* membaca suatu nilai. Setiap slot storage dapat dibaca oleh siapa pun yang memiliki endpoint RPC. `sealedBid` adalah variabel storage pertama yang dideklarasikan, sehingga berada di slot 0, dan Solidity menyimpan `sealedBid[bidder]` di `keccak256(bidder . 0)`. Variabel immutable di atasnya ditanam ke dalam bytecode dan tidak memakan slot.

### Bagian 3: Bobol secara langsung

Jalankan node lokal dan deploy lelang naif:

```sh
just anvil                     # terminal 1: node lokal, waktu blok 1 detik
just deploy-naive-local        # terminal 2: menampilkan "NaiveAuction deployed at: 0x…"
```

Ajukan tawaran 3 ETH sebagai akun anvil #1, lalu baca kembali tawaran "tertutup" tersebut dari storage:

```sh
just bid-local <auction> 3000000000000000000
just peek <auction> 0x70997970C51812dc3A010C7d01b50e0d17dc79C8
```

`peek` mencetak slot storage, word mentah (raw word), dan nilai tawaran dalam ETH. Penyerang yang membaca setiap tawaran dapat menunggu hingga saat terakhir dan mengalahkan pemimpin dengan selisih satu wei. `test_Attack_MalloryReadsEveryBidAndWinsByOneWei` menunjukkan tepat hal itu.

Kunci yang digunakan di sini adalah kunci dev publik dan deterministik milik anvil. Kunci tersebut hanya ada di node lokal.

### Bagian 4: Perbaiki dengan commit-reveal

Buka [`SealedBidAuction.sol`](../assets/SealedBidAuction.sol). Proses penawaran kini memiliki dua fase:

1. **Commit.** Setiap penawar mengirim `keccak256(abi.encode(bidder, amount, salt))` bersama deposit 0,01 ETH. Storage tidak mengungkap apa pun selama fase penawaran dibuka.
2. **Reveal.** Setelah tenggat commit, setiap penawar membuka `amount` dan `salt` serta membayar tawarannya. Kontrak memverifikasi hash, mengembalikan deposit, dan hanya menahan dana (escrow) milik pemimpin saat ini.

Setiap perbaikan menutup celah tertentu, dan masing-masing memiliki pengujian yang membuktikannya:

- **Deposit.** Penawar yang tidak pernah melakukan reveal kehilangan depositnya untuk penjual, sehingga himpunan yang diungkap sesuai dengan himpunan yang dikomitkan.

  ```sh
  forge test --match-test test_Fixed_NonRevealerForfeitsDepositToSeller -vv
  ```

- **Terikat pada penawar.** Hash mencakup `msg.sender`, sehingga komitmen yang disalin tidak bernilai bagi penyalinnya.

  ```sh
  forge test --match-test test_Fixed_StolenCommitmentIsWorthless -vv
  ```

- **Pengembalian dana pull.** Setiap refund dikreditkan ke saldo yang ditarik sendiri oleh pemiliknya. Refund push akan memungkinkan satu penawar dengan `receive()` yang selalu revert memblokir seluruh lelang.

Gunakan salt yang tidak bisa ditebak. Nilai tawaran yang masuk akal jumlahnya terbatas, sehingga salt yang mudah ditebak membuat komitmen dapat di-brute-force.

### Bagian 5: Jalankan commit-reveal di anvil

Deploy dengan durasi fase yang singkat agar Anda dapat menyelesaikannya di dalam sesi:

```sh
COMMIT_SECONDS=120 REVEAL_SECONDS=120 just deploy-sealed-local
```

Sebagai akun anvil #2, buat salt, hitung komitmen secara lokal, dan kirim commit:

```sh
just salt                      # simpan output-nya: tanpanya Anda tidak bisa melakukan reveal
just commit-hash 0x3C44CdDdB6a900fa2b585dd299e03d12FA4293BC 3000000000000000000 <salt>

cast send <auction> "commit(bytes32)" <hash> --value 0.01ether \
  --rpc-url http://127.0.0.1:8545 \
  --private-key 0x5de4111afa1a4b94908f83103eb1f1706367c2e68ca870fc3fb9a804cdab365a
```

`commit-hash` tidak pernah menyentuh chain. Menghitungnya di dalam transaksi akan memublikasikan tawaran dan salt di dalam calldata.

Jalankan `just peek` pada lelang ini: tidak ada informasi berguna yang dapat dibaca. Setelah fase commit ditutup, lakukan reveal dan bayar tawaran:

```sh
cast send <auction> "reveal(uint256,bytes32)" 3000000000000000000 <salt> --value 3ether \
  --rpc-url http://127.0.0.1:8545 \
  --private-key 0x5de4111afa1a4b94908f83103eb1f1706367c2e68ca870fc3fb9a804cdab365a
```

Setelah fase reveal, siapa pun dapat memanggil `finalise()` untuk mengkredit penjual dan `sweepDeposit(bidder)` untuk penawar yang tetap diam. Setiap orang mengambil haknya dengan `withdraw()`.

### Opsional: Jalankan di Fuji

Serangan yang sama juga berhasil di jaringan publik. Dari folder package:

```sh
just wallet-import             # tempel kunci SEMENTARA sekali, atur kata sandi
cp .env.example .env           # atur DEPLOYER_ADDRESS ke alamat yang ditampilkan
just deploy-naive-fuji-live
```

Minta seseorang menawar dari dompet mereka sendiri, lalu baca tawaran mereka dari mana saja:

```sh
cast send <auction> "submitBid(uint256)" 3000000000000000000 \
  --rpc-url https://api.avax-test.network/ext/bc/C/rpc --account <their-keystore>
just peek <auction> <bidder> https://api.avax-test.network/ext/bc/C/rpc
```

## Latihan

1. **Tebak salt.** Lakukan commit dengan salt `0x0` dan tawaran 1, 2, atau 3 ETH. Tulis loop singkat dengan `cast keccak` yang memulihkan tawaran dari komitmen tersebut.
2. **Push vs pull.** Ubah `reveal` agar mengirim pengembalian dana ke pemimpin sebelumnya secara langsung. Tulis pengujian dengan penawar yang `receive()`-nya selalu revert, dan lihat lelang tersebut terkunci.
3. **Jebakan (Gotcha).** `vm.prank` hanya berlaku untuk satu panggilan berikutnya. Di `test/SealedBidAuction.t.sol`, mengapa membaca `auction.DEPOSIT()` secara inline di antara prank dan panggilan target merusak pengujian? Lihat komentar pada `deposit`.

## Langkah Selanjutnya

- [Part 2](../../sealed-bid-auctions-permissioned/en/README.md) (dalam bahasa Inggris) menjalankan lelang yang sama di Avalanche L1 berizin, di mana pertanyaannya berubah menjadi siapa yang berada di dalam ruangan, bukan apa yang dienkripsi.

## Sumber Daya

- [Slide](https://github.com/ahmedali8/avalancheteam1-builders-brunch-workshops/blob/main/packages/sealed-bid-auctions/part1-public-blockchain/builders-brunch-20260923.pdf)
- [Repositori kode](https://github.com/ahmedali8/avalancheteam1-builders-brunch-workshops/tree/main/packages/sealed-bid-auctions)
- [Solidity: tata letak variabel state di storage](https://docs.soliditylang.org/en/latest/internals/layout_in_storage.html)
- [Buku Foundry](https://getfoundry.sh)
- [Snowtrace testnet](https://testnet.snowtrace.io)
- [Faucet Fuji](https://go.team1.network/faucet)
- [Dokumentasi Avalanche](https://go.team1.network/docs)
