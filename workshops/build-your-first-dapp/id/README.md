# Bangun dApp Pertama Anda

## Ringkasan

Anda akan menulis sebuah kontrak Solidity kecil — sebuah penghitung (counter) bersama: satu angka yang dapat dibaca siapa saja, dapat ditambah satu oleh siapa saja, dan hanya deployer yang dapat meresetnya ke nol, serta mengumumkan setiap penambahan sebagai sebuah event — men-deploy-nya ke Fuji C-Chain dengan Foundry, dan memanggilnya dari satu halaman HTML melalui dompet Anda. Tanpa framework, tanpa langkah build. Setelah selesai, Anda akan melihat seluruh alur yang ditempuh sebuah transaksi: browser → dompet → RPC node → kontrak → event → browser.

![Arsitektur: index.html berkomunikasi dengan dompet, dompet berkomunikasi dengan Fuji](../assets/architecture.svg)

## Tujuan Pembelajaran

- Mengompilasi dan men-deploy kontrak dengan Foundry.
- Membaca state kontrak dan mengirim transaksi dengan `cast`.
- Memverifikasi kontrak di Snowtrace agar orang lain dapat membaca kode sumbernya.
- Memanggil kontrak dari halaman web dengan ethers.js, dan bereaksi terhadap event-nya.
- Menjelaskan perbedaan antara operasi baca (gratis, instan) dan tulis (ditandatangani, berbayar, dikonfirmasi).

## Prasyarat

- Telah menyelesaikan [Getting Started with Avalanche](../../getting-started/en/README.md) (dalam bahasa Inggris): dompet di Fuji dengan AVAX uji coba.
- Terminal dan editor teks (misalnya VS Code).
- python3

## Workshop

### Bagian 1: Instal Foundry (5 menit)

