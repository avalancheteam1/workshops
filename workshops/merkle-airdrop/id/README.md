# Airdrop dengan Merkle Tree

## Ringkasan

Anda akan membangun pola airdrop yang banyak digunakan saat peluncuran token: daftar berisi ribuan pasangan `(address, amount)` dikompresi menjadi satu **Merkle root** 32-byte yang disimpan di on-chain, dan setiap penerima mengklaim bagiannya sendiri dengan menunjukkan bukti (proof) singkat. Pemilik proyek hanya membayar satu kali deployment dan pendanaan, bukan ribuan transfer, dan kontrak tidak pernah menyimpan seluruh daftar tersebut.

Workshop ini mencakup keseluruhan alur:

```
allowlist.csv ──► generate-tree.mjs ──► tree.json ──► /api/proof ──► Claim button ──► MerkleAirdrop.claim()
                         │                                                                  ▲
                         └──────────── MERKLE_ROOT ──► Deploy.s.sol ────────────────────────┘
```

Kontrak yang sama dapat mendistribusikan **ERC-20 baru** yang Anda deploy di workshop ini, **ERC-20 yang sudah ada**, atau **AVAX asli (native)**. Anda memilihnya saat waktu deploy.

Anda akan membangun semuanya sendiri, mulai dari folder kosong. Pada akhirnya strukturnya akan terlihat seperti ini:

```
merkle-airdrop/
├── contracts/          forge init
│   ├── src/            AirdropToken.sol, MerkleAirdrop.sol
│   ├── test/           MerkleAirdrop.t.sol
│   └── script/         Deploy.s.sol
└── app/                create-rainbowkit (Next.js + RainbowKit + wagmi)
    ├── data/           allowlist.csv, tree.json (hasil generasi)
    ├── scripts/        generate-tree.mjs
    └── src/            airdrop.ts, wagmi.ts, components/Claim.tsx, pages/index.tsx, pages/api/proof.ts
```

## Tujuan Pembelajaran

- Menjelaskan apa yang diikat oleh Merkle root dan mengapa sebuah proof hanya sepanjang `log₂(n)` hash.
- Membangun tree secara off-chain dengan `StandardMerkleTree` milik OpenZeppelin dan memverifikasi proof-nya secara on-chain dengan `MerkleProof`.
- Menjelaskan mengapa leaf di-hash dua kali dan mengapa leaf harus berisi alamat pengklaim.
- Menyajikan proof dari backend kecil sehingga seluruh allowlist tidak pernah dikirim ke browser.
- Menghubungkan alur klaim dengan RainbowKit dan wagmi: mencari data, membaca state, menulis transaksi, dan menunggu receipt.

## Prasyarat

