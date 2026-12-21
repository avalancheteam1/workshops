# Livro de visitas on-chain

## Visão geral

Você faz o deploy de um livro de visitas on-chain bem simples na testnet Fuji da Avalanche e coloca um app web funcionando na frente dele. Qualquer pessoa pode chamar `sign(message)`; o mural se preenche ao vivo, com links para as transações no Snowtrace quando disponíveis. Toda entrada é permanente, pode ser lida por qualquer um e pertence à carteira que a escreveu. Não existe função de admin capaz de editar ou apagar entradas.

O contrato é o [`Guestbook.sol`](../assets/Guestbook.sol). O projeto completo (contratos Foundry, testes, script de deploy e o app Next.js) está no [repositório de código](https://github.com/ahmedali8/avalancheteam1-builders-brunch-workshops/tree/main/packages/guestbook):

```text
packages/guestbook/
├── contracts/     Foundry: Solidity 0.8.36, forge-std, dependências gerenciadas pelo bun
└── app/           Next.js + wagmi + RainbowKit + viem + Tailwind + Biome
```

## Objetivos de aprendizagem

- Ler um contrato pequeno que guarda dados de cada usuário e emite um evento a cada escrita.
- Testar, fazer deploy e verificar um contrato na Fuji com o Foundry, sem chave privada em texto puro no disco.
- Conectar um app Next.js ao contrato com wagmi e RainbowKit.
- Montar um feed ao vivo a partir de uma leitura paginada e de uma inscrição em eventos, sem indexador.

## Pré-requisitos

- Ter concluído [Primeiros passos com a Avalanche](../../getting-started/pt-BR/README.md): uma carteira na Fuji com AVAX de teste.
- Uma carteira **descartável** com saldo do [faucet da Fuji](https://go.team1.network/faucet). O faucet permite um pedido por conta a cada 24 horas; se você já pediu hoje, envie AVAX de teste da sua carteira do Primeiros passos. Nunca use em um workshop uma carteira que guarda fundos reais.
- [Foundry](https://getfoundry.sh) (`forge`, `cast`): `curl -L https://getfoundry.sh/install | bash`, depois abra um terminal novo e rode `foundryup`
- [Bun](https://bun.com/docs/installation): `curl -fsSL https://bun.sh/install | bash`
- [just](https://just.systems/man/en/packages.html), o executor de tarefas dos contratos: `brew install just` no macOS, `apt install just` no Debian 13 ou Ubuntu 24.04, ou `cargo install just`

## Workshop

### Parte 1: Leia o contrato

Abra o [`Guestbook.sol`](../assets/Guestbook.sol). Ele tem três partes:

- **Armazenamento.** Uma struct `Entry` (`signer`, `message`, `timestamp`) em um array privado. `signer` é o `msg.sender`, e é isso que faz cada entrada pertencer à sua carteira.
- **`sign(string message)`.** Recusa mensagens vazias e qualquer coisa acima de `MAX_MESSAGE_LENGTH` (280 bytes), adiciona a entrada e emite `Signed`. O limite de tamanho limita o gás de cada chamada.
- **Leituras.** `total()` para o contador, e `getEntries(offset, limit)`, que devolve uma página com as entradas mais novas primeiro. A paginação mantém toda leitura limitada, por maior que o mural fique.

Repare no que não existe: nenhum owner, nenhum `delete`, nenhum upgrade. Ninguém, nem quem fez o deploy, consegue mudar uma entrada depois que ela foi escrita.

### Parte 2: Baixe o código e rode os testes

O comando do Bun instala as dependências do workspace e fixa o app do livro de visitas no Next.js 16.5.3, que inclui as [correções de segurança de dezembro](https://nextjs.org/blog/december-2026-security-release).

```sh
git clone https://github.com/ahmedali8/avalancheteam1-builders-brunch-workshops
cd avalancheteam1-builders-brunch-workshops
bun add --cwd packages/guestbook/app --exact next@16.5.3 --ignore-scripts
cd packages/guestbook/contracts
just test                      # 7 testes, todos passando
```

O Bun também instala as dependências do Solidity. O Foundry procura `forge-std/` em `node_modules` com as configurações de `foundry.toml` e `remappings.txt`.

### Parte 3: Faça o deploy na Fuji

Importe a sua chave descartável no keystore criptografado do Foundry, para que ela nunca seja gravada no `.env` nem no repositório:

```sh
just wallet-import             # cole a chave uma vez e defina uma senha
cp .env.example .env           # defina DEPLOYER_ADDRESS com o endereço que o wallet-import mostrou
```

O `.env` guarda só valores públicos: `FUJI_RPC_URL` (o endpoint público funciona) e `DEPLOYER_ADDRESS`. Ele é ignorado pelo git.

Simule e depois faça o deploy:

```sh
just deploy-fuji               # simulação, nenhuma transação é enviada
just deploy-fuji-live          # mostra "Guestbook deployed at: 0x…"
```

Copie o endereço mostrado. O app precisa dele.

Verifique o código-fonte no Snowtrace para que qualquer pessoa leia o que está prestes a assinar. O Snowtrace usa o Routescan, que não precisa de chave de API:

```sh
just verify-fuji 0xYourAddress
```

A verificação é uma etapa separada de propósito. Juntar `--verify` ao deploy deixaria uma API de explorer instável fazer a receita falhar depois que o contrato já está na chain.

O repositório compila com Solidity 0.8.36 e `evm_version = "prague"`. A C-Chain roda Cancun. Para este contrato, `prague` gera o mesmo bytecode que `cancun`, então o contrato publicado está correto. Mas o `forge test` passa a simular um fork que a Fuji não roda, e os números de gás locais podem ser diferentes dos da Fuji. Se quiser que batam, defina `evm_version = "cancun"` no `foundry.toml`.

### Parte 4: Rode o app

```sh
cd ../app
cp .env.local.example .env.local   # troque o NEXT_PUBLIC_GUESTBOOK_ADDRESS_FUJI que já vem preenchido pelo seu endereço
bun run dev                        # http://localhost:3000
```

O arquivo de exemplo vem com o endereço do contrato do autor. Se você deixar assim, vai assinar o livro de visitas do autor, não o seu.

Conecte uma carteira (Core ou MetaMask), digite uma mensagem e clique em **Sign**. A entrada aparece no mural quando o recibo é confirmado, normalmente em poucos segundos na Fuji. Se aparecer um link da transação, clique nele para abrir no Snowtrace. Se o link não aparecer, busque o endereço do seu contrato no [Snowtrace](https://testnet.snowtrace.io) e abra a transação na lista.

O feed não tem indexador. Ele lê `getEntries` direto e acompanha o evento `Signed` para atualizar ao vivo. Os links de transação vêm de uma busca nos logs `Signed` dos últimos 2000 blocos, porque um contrato não consegue devolver o hash da própria transação. Entradas mais antigas que isso aparecem sem link. O RPC público da Fuji agora limita `eth_getLogs` a 100 blocos (conferido em 2026-12-09), então com ele a busca falha e nenhuma entrada ganha link. O mural continua funcionando. Para ter os links, defina `NEXT_PUBLIC_FUJI_RPC_URL` no `.env.local` com uma URL de RPC segura para uso no navegador, que aceite consultas de logs de 2000 blocos e não contenha credenciais secretas.

**Para quem facilita o workshop:** desde o upgrade Helicon (setembro de 2026, ACP-194), a C-Chain aceita um bloco primeiro e o executa logo depois. O recibo aparece quando o bloco é executado, então o mural continua atualizando em segundos. A tag de bloco `finalized` agora fica pelo menos 5 segundos atrás de `latest`.

### Parte 5: Assinem juntos

Compartilhe a URL do app (ou um QR code) com a sala e peça para todo mundo assinar com a própria carteira. Veja o feed se preencher ao vivo e abra os links de transação disponíveis no Snowtrace para ver quem assinou o quê. Se não houver links, procure o endereço do contrato lá.

### Opcional: Rode localmente no anvil

Sem faucet, sem testnet. Dois terminais em `contracts/`:

```sh
just anvil                     # terminal 1: nó local, chain id 31337, blocos a cada 1s
just deploy-local              # terminal 2: faz o deploy com a conta de dev pública #0 do anvil
```

Em um anvil novo, o endereço é `0x5FbDB2315678afecb367f032d93F642f64180aa3`. Coloque esse endereço no `.env.local` como `NEXT_PUBLIC_GUESTBOOK_ADDRESS_LOCAL` e aponte a sua carteira para `http://127.0.0.1:8545` (chain id `31337`). Para conferir o contrato sem o app, rode `just smoke-local 0x5FbDB2315678afecb367f032d93F642f64180aa3`.

## Exercícios

1. **Quebre o contrato.** Chame `sign("")` com `cast send` e leia o revert `InvalidMessageLength`.
2. **Pagine.** Chame `getEntries` com `cast call` usando valores diferentes de `offset` e `limit`. O que ele devolve quando o `offset` passa do fim?
3. **Desafio extra.** Adicione uma `tip` para que quem assina possa anexar AVAX à entrada. Que riscos novos aparecem quando o contrato guarda fundos?

## Próximos passos

- Compare com o [Construa seu primeiro dApp](../../build-your-first-dapp/pt-BR/README.md), que chama um contrato de uma única página HTML, sem framework.
- Adicione um indexador quando o mural passar da janela de 2000 blocos de logs.

## Recursos

- [Repositório de código](https://github.com/ahmedali8/avalancheteam1-builders-brunch-workshops/tree/main/packages/guestbook)
- [Foundry book](https://getfoundry.sh)
- [Documentação do wagmi v2](https://2.x.wagmi.sh) (o app usa o wagmi 2, porque o RainbowKit 2 exige essa versão; o wagmi.sh agora documenta a v3)
- [Documentação do RainbowKit](https://rainbowkit.com/docs/introduction)
- [Snowtrace testnet](https://testnet.snowtrace.io)
- [Faucet da Fuji](https://go.team1.network/faucet)
- [Documentação da Avalanche](https://go.team1.network/docs)