[Foundry](https://getfoundry.sh) adalah toolchain yang akan Anda gunakan sepanjang workshop ini: `forge` untuk mengompilasi, men-deploy, dan memverifikasi, sedangkan `cast` untuk berkomunikasi dengan chain dari terminal.

```sh
curl -L https://getfoundry.sh/install | bash
```

Buka terminal baru agar shell Anda mengenali `~/.foundry/bin`, lalu instal Foundry:

```sh
foundryup
forge --version
```

Di Windows, jalankan perintah ini di dalam WSL.

### Bagian 2: Tulis kontrak (10 menit)

Buat proyek baru:

```sh
forge init counter && cd counter && rm src/Counter.sol test/Counter.t.sol script/Counter.s.sol
```

Perintah `rm` hanya menghapus tiga file contoh yang dibuat oleh `forge init`, dan hanya berjalan jika proyek berhasil dibuat serta Anda berada di dalamnya.

Tetapkan versi compiler sebelum membangun proyek. Solidity 0.8.30 ke atas secara bawaan menggunakan Prague atau yang lebih baru, sedangkan Avalanche C-Chain menjalankan Cancun. `forge init` sudah membuat tabel `[profile.default]` di dalam `foundry.toml`. Tambahkan dua baris berikut di bawahnya:

```toml
solc = "0.8.28"
evm_version = "cancun"   # C-Chain menjalankan Cancun
```

Sekarang tulis `src/Counter.sol` sendiri dalam tiga tahap. Jalankan `forge build` setelah setiap tahap — kontrak yang gagal dikompilasi lebih mudah dipahami saat masih 5 baris dibandingkan 50 baris.

**Tahap 1 - state.** Sebuah angka yang bisa dibaca siapa saja.

```solidity
// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

contract Counter {
    uint256 public count;
}
```

Kata kunci `public` pada variabel state membuat compiler secara otomatis membuat fungsi getter `count()`. Itulah seluruh sisi baca dari dApp Anda.

**Tahap 2 - perilaku dan sebuah event.** Tambahkan di dalam kontrak:

```solidity
    event Incremented(address indexed by, uint256 newCount);

    function increment() external {
        count += 1;
        emit Incremented(msg.sender, count);
    }
```

`msg.sender` adalah siapa pun yang menandatangani transaksi. Event adalah cara dunia luar mengetahui perubahan tanpa perlu melakukan polling — Bagian 6 akan berlangganan (subscribe) ke event ini.

**Tahap 3 - kontrol akses.** Counter ini bersifat publik, tetapi meresetnya tidak seharusnya begitu. Tambahkan constructor dan fungsi yang dilindungi:

```solidity
    address public immutable owner;

    constructor() {
        owner = msg.sender;
    }

    function reset() external {
        require(msg.sender == owner, "only owner");
        count = 0;
    }
```

`immutable` ditetapkan satu kali saat deployment lalu ditanam langsung ke dalam bytecode: lebih murah untuk dibaca dibanding storage, dan tidak mungkin diubah setelahnya.

Bandingkan dengan versi referensi di [`Counter.sol`](../assets/Counter.sol) — kode Anda seharusnya sesuai, terlepas dari urutan penulisan. Tiga pertanyaan untuk rekan di sebelah Anda:

1. Mengapa `owner` dibuat `immutable` dan bukan variabel state biasa?
2. Apa yang sebenarnya dilakukan `emit`, dan siapa yang bisa melihatnya?
3. Apa yang terjadi jika seseorang selain owner memanggil `reset()`?

### Bagian 3: Deploy ke Fuji (10 menit)

Melakukan deploy memerlukan gas, jadi Anda membutuhkan akun bersaldo yang dapat digunakan Foundry untuk menandatangani transaksi. Gunakan **akun khusus testnet** untuk workshop ini, dan gunakan akun yang sama di browser pada Bagian 6 agar Anda menjadi pemilik kontrak saat mencoba latihan.

Buat akun tersebut di Core: pemilih akun → **Add account** → buat akun baru. Lalu isi saldonya: di Core, beralih ke akun Getting Started Anda dan kirim 0,2 AVAX ke alamat baru tersebut. Faucet hanya mengizinkan satu klaim per akun Builder Hub setiap 24 jam, sehingga klaim kedua di hari yang sama akan gagal. Pastikan saldo sudah masuk:

```sh
cast balance <alamat-anda> --rpc-url https://api.avax-test.network/ext/bc/C/rpc --ether
```

Foundry membutuhkan private key akun tersebut untuk menandatangani transaksi. Siapa pun yang memegang kunci itu mengendalikan akun, jadi jangan menempelkannya ke file `.env` atau baris perintah karena akan tersimpan sebagai teks biasa di disk dan di riwayat shell Anda. Simpan di keystore Foundry yang terenkripsi sebagai gantinya. Tampilkan kunci akun baru di Core (Settings → Advanced → Show private key) lalu impor:

```sh
cast wallet import workshop --interactive
```

Tempel kunci saat diminta (input tetap tersembunyi), lalu pilih kata sandi. Foundry mengenkripsi kunci tersebut ke `~/.foundry/keystores/workshop` dan meminta kata sandi itu setiap kali sebuah perintah menandatangani transaksi. Pastikan perintah berikut menampilkan alamat Core Anda:

```sh
cast wallet address --account workshop
```

Sudah memiliki akun khusus testnet yang bersaldo dari [Getting Started with Avalanche](../../getting-started/en/README.md) (dalam bahasa Inggris)? Anda juga dapat mengimpor akun tersebut dengan cara yang sama.

Simpan endpoint RPC di dalam variabel shell agar Anda tidak perlu menempelkannya di setiap perintah:

```sh
RPC=https://api.avax-test.network/ext/bc/C/rpc
```

Sekarang lakukan deploy:

```sh
forge create src/Counter.sol:Counter --rpc-url $RPC --account workshop --broadcast
```

Catat alamat `Deployed to:`. Buka di https://testnet.snowtrace.io. Kontrak tersebut sudah ada, tetapi explorer hanya menampilkan bytecode.

### Bagian 4: Berkomunikasi dari terminal (5 menit)

```sh
COUNTER=0x...   # alamat 'Deployed to:' Anda

cast call $COUNTER "count()(uint256)" --rpc-url $RPC            # baca: gratis, tanpa dompet
cast send $COUNTER "increment()" --rpc-url $RPC --account workshop   # tulis: ditandatangani, berbayar
cast call $COUNTER "count()(uint256)" --rpc-url $RPC
```

### Bagian 5: Verifikasi kode sumber (15 menit)

Di on-chain, kontrak hanyalah bytecode — tidak ada yang bisa mengetahui apa fungsinya, dan tidak ada explorer yang bisa menyediakan tombol pemanggilan yang berfungsi. Verifikasi mengunggah kode sumber Anda dan membuktikan bahwa kode tersebut dikompilasi menjadi bytecode yang persis sama, sehingga siapa pun dapat membaca apa yang akan mereka tanda tangani.

Snowtrace didukung oleh Routescan, yang melakukan verifikasi melalui endpoint yang kompatibel dengan Etherscan per chain:

```sh
forge verify-contract $COUNTER src/Counter.sol:Counter \
  --chain 43113 \
  --verifier-url 'https://api.routescan.io/v2/network/testnet/evm/43113/etherscan' \
  --etherscan-api-key verifyContract \
  --compiler-version 0.8.28 --watch
```

Muat ulang halaman Snowtrace. Tab **Contract** sekarang menampilkan kode sumber Anda dan memungkinkan siapa saja memanggil `count()` dari browser. Verifikasi adalah hal yang mengubah "percaya saja pada saya" menjadi "baca sendiri".

### Bagian 6: Halaman web (15 menit)

Simpan [`index.html`](../assets/index.html) sebagai `web/index.html` di proyek Anda dan ubah `ADDRESS` menjadi alamat kontrak Anda. File ini sengaja diletakkan di foldernya sendiri: `python3 -m http.server` melayani semua file di bawah direktori tempat Anda menjalankannya, dan halaman ini tidak membutuhkan file lain dari proyek Anda.

```sh
mkdir -p web   # lalu masukkan index.html ke dalamnya
cd web && python3 -m http.server 8000
```

Buka http://localhost:8000, klik **Increment**, setujui di dompet Anda, dan lihat angkanya berubah.

Sekarang baca file tersebut. Temukan bagian tempat masing-masing hal berikut terjadi lalu tandai dengan komentar:

- kontrak **dibaca** tanpa signer
- dompet diminta untuk **beralih ke Fuji**
- transaksi **ditandatangani** dan **dikirim**
- halaman **menunggu konfirmasi**
- halaman **mendengarkan event** dari transaksi orang lain

Minta semua orang di ruangan mengklik Increment pada alamat kontrak yang sama. Baris status akan menampilkan setiap penambahan, siapa pun pengirimnya.

## Latihan

1. **Kontrol akses.** Tambahkan tombol `reset` yang hanya muncul ketika akun yang terhubung adalah owner. Petunjuk: tambahkan `"function owner() view returns (address)"` ke dalam ABI.
2. **Gas.** Deploy Counter kedua. Bandingkan gas deployment dengan gas satu kali pemanggilan `increment()`. Mengapa rasionya begitu besar?
3. **Uji kesalahan.** Panggil `reset()` dari akun non-owner menggunakan `cast send`. Baca alasan revert dari output-nya.
4. **Tantangan tambahan.** Ganti `count += 1` dengan `count += amount` dan sebuah parameter. Deploy ulang, perbarui ABI di `index.html`, dan tambahkan kolom input.

## Langkah Selanjutnya

- Pindahkan kontrak ke dalam pengujian Foundry (`forge test`) sebelum menambahkan fitur lainnya.
- Coba deployment yang sama di Avalanche L1 milik Anda sendiri pada workshop lanjutan.
- Bangun versi full-stack dengan Next.js dan wagmi di workshop [On-chain Guestbook](../../guestbook/en/README.md) (dalam bahasa Inggris).

## Sumber Daya

- [Buku Foundry](https://getfoundry.sh)
- [Dokumentasi ethers.js v6](https://docs.ethers.org/v6/)
- [Snowtrace testnet](https://testnet.snowtrace.io)
- [Faucet Fuji](https://go.team1.network/faucet)
- [Routescan: verifikasi dengan Foundry](https://info.routescan.io/en/articles/11992459-deploying-and-verifying-contracts-foundry)
- [Panduan cepat Foundry Avalanche](https://build.avax.network/academy/blockchain/solidity-foundry/03-smart-contracts/03-foundry-quickstart)
- [Dokumentasi Avalanche](https://go.team1.network/docs)