- Telah menyelesaikan [Getting Started with Avalanche](../../getting-started/en/README.md) (dalam bahasa Inggris): dompet (Core atau MetaMask) di Fuji dengan AVAX uji coba.
- Nyaman membaca Solidity dan TypeScript/React.
- [Foundry](https://getfoundry.sh): `curl -L https://getfoundry.sh/install | bash`, lalu buka terminal baru dan jalankan `foundryup`.
- [Node.js](https://nodejs.org) 24 atau lebih baru.
- Untuk bagian Fuji: dompet **sementara (throwaway)** yang didanai dari [faucet Fuji](https://go.team1.network/faucet). Jangan pernah menggunakan dompet yang berisi dana asli dalam workshop.

## Workshop

### Bagian 1: Merkle tree dalam sepuluh menit

Anda ingin mengirim token ke 10.000 alamat. Ada tiga opsi:

| Pendekatan | Siapa yang membayar gas | Apa yang disimpan di awal |
|---|---|---|
| Loop 10.000 kali transfer | Anda, untuk semua 10.000 | tidak ada |
| Simpan daftar di mapping, biarkan orang mengklaim | Anda, untuk 10.000 penulisan storage | 10.000 slot storage |
| Simpan Merkle root, biarkan orang mengklaim dengan proof | Setiap pengklaim, untuk klaimnya sendiri | **satu root 32-byte** |

Dengan Merkle root, setiap klaim tetap menulis sedikit storage (flag "claimed", ditambah saldo token pengklaim untuk ERC-20), tetapi pengklaimlah yang membayarnya, dan hanya orang yang benar-benar mengklaim yang membayar.

Merkle tree meng-hash setiap entri menjadi sebuah **leaf**, lalu meng-hash pasangan hash ke atas hingga tersisa satu hash: **root**.

```
                     root = H(n01, n23)
                    /                  \
          n01 = H(A, B)              n23 = H(C, D)
          /         \                /         \
   A = leaf(alice)  B = leaf(bob)  C = leaf(carol)  D = leaf(dave)
```

Ubah satu bit saja pada entri mana pun maka root akan berubah. Itulah yang dimaksud dengan "root mengikat (commit) ke seluruh daftar".

Untuk membuktikan Alice ada di dalam daftar, Anda tidak memerlukan seluruh tree. Anda hanya memerlukan **sibling** di sepanjang jalurnya menuju root: `B`, lalu `n23`. Kontrak menghitung ulang `H(H(A, B), n23)` dan memeriksa apakah hasilnya sama dengan root yang tersimpan. Dengan 10.000 entri, sebuah proof maksimal hanya terdiri dari 14 hash (`⌈log₂ 10.000⌉`). Dengan satu juta entri, maksimal hanya 20.

Dua detail penting untuk keamanan, dan keduanya ditangani oleh pustaka OpenZeppelin:

1. **Leaf mengikat alamat.** Sebuah leaf adalah `hash(account, amount)`. Proof bersifat publik (ada di setiap transaksi klaim), tetapi proof Alice tidak berguna bagi Eve karena alamat Eve menghasilkan leaf yang berbeda.
2. **Leaf di-hash dua kali.** `StandardMerkleTree` menggunakan `keccak256(keccak256(abi.encode(account, amount)))`. Node internal adalah hash dari tepat 64 byte (dua child-nya), begitu pula leaf yang hanya di-hash sekali karena `abi.encode(address, uint256)` juga 64 byte. Tanpa hash kedua, dua child dari node internal dapat didekode sebagai pasangan `(account, amount)` dan diklaim seolah-olah keduanya adalah leaf (*second-preimage attack*). Dengan `address` sebagai kolom pertama serangan ini kebetulan tidak praktis karena child kiri membutuhkan 12 byte nol di depan, tetapi double hash menutup kemungkinan itu untuk tipe leaf apa pun.

OpenZeppelin juga **mengurutkan setiap pasangan** sebelum meng-hash, sehingga proof hanyalah daftar hash biasa tanpa flag kiri atau kanan.

### Bagian 2: Buat proyek kontrak

Mulai dari folder kosong. `forge init` membuat proyek Foundry, menginisialisasi git, dan menginstal `forge-std`. Flag `--empty` melewati contoh kontrak `Counter`:

```sh
mkdir merkle-airdrop && cd merkle-airdrop
forge init --empty contracts
cd contracts
forge install OpenZeppelin/openzeppelin-contracts
```

Foundry akan mengenali path impor `@openzeppelin/contracts/` dari pustaka yang terinstal secara otomatis. Periksa dengan `forge remappings`.

Ganti `foundry.toml` untuk mengunci compiler. Solidity 0.8.28 dengan versi EVM Cancun mengompilasi ke opcode yang didukung Avalanche C-Chain:

```toml
[profile.default]
src = "src"
out = "out"
libs = ["lib"]
solc_version = "0.8.28"
evm_version = "cancun"
optimizer = true
optimizer_runs = 200
```

#### Token

Buat `src/AirdropToken.sol`. Ini adalah ERC-20 OpenZeppelin biasa dengan suplai tetap dan tidak mengandung logika khusus airdrop:

```solidity
// SPDX-License-Identifier: MIT
pragma solidity 0.8.28;

import {ERC20} from "@openzeppelin/contracts/token/ERC20/ERC20.sol";

/// @title  AirdropToken
/// @notice A plain OpenZeppelin ERC-20 with a fixed supply minted to the deployer. Nothing airdrop-specific lives
///         here: the airdrop contract works with any ERC-20, this one just gives the workshop something to send.
contract AirdropToken is ERC20 {
    constructor(uint256 initialSupply) ERC20("Workshop Drop", "DROP") {
        _mint(msg.sender, initialSupply);
    }
}
```

#### Kontrak airdrop

Buat `src/MerkleAirdrop.sol`:

```solidity
// SPDX-License-Identifier: MIT
pragma solidity 0.8.28;

import {IERC20} from "@openzeppelin/contracts/token/ERC20/IERC20.sol";
import {SafeERC20} from "@openzeppelin/contracts/token/ERC20/utils/SafeERC20.sol";
import {MerkleProof} from "@openzeppelin/contracts/utils/cryptography/MerkleProof.sol";

/// @title  MerkleAirdrop
/// @notice Pays out a fixed allowlist of (account, amount) pairs. Only the Merkle root of the list is stored on
///         chain; each claimer brings their own proof. Pays either an ERC-20 or native AVAX.
/// @dev    Leaves use OpenZeppelin's StandardMerkleTree encoding: keccak256(bytes.concat(keccak256(abi.encode(
///         account, amount)))). The double hash stops a 64-byte inner node from being passed off as a leaf.
contract MerkleAirdrop {
    using SafeERC20 for IERC20;

    /// @notice Token paid out, or address(0) for native AVAX.
    address public immutable TOKEN;

    /// @notice Root of the allowlist tree. Immutable: a new list needs a new airdrop.
    bytes32 public immutable MERKLE_ROOT;

    /// @notice Whether an account already claimed. One claim per account, for its full amount.
    mapping(address account => bool) public hasClaimed;

    event Claimed(address indexed account, uint256 amount);

    error AlreadyClaimed();
    error InvalidProof();
    error NativeTransferFailed();

    /// @param token ERC-20 to distribute, or address(0) for native AVAX.
    /// @param merkleRoot Root printed by `generate-tree.mjs`.
    /// @dev Payable so a native airdrop can be funded in the deploy transaction.
    constructor(address token, bytes32 merkleRoot) payable {
        TOKEN = token;
        MERKLE_ROOT = merkleRoot;
    }

    /// @notice Accepts AVAX top-ups for a native airdrop.
    receive() external payable {}

    /// @notice Claim `amount` for `account`. Anyone may submit the transaction; funds always go to `account`.
    /// @param proof Sibling hashes from the leaf up to the root, served by the app's /api/proof route.
    function claim(address account, uint256 amount, bytes32[] calldata proof) external {
        if (hasClaimed[account]) revert AlreadyClaimed();

        if (!MerkleProof.verify(proof, MERKLE_ROOT, _leaf(account, amount))) revert InvalidProof();

        // Effects before interactions: a re-entering receiver sees hasClaimed == true.
        hasClaimed[account] = true;
        emit Claimed(account, amount);

        if (TOKEN == address(0)) {
            (bool ok,) = account.call{value: amount}("");
            if (!ok) revert NativeTransferFailed();
        } else {
            IERC20(TOKEN).safeTransfer(account, amount);
        }
    }

    /// @dev keccak256(bytes.concat(keccak256(abi.encode(account, amount)))), written in assembly to hash in the
    ///      free scratch space (0x00-0x3f) instead of allocating memory for abi.encode.
    function _leaf(address account, uint256 amount) private pure returns (bytes32 leaf) {
        assembly ("memory-safe") {
            mstore(0x00, account)
            mstore(0x20, amount)
            mstore(0x00, keccak256(0x00, 0x40)) // inner hash of the 64-byte abi.encode(account, amount)
            leaf := keccak256(0x00, 0x20) // outer hash of that 32-byte result
        }
    }
}
```

Hal-hal yang perlu diperhatikan:

- **Leaf dibangun ulang di on-chain.** `claim` tidak pernah mempercayai leaf dari pemanggil. `_leaf` membangun ulang `keccak256(keccak256(abi.encode(account, amount)))` dari argumen, sehingga proof hanya berlaku untuk akun dan jumlah persis di dalam daftar. Fungsi ini ditulis dengan assembly karena versi Solidity biasa mengalokasikan memori baru untuk `abi.encode` dan `bytes.concat` pada setiap panggilan, sedangkan versi assembly meng-hash di ruang scratch 64 byte yang memang disediakan Solidity untuk keperluan ini. `test_ScriptGeneratedTreeVerifies` membuktikan keduanya menghasilkan hash yang sama.
- **`TOKEN == address(0)` berarti AVAX asli.** Satu kontrak menangani kedua kasus. Untuk ERC-20, `SafeERC20` menangani token yang tidak mengembalikan nilai boolean.
- **Siapa pun dapat mengirim klaim untuk `account`**, tetapi dana selalu masuk ke `account`. Proyek dapat membayar gas untuk penggunanya (relayer), dan orang asing yang melakukan front-run hanya membayarkan gas untuk Anda. Transaksi Anda sendiri kemudian akan revert dengan `AlreadyClaimed`.
- **`hasClaimed` diatur sebelum transfer.** Penerima berbahaya yang melakukan re-enter ke `claim` akan terkena `AlreadyClaimed`.
- **`MERKLE_ROOT` bersifat `immutable`.** Tidak ada admin yang dapat mengganti daftar setelah peluncuran. Mengoreksi daftar berarti men-deploy airdrop baru.
- **Tidak ada tenggat waktu dan tidak ada fungsi sweep.** Token yang tidak diklaim siapa pun tetap berada di kontrak selamanya. Airdrop produksi menambahkan tenggat klaim dan fungsi khusus owner untuk memulihkan sisanya setelah tenggat berakhir, seperti pada [`MerkleDistributorWithDeadline`](https://github.com/Uniswap/merkle-distributor/blob/master/contracts/MerkleDistributorWithDeadline.sol) milik Uniswap.

Kompilasi:

```sh
forge build
```

Versi Foundry yang lebih baru dari 1.5.1 juga mencetak catatan lint di sini, serta peringatan sebelum memuat `.env` nanti. Keduanya adalah hal yang wajar.

#### Pengujian

Buat `test/MerkleAirdrop.t.sol`. Pengujian ini membangun tree empat-leaf dari Bagian 1 secara manual agar Anda bisa melihat bahwa proof benar-benar hanya `[sibling, uncle]`:

```solidity
// SPDX-License-Identifier: MIT
pragma solidity 0.8.28;

import {Test} from "forge-std/Test.sol";
import {MerkleAirdrop} from "../src/MerkleAirdrop.sol";
import {AirdropToken} from "../src/AirdropToken.sol";

/// @dev A receiver that refuses AVAX, to prove a failed native payout reverts the whole claim.
contract Rejecter {
    receive() external payable {
        revert("no thanks");
    }
}

contract MerkleAirdropTest is Test {
    address alice = makeAddr("alice");
    address bob = makeAddr("bob");
    address carol = makeAddr("carol");
    address relayer = makeAddr("relayer");
    address rejecter = address(new Rejecter());

    //            root
    //          /      \
    //       n01        n23
    //      /   \      /   \
    //   alice  bob  carol  rejecter
    bytes32[4] leaves;
    bytes32 n01;
    bytes32 n23;
    bytes32 root;

    function setUp() public {
        leaves[0] = _leaf(alice, 100 ether);
        leaves[1] = _leaf(bob, 200 ether);
        leaves[2] = _leaf(carol, 300 ether);
        leaves[3] = _leaf(rejecter, 400 ether);
        n01 = _hashPair(leaves[0], leaves[1]);
        n23 = _hashPair(leaves[2], leaves[3]);
        root = _hashPair(n01, n23);
    }

    function test_ClaimERC20() public {
        (MerkleAirdrop drop, AirdropToken token) = _erc20Airdrop();

        vm.prank(alice);
        drop.claim(alice, 100 ether, _proof(leaves[1], n23));

        assertEq(token.balanceOf(alice), 100 ether);
        assertTrue(drop.hasClaimed(alice));
    }

    function test_ClaimNative() public {
        MerkleAirdrop drop = new MerkleAirdrop{value: 1000 ether}(address(0), root);

        vm.prank(carol);
        drop.claim(carol, 300 ether, _proof(leaves[3], n01));

        assertEq(carol.balance, 300 ether);
    }

    function test_RelayedClaimPaysAccountNotSender() public {
        (MerkleAirdrop drop, AirdropToken token) = _erc20Airdrop();

        vm.prank(relayer);
        drop.claim(bob, 200 ether, _proof(leaves[0], n23));

        assertEq(token.balanceOf(bob), 200 ether);
        assertEq(token.balanceOf(relayer), 0);
    }

    function test_RevertWhen_ClaimedTwice() public {
        (MerkleAirdrop drop,) = _erc20Airdrop();
        bytes32[] memory proof = _proof(leaves[1], n23);

        drop.claim(alice, 100 ether, proof);
        vm.expectRevert(MerkleAirdrop.AlreadyClaimed.selector);
        drop.claim(alice, 100 ether, proof);
    }

    function test_RevertWhen_AmountInflated() public {
        (MerkleAirdrop drop,) = _erc20Airdrop();

        vm.expectRevert(MerkleAirdrop.InvalidProof.selector);
        drop.claim(alice, 101 ether, _proof(leaves[1], n23));
    }

    function test_RevertWhen_ProofStolen() public {
        (MerkleAirdrop drop,) = _erc20Airdrop();
        address eve = makeAddr("eve");

        // Alice's proof is public once she claims. It is useless to anyone else: the leaf is bound to her address.
        vm.expectRevert(MerkleAirdrop.InvalidProof.selector);
        drop.claim(eve, 100 ether, _proof(leaves[1], n23));
    }

    function test_RevertWhen_NativeReceiverRejects() public {
        MerkleAirdrop drop = new MerkleAirdrop{value: 1000 ether}(address(0), root);

        vm.expectRevert(MerkleAirdrop.NativeTransferFailed.selector);
        drop.claim(rejecter, 400 ether, _proof(leaves[2], n01));
        assertFalse(drop.hasClaimed(rejecter)); // the revert rolled the flag back too
    }

    /// @dev Values printed by `node scripts/generate-tree.mjs` for the sample data/allowlist.csv. If this fails,
    ///      the script and the contract disagree on the leaf encoding.
    function test_ScriptGeneratedTreeVerifies() public {
        bytes32 scriptRoot = SCRIPT_ROOT;
        MerkleAirdrop drop = new MerkleAirdrop{value: 1000 ether}(address(0), scriptRoot);

        drop.claim(SCRIPT_ACCOUNT, SCRIPT_AMOUNT, _scriptProof());
        assertEq(SCRIPT_ACCOUNT.balance, SCRIPT_AMOUNT);
    }

    // ---------------------------------------------------------------------------------------------------------------

    function _erc20Airdrop() internal returns (MerkleAirdrop drop, AirdropToken token) {
        token = new AirdropToken(1000 ether);
        drop = new MerkleAirdrop(address(token), root);
        assertTrue(token.transfer(address(drop), 1000 ether));
    }

    /// @dev Same encoding as OpenZeppelin's StandardMerkleTree.of(values, ["address", "uint256"]).
    function _leaf(address account, uint256 amount) internal pure returns (bytes32) {
        return keccak256(bytes.concat(keccak256(abi.encode(account, amount))));
    }

    /// @dev OpenZeppelin sorts each pair before hashing, so a proof never has to say "left" or "right".
    function _hashPair(bytes32 a, bytes32 b) internal pure returns (bytes32) {
        return a < b ? keccak256(abi.encode(a, b)) : keccak256(abi.encode(b, a));
    }

    function _proof(bytes32 sibling, bytes32 uncle) internal pure returns (bytes32[] memory p) {
        p = new bytes32[](2);
        p[0] = sibling;
        p[1] = uncle;
    }

    // Anvil dev account #1's entry in the sample allowlist (250 tokens, 18 decimals).
    bytes32 constant SCRIPT_ROOT = 0x3370f46db9a7094b71229fb2ad0a0eeaf1478670b0f270b106873d1e2b2194d8;
    address constant SCRIPT_ACCOUNT = 0x70997970C51812dc3A010C7d01b50e0d17dc79C8;
    uint256 constant SCRIPT_AMOUNT = 250 ether;

    function _scriptProof() internal pure returns (bytes32[] memory p) {
        p = new bytes32[](2);
        p[0] = 0x91ca955de9f6cc63db9e7369302acfbbd2c9c7ca7c6d3cc8cf9c9acaead52c6c;
        p[1] = 0x4e868e39005be45583f2aa1f7140f4479057bfd3fcd009d6713a21faaba8f3f5;
    }
}
```

```sh
forge test
```

Anda seharusnya melihat 8 pengujian lulus. `test_RevertWhen_ProofStolen` dan `test_RevertWhen_AmountInflated` menunjukkan pengikatan leaf bekerja. `test_ScriptGeneratedTreeVerifies` menggunakan root dan proof yang dihasilkan oleh skrip tree yang Anda tulis di Bagian 3. Jika skrip dan kontrak tidak sepakat mengenai cara meng-hash leaf, pengujian ini akan gagal.

### Bagian 3: Buat aplikasi dan hasilkan tree

Kembali ke folder `merkle-airdrop` dan buat kerangka aplikasi RainbowKit di samping `contracts/`. Templat ini adalah aplikasi Next.js dengan RainbowKit, wagmi, dan viem yang sudah terpasang:

```sh
cd ..
npm init @rainbow-me/rainbowkit@0.3.17 app
cd app
npm install @openzeppelin/merkle-tree
mkdir -p data scripts
```

#### Allowlist

Buat `data/allowlist.csv`. Jumlah ditulis dalam satuan manusia (`100` = 100 token). Baris-baris berikut adalah akun dev publik #0 hingga #3 milik anvil:

```csv
address,amount
0xf39Fd6e51aad88F6F4ce6aB8827279cffFb92266,100
0x70997970C51812dc3A010C7d01b50e0d17dc79C8,250
0x3C44CdDdB6a900fa2b585dd299e03d12FA4293BC,50.5
0x90F79bf6EB2c4f870365E785982E1f101E93b906,1000
```

#### Skrip tree

Buat `scripts/generate-tree.mjs`:

```js
// Builds the Merkle tree from data/allowlist.csv and writes data/tree.json for the /api/proof route.
// Prints MERKLE_ROOT and TOTAL to stdout as KEY=value lines, ready for the deploy script's .env.
// Amounts in the CSV are human units; set DECIMALS if your token does not use 18 (e.g. DECIMALS=6 for USDC).
import { readFileSync, writeFileSync } from "node:fs";
import { StandardMerkleTree } from "@openzeppelin/merkle-tree";
import { getAddress, isAddress, parseUnits } from "viem";

const decimals = Number(process.env.DECIMALS ?? 18);
const lines = readFileSync("data/allowlist.csv", "utf8").trim().split(/\r?\n/).slice(1); // skip header

const seen = new Set();
const values = lines.map((line, i) => {
  const cols = line.split(",").map((s) => s.trim());
  // An extra column usually means a decimal comma ("1,5"), which would otherwise silently pay 1.
  if (cols.length !== 2) throw new Error(`line ${i + 2}: expected "address,amount", got ${cols.length} columns`);
  const [rawAddress, rawAmount] = cols;
  // parseUnits rounds excess decimals instead of failing; refuse them so nobody gets a rounded amount.
  if ((rawAmount.split(".")[1] ?? "").length > decimals) {
    throw new Error(`line ${i + 2}: "${rawAmount}" has more than ${decimals} decimals`);
  }
  // Default strict mode checks the EIP-55 checksum on mixed-case input, so a typo fails here instead of locking funds.
  if (!isAddress(rawAddress)) throw new Error(`line ${i + 2}: invalid address "${rawAddress}"`);
  const account = getAddress(rawAddress);
  // A second row for the same account would be unclaimable: the contract allows one claim per account.
  if (seen.has(account)) throw new Error(`line ${i + 2}: duplicate address ${account}`);
  seen.add(account);
  const amount = parseUnits(rawAmount, decimals);
  if (amount <= 0n) throw new Error(`line ${i + 2}: amount must be positive`);
  return [account, amount.toString()];
});

// Leaf = keccak256(keccak256(abi.encode(address, uint256))), exactly what MerkleAirdrop.claim recomputes.
const tree = StandardMerkleTree.of(values, ["address", "uint256"]);
writeFileSync("data/tree.json", JSON.stringify(tree.dump(), null, 2));

const total = values.reduce((sum, [, amount]) => sum + BigInt(amount), 0n);
console.error(`Wrote data/tree.json with ${values.length} entries.`);
console.log(`MERKLE_ROOT=${tree.root}`);
console.log(`TOTAL=${total}`);
```

Skrip ini memvalidasi daftar sebelum meng-hash apa pun. Ia menolak alamat tidak valid (termasuk alamat campuran huruf besar/kecil dengan checksum EIP-55 yang salah), baris yang tidak tepat berformat `address,amount`, jumlah yang tidak positif atau memiliki desimal melebihi desimal token, dan **duplikat**, karena kontrak hanya mengizinkan satu klaim per akun sehingga baris kedua untuk alamat yang sama tidak akan pernah bisa diklaim. Setiap nilai melewati `StandardMerkleTree.of(values, ["address", "uint256"])`, yaitu encoding yang dihitung ulang oleh `claim`.

Jalankan:

```sh
node scripts/generate-tree.mjs
```

```
Wrote data/tree.json with 4 entries.
MERKLE_ROOT=0x3370f46db9a7094b71229fb2ad0a0eeaf1478670b0f270b106873d1e2b2194d8
TOTAL=1400500000000000000000
```

Root ini adalah `SCRIPT_ROOT` di file pengujian Anda: skrip dan kontrak sepakat.

Sekarang **tambahkan diri Anda ke `data/allowlist.csv`**, menggunakan alamat dompet yang akan Anda pakai untuk mengklaim (misalnya `0xYou,500`), lalu jalankan skripnya lagi. Root akan berubah karena daftar berubah. Output di bawah mengasumsikan Anda menambahkan 500 token. Kali ini, tulis output langsung ke file environment deploy:

```sh
node scripts/generate-tree.mjs > ../contracts/.env
```

Hanya dua baris `KEY=value` yang dikirim ke stdout, jadi ini aman. Pesan status dikirim ke stderr.

`TOTAL` berada dalam satuan dasar (wei untuk token 18 desimal). Jika Anda meng-airdrop token yang sudah ada dengan desimal berbeda, jalankan `DECIMALS=6 node scripts/generate-tree.mjs`.

### Bagian 4: Deploy

Buat `script/Deploy.s.sol` di dalam `contracts/`. Skrip ini men-deploy airdrop sekaligus mendanainya dalam satu kali jalan:

```solidity
// SPDX-License-Identifier: MIT
pragma solidity 0.8.28;

import {Script, console} from "forge-std/Script.sol";
import {IERC20} from "@openzeppelin/contracts/token/ERC20/IERC20.sol";
import {SafeERC20} from "@openzeppelin/contracts/token/ERC20/utils/SafeERC20.sol";
import {MerkleAirdrop} from "../src/MerkleAirdrop.sol";
import {AirdropToken} from "../src/AirdropToken.sol";

/// @notice Deploys and funds an airdrop in one go. Reads from the environment:
///         MERKLE_ROOT  root printed by generate-tree.mjs
///         TOTAL        sum of all amounts in base units, also printed by generate-tree.mjs
///         ASSET        "new" (default): deploy AirdropToken and fund from it
///                      "native":        fund with AVAX sent in the deploy transaction
///                      0x…:             an existing ERC-20 the deployer already holds at least TOTAL of
contract Deploy is Script {
    using SafeERC20 for IERC20;

    function run() external {
        bytes32 root = vm.envBytes32("MERKLE_ROOT");
        uint256 total = vm.envUint("TOTAL");
        string memory asset = vm.envOr("ASSET", string("new"));

        vm.startBroadcast();
        MerkleAirdrop drop;
        if (_eq(asset, "native")) {
            drop = new MerkleAirdrop{value: total}(address(0), root);
        } else {
            address token = _eq(asset, "new") ? address(new AirdropToken(total)) : vm.parseAddress(asset);
            drop = new MerkleAirdrop(token, root);
            IERC20(token).safeTransfer(address(drop), total);
            // Catches fee-on-transfer tokens, which would leave the last claimers unpaid.
            require(IERC20(token).balanceOf(address(drop)) >= total, "airdrop underfunded");
            console.log("Token:", token);
        }
        vm.stopBroadcast();

        console.log("MerkleAirdrop deployed at:", address(drop));
    }

    function _eq(string memory a, string memory b) internal pure returns (bool) {
        return keccak256(bytes(a)) == keccak256(bytes(b));
    }
}
```

Skrip membaca `MERKLE_ROOT`, `TOTAL`, dan `ASSET` dari `contracts/.env`, yang dimuat otomatis oleh Foundry:

| `ASSET` | Yang terjadi |
|---|---|
| `new` (default) | Men-deploy `AirdropToken` dengan suplai tepat `TOTAL` dan memindahkan semuanya ke kontrak airdrop |
| `native` | Mendanai airdrop dengan `TOTAL` AVAX yang dikirim dalam transaksi deploy |
| `0x…` | Menggunakan ERC-20 yang sudah ada. Dompet Anda harus memiliki setidaknya `TOTAL` token tersebut |

#### Secara lokal di anvil terlebih dahulu

Di terminal baru, jalankan chain lokal:

```sh
anvil
```

Kembali ke terminal pertama Anda:

```sh
cd ../contracts
forge script script/Deploy.s.sol --rpc-url http://127.0.0.1:8545 --broadcast \
  --private-key 0xac0974bec39a17e36ba4a6b4d238ff944bacb478cbed5efcae784d7bf4f2ff80
```

Kunci tersebut adalah akun dev publik #0 milik anvil. Aman digunakan secara lokal dan tidak boleh digunakan di tempat lain. Skrip mencetak `MerkleAirdrop deployed at: 0x…`.

Coba juga varian native: `ASSET=native forge script …` dengan flag yang sama.

#### Lalu di Fuji

Pertama, **hapus empat baris anvil** dari `data/allowlist.csv` dan sisakan hanya alamat asli, seperti alamat Anda sendiri. Private key akun anvil bersifat publik, jadi di Fuji siapa pun bisa menggunakannya untuk mengklaim alokasi tersebut dan menguras airdrop. Lalu buat ulang tree dan environment deploy:

```sh
cd ../app
node scripts/generate-tree.mjs > ../contracts/.env
cd ../contracts
```

Mulai sekarang `data/tree.json` cocok dengan airdrop Fuji Anda, bukan milik anvil.

Impor kunci sementara Anda ke keystore terenkripsi agar tidak tersimpan sebagai teks biasa di disk:

```sh
cast wallet import workshop --interactive      # tempel kunci, pilih kata sandi
cast wallet address --account workshop         # alamat deployer Anda
```

Deploy dengan pilihan default, yakni ERC-20 baru. Skrip men-deploy `AirdropToken` (simbol `DROP`), mencetak `TOTAL` ke dompet Anda, dan memindahkannya ke airdrop. Dompet Anda hanya membayar gas, jadi jumlah berapa pun bisa digunakan:

```sh
forge script script/Deploy.s.sol \
  --rpc-url https://api.avax-test.network/ext/bc/C/rpc \
  --account workshop --sender $(cast wallet address --account workshop) --broadcast
```

Output-nya mencetak `Token: 0x…` dan `MerkleAirdrop deployed at: 0x…`. Simpan kedua alamat tersebut.

**Alternatif: AVAX asli.** Tambahkan `ASSET=native` di depan perintah yang sama. Airdrop kemudian didanai dengan `TOTAL` AVAX dari dompet Anda dalam transaksi deploy, sehingga dompet membutuhkan `TOTAL` AVAX ditambah gas. Faucet hanya memberi sedikit AVAX uji coba, jadi atur dulu jumlah kecil di CSV (misalnya `0.01`) lalu hasilkan ulang tree dan `.env`.

Secara opsional, verifikasi kode sumber di Snowtrace agar pengklaim bisa membaca apa yang akan mereka tanda tangani. Verifikasi memerlukan argumen constructor. Kontrak airdrop mengekspos keduanya sebagai getter publik, sehingga perintah ini membacanya kembali dari chain dan Anda cukup menempelkan alamat airdrop:

```sh
AIRDROP=0xAlamatMerkleAirdropAnda
RPC=https://api.avax-test.network/ext/bc/C/rpc
forge verify-contract $AIRDROP src/MerkleAirdrop.sol:MerkleAirdrop \
  --chain 43113 --verifier etherscan \
  --verifier-url 'https://api.routescan.io/v2/network/testnet/evm/43113/etherscan' \
  --etherscan-api-key verifyContract \
  --constructor-args $(cast abi-encode "constructor(address,bytes32)" \
    $(cast call $AIRDROP "TOKEN()(address)" --rpc-url $RPC) \
    $(cast call $AIRDROP "MERKLE_ROOT()(bytes32)" --rpc-url $RPC))
```

### Bagian 5: Backend

Kembali ke `app/`, buat rute API `src/pages/api/proof.ts`. Rute ini memuat `tree.json` sekali saat startup, mengindeks setiap entri berdasarkan alamat, dan menjawab setiap pencarian dari memori:

```ts
import { StandardMerkleTree } from "@openzeppelin/merkle-tree";
import type { NextApiRequest, NextApiResponse } from "next";
import { getAddress, isAddress } from "viem";
import treeData from "../../../data/tree.json";

// The full allowlist stays on the server. The API answers one address at a time, so nobody downloads the whole list.
const tree = StandardMerkleTree.load(treeData as Parameters<typeof StandardMerkleTree.load<[string, string]>>[0]);

// One in-memory map built at startup, fine for ~100k entries. Past that, move proofs to a key-value store or database.
const byAccount = new Map<string, { amount: string; proof: string[] }>();
Array.from(tree.entries()).forEach(([i, [account, amount]]) => {
  byAccount.set(account, { amount, proof: tree.getProof(i) });
});

export default function handler(req: NextApiRequest, res: NextApiResponse) {
  const address = String(req.query.address ?? "");
  if (!isAddress(address, { strict: false })) return res.status(400).json({ error: "invalid address" });

  const entry = byAccount.get(getAddress(address));
  if (!entry) return res.status(404).json({ error: "not eligible" });

  res.status(200).json(entry);
}
```

Jalankan aplikasi:

```sh
cd ../app
npm run dev                                    # http://localhost:3000
```

Server dev terus berjalan di terminal itu. Lakukan kueri dari terminal lain:

```sh
curl "localhost:3000/api/proof?address=0xAlamatDompetAnda"
```

```
GET /api/proof?address=0xYou…    → 200 {"amount":"500000000000000000000","proof":[…]}
GET /api/proof?address=0xdead…   → 404 {"error":"not eligible"}
GET /api/proof?address=nope      → 400 {"error":"invalid address"}
```

Mengapa perlu backend? Anda bisa saja mengimpor `tree.json` langsung ke frontend, tetapi setiap pengunjung akan mengunduh seluruh allowlist: setiap alamat dan setiap jumlah. Dengan rute API, tidak ada yang mendapatkan seluruh daftar dalam satu kali unduh. Siapa pun tetap dapat mencari alamat tertentu, karena alokasi juga menjadi publik di on-chain setelah diklaim.

Backend ini **tidak perlu dipercaya (not trusted)**. Jika ia menyajikan proof yang salah, kontrak akan langsung menolak klaim tersebut. Hal terburuk yang bisa dilakukan backend yang rusak adalah gagal menyajikan proof. Siapa pun yang memegang `tree.json` dapat membangun ulang setiap proof, itulah sebabnya proyek sering memublikasikan file tersebut (misalnya di IPFS) sebagai cadangan.

### Bagian 6: Klaim

Empat file mengubah templat menjadi halaman klaim. Pertama, buat `src/airdrop.ts`. File ini menyimpan alamat kontrak dan bagian ABI yang dipanggil oleh aplikasi:

```ts
import { parseAbi } from "viem";

export const AIRDROP_ADDRESS = process.env.NEXT_PUBLIC_AIRDROP_ADDRESS as `0x${string}`;

export const airdropAbi = parseAbi([
  "function claim(address account, uint256 amount, bytes32[] proof)",
  "function hasClaimed(address account) view returns (bool)",
  "function TOKEN() view returns (address)",
]);
```

Ganti `src/wagmi.ts` agar aplikasi terhubung ke Fuji dan anvil lokal Anda, bukan chain bawaan templat:

```ts
import { getDefaultConfig } from "@rainbow-me/rainbowkit";
import { avalancheFuji, foundry } from "wagmi/chains";

export const config = getDefaultConfig({
  appName: "Merkle Airdrop",
  // Free at https://dashboard.reown.com. Injected wallets (Core, MetaMask) work without it; WalletConnect QR does not.
  projectId: process.env.NEXT_PUBLIC_WALLETCONNECT_PROJECT_ID ?? "YOUR_PROJECT_ID",
  chains: [avalancheFuji, foundry],
  ssr: true,
});
```

Buat `src/components/Claim.tsx`:

```tsx
import { useQuery } from "@tanstack/react-query";
import { useEffect } from "react";
import { type BaseError, erc20Abi, formatUnits, zeroAddress } from "viem";
import { useAccount, useReadContract, useWaitForTransactionReceipt, useWriteContract } from "wagmi";
import { AIRDROP_ADDRESS, airdropAbi } from "../airdrop";

type Allocation = { amount: string; proof: `0x${string}`[] };

export function Claim() {
  const { address, chain } = useAccount();

  // 1. Ask the backend for this wallet's leaf and proof. null = not on the list.
  const allocation = useQuery({
    queryKey: ["proof", address],
    enabled: !!address,
    queryFn: async (): Promise<Allocation | null> => {
      const res = await fetch(`/api/proof?address=${address}`);
      if (res.status === 404) return null;
      if (!res.ok) throw new Error(`proof API returned ${res.status}`);
      return res.json();
    },
  });

  // 2. Read what the chain knows: already claimed? which asset? (address(0) = native AVAX)
  const claimed = useReadContract({
    address: AIRDROP_ADDRESS,
    abi: airdropAbi,
    functionName: "hasClaimed",
    args: address && [address],
    query: { enabled: !!address },
  });
  const { data: token } = useReadContract({ address: AIRDROP_ADDRESS, abi: airdropAbi, functionName: "TOKEN" });
  const isNative = token === zeroAddress;
  const erc20 = { address: token, abi: erc20Abi, query: { enabled: !!token && !isNative } } as const;
  const { data: symbol } = useReadContract({ ...erc20, functionName: "symbol" });
  const { data: decimals } = useReadContract({ ...erc20, functionName: "decimals" });

  // 3. Send the claim and wait for it to land.
  const { writeContract, data: hash, isPending, error } = useWriteContract();
  const receipt = useWaitForTransactionReceipt({ hash });
  useEffect(() => {
    if (receipt.isSuccess) claimed.refetch();
  }, [receipt.isSuccess, claimed.refetch]);

  if (!address) return <p>Connect your wallet to check eligibility.</p>;
  if (allocation.isPending || claimed.isPending) return <p>Checking…</p>;
  if (allocation.isError) return <p>Could not load your proof: {allocation.error.message}</p>;
  if (allocation.data === null) return <p>This address is not on the airdrop list.</p>;
  if (claimed.data) {
    // Fuji's chain config carries Snowtrace; local anvil has no explorer, so the hash stays plain text there.
    // The hash is only known in the session that sent the claim. After a reload this shows just "Claimed".
    const explorer = chain?.blockExplorers?.default.url;
    return (
      <div>
        <p>Claimed. Check your wallet.</p>
        {hash && (
          <p>
            Transaction:{" "}
            {explorer ? (
              <a href={`${explorer}/tx/${hash}`} target="_blank" rel="noreferrer">
                {hash}
              </a>
            ) : (
              hash
            )}
          </p>
        )}
      </div>
    );
  }

  const { amount, proof } = allocation.data;
  const label = `${formatUnits(BigInt(amount), isNative ? 18 : (decimals ?? 18))} ${isNative ? "AVAX" : (symbol ?? "")}`;
  const busy = isPending || receipt.isLoading;

  return (
    <div>
      <button
        type="button"
        disabled={busy}
        onClick={() =>
          writeContract({
            address: AIRDROP_ADDRESS,
            abi: airdropAbi,
            functionName: "claim",
            args: [address, BigInt(amount), proof],
          })
        }
      >
        {isPending ? "Confirm in wallet…" : receipt.isLoading ? "Claiming…" : `Claim ${label}`}
      </button>
      {error && <p>{(error as BaseError).shortMessage ?? error.message}</p>}
    </div>
  );
}
```

Komponen ini melalui empat langkah:

1. **Mencari data.** `useQuery` mengambil `/api/proof` untuk alamat yang terhubung. Respons 404 menampilkan pesan bahwa alamat tidak ada dalam daftar.
2. **Membaca state.** `useReadContract` membaca `hasClaimed(address)` dan `TOKEN()`. Untuk ERC-20, ia juga membaca `symbol()` dan `decimals()` agar tombol dapat menampilkan `Claim 50.5 DROP` atau `Claim 50.5 AVAX`.
3. **Menulis transaksi.** `useWriteContract` mengirim `claim(address, amount, proof)`.
4. **Konfirmasi.** `useWaitForTransactionReceipt` menunggu blok dikonfirmasi, lalu `hasClaimed` dibaca ulang dan tombol diganti menjadi "Claimed. Check your wallet." beserta hash transaksi. Di Fuji, hash terhubung ke Snowtrace menggunakan URL explorer dari konfigurasi chain wagmi. Anvil lokal tidak memiliki explorer, jadi di sana hash tetap berupa teks biasa.

Terakhir, ganti `src/pages/index.tsx` dengan tombol connect dan komponen klaim:

```tsx
import { ConnectButton } from "@rainbow-me/rainbowkit";
import type { NextPage } from "next";
import Head from "next/head";
import { Claim } from "../components/Claim";
import styles from "../styles/Home.module.css";

const Home: NextPage = () => (
  <div className={styles.container}>
    <Head>
      <title>Merkle Airdrop</title>
    </Head>
    <main className={styles.main}>
      <ConnectButton />
      <h1 className={styles.title}>Merkle Airdrop</h1>
      <Claim />
    </main>
  </div>
);

export default Home;
```

Arahkan aplikasi ke airdrop Anda. Next.js membaca variabel `NEXT_PUBLIC_*` saat server dev dimulai, jadi hentikan `npm run dev` (Ctrl+C) lalu jalankan kembali:

```sh
echo "NEXT_PUBLIC_AIRDROP_ADDRESS=0xAlamatMerkleAirdropAnda" > .env.local   # airdrop pada chain yang digunakan dompet Anda
npm run dev                                    # http://localhost:3000
```

Buka http://localhost:3000 di browser Anda. Klik **Connect Wallet** (tombol RainbowKit), pilih dompet Anda, dan setujui koneksi. Jika dompet berada di jaringan lain, RainbowKit menampilkan **Wrong network**: klik lalu beralih ke Avalanche Fuji. Halaman akan mencari alamat Anda dan menampilkan tombol seperti **Claim 500 DROP**. Klik dan konfirmasi transaksi di dompet Anda. Sekitar dua detik kemudian halaman menampilkan "Claimed. Check your wallet." dan hash transaksi yang tertaut ke Snowtrace.

Untuk menjalankan secara lokal, `tree.json` harus cocok dengan airdrop yang Anda deploy di anvil: kembalikan baris-baris anvil ke CSV, jalankan `node scripts/generate-tree.mjs > ../contracts/.env`, deploy ulang di anvil, dan gunakan alamat itu di `.env.local`. Lalu tambahkan jaringan `http://127.0.0.1:8545` (chain ID `31337`) ke dompet Anda, impor salah satu akun dev dari CSV, dan pilih **Foundry** di RainbowKit.

Sekarang tambahkan token ke dompet Anda (alamat `Token:` yang dicetak skrip deploy) dan lihat saldo Anda. Kemudian coba mengklaim untuk kedua kalinya dari command line. Ambil `amount` dan `proof` dari `curl "localhost:3000/api/proof?address=0xYou"`:

```sh
# Fuji
cast send 0xAlamatMerkleAirdropAnda "claim(address,uint256,bytes32[])" 0xYou <amount> "[<proof0>,<proof1>,…]" \
  --rpc-url https://api.avax-test.network/ext/bc/C/rpc --account workshop

# Anvil lokal: siapa pun boleh mengirim klaim, jadi akun dev #0 milik anvil dapat mengirimnya
cast send 0xAlamatMerkleAirdropAnda "claim(address,uint256,bytes32[])" 0xYou <amount> "[<proof0>,<proof1>,…]" \
  --rpc-url http://127.0.0.1:8545 --private-key 0xac0974bec39a17e36ba4a6b4d238ff944bacb478cbed5efcae784d7bf4f2ff80
```

Keduanya akan revert dengan `custom error 0x646cf558`, yang merupakan `AlreadyClaimed()` (periksa dengan `cast sig "AlreadyClaimed()"`). Gunakan RPC dari chain tempat Anda mengklaim. Alamat tanpa kontrak di belakangnya akan menerima panggilan tanpa error dan tidak membuktikan apa pun.

## Langkah Selanjutnya

- Baca kode sumber `MerkleProof` milik OpenZeppelin. `multiProofVerify` membuktikan banyak leaf sekaligus dengan gas yang lebih hemat.
- Bandingkan Merkle airdrop dengan klaim berbasis tanda tangan, di mana backend menandatangani `(account, amount)` dengan sebuah kunci. Mana yang lebih mudah diperbarui, dan mana yang membutuhkan lebih sedikit kepercayaan?
- Tambahkan tenggat klaim dan fungsi `sweep` yang mengirim token yang belum diklaim kembali ke owner setelahnya. Pengujian apa saja yang Anda perlukan?
- Coba [Sealed-bid Auctions](../../sealed-bid-auctions/en/README.md) (dalam bahasa Inggris), yang membangun skema komitmen lain: commit-reveal.

## Sumber Daya

- [Pustaka merkle-tree OpenZeppelin](https://github.com/OpenZeppelin/merkle-tree)
- [OpenZeppelin MerkleProof](https://docs.openzeppelin.com/contracts/5.x/api/utils/cryptography#MerkleProof)
- [Uniswap MerkleDistributor](https://github.com/Uniswap/merkle-distributor): diarsipkan, dan leaf-nya adalah `keccak256(abi.encodePacked(index, account, amount))`, sehingga proof-nya tidak cocok dengan kontrak ini
- [Dokumentasi Foundry](https://getfoundry.sh)
- [Dokumentasi RainbowKit](https://rainbowkit.com/docs/introduction)
- [Dokumentasi wagmi 2](https://2.x.wagmi.sh). Aplikasi menggunakan wagmi 2, karena RainbowKit 2 belum mendukung wagmi 3. wagmi.sh menampilkan dokumentasi v3.
- [Snowtrace testnet](https://testnet.snowtrace.io)
- [Faucet Fuji](https://go.team1.network/faucet)
- [Dokumentasi Avalanche](https://go.team1.network/docs)
