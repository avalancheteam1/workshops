# Construa seu primeiro dApp

## Visão geral

Você escreve um contrato pequeno em Solidity, um contador compartilhado: um número que qualquer pessoa pode ler, qualquer pessoa pode incrementar em um, e só quem fez o deploy pode zerar, com um evento anunciando cada incremento. Depois faz o deploy na C-Chain da Fuji com o Foundry e chama o contrato de uma única página HTML pela sua carteira. Sem framework, sem etapa de build. No fim, você terá visto o caminho completo de uma transação: navegador → carteira → nó RPC → contrato → evento → navegador.

![Arquitetura: o index.html conversa com a carteira, a carteira conversa com a Fuji](../assets/architecture.svg)

## Objetivos de aprendizagem

- Compilar e fazer deploy de um contrato com o Foundry.
- Ler o estado do contrato e enviar uma transação com o `cast`.
- Verificar um contrato no Snowtrace para que outras pessoas possam ler o código-fonte.
- Chamar um contrato a partir de uma página web com ethers.js e reagir aos eventos dele.
- Explicar a diferença entre uma leitura (gratuita, instantânea) e uma escrita (assinada, paga, confirmada).

## Pré-requisitos

- Ter concluído [Primeiros passos com a Avalanche](../../getting-started/pt-BR/README.md): carteira na Fuji com AVAX de teste.
- Um terminal e um editor de texto (por exemplo, VS Code).
- python3

## Workshop

### Parte 1: Instale o Foundry (5 min)

O [Foundry](https://getfoundry.sh) é o conjunto de ferramentas que você vai usar no resto do workshop: o `forge` compila, faz deploy e verifica, e o `cast` conversa com uma chain pelo terminal.

```sh
curl -L https://getfoundry.sh/install | bash
```

Abra um terminal novo para que o shell carregue `~/.foundry/bin` e instale o Foundry:

```sh
foundryup
forge --version
```

No Windows, rode isso dentro do WSL.

### Parte 2: Escreva o contrato (10 min)

Crie o projeto:

```sh
forge init counter && cd counter
rm -rf src/* test/* script/*
```

Fixe a versão do compilador antes de compilar. O Solidity 0.8.30 e as versões mais novas usam Prague ou mais recente por padrão, mas a C-Chain da Avalanche roda Cancun. O `forge init` já escreveu uma tabela `[profile.default]` no `foundry.toml`. Adicione estas duas linhas embaixo dela:

```toml
solc = "0.8.28"
evm_version = "cancun"   # a C-Chain roda Cancun
```

Agora escreva você mesmo o `src/Counter.sol`, em três etapas. Rode `forge build` depois de cada uma: um contrato que não compila ensina mais com 5 linhas do que com 50.

**Etapa 1: estado.** Um número que qualquer pessoa pode ler.

```solidity
// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

contract Counter {
    uint256 public count;
}
```

`public` em uma variável de estado faz o compilador gerar um getter `count()` para você. Esse é todo o lado de leitura do seu dApp.

**Etapa 2: comportamento e um evento.** Adicione dentro do contrato:

```solidity
    event Incremented(address indexed by, uint256 newCount);

    function increment() external {
        count += 1;
        emit Incremented(msg.sender, count);
    }
```

`msg.sender` é quem assinou a transação. O evento é como o mundo externo fica sabendo da mudança sem ficar consultando o contrato o tempo todo. A Parte 6 se inscreve nesse evento.

**Etapa 3: controle de acesso.** O contador é público, mas zerá-lo não deveria ser. Adicione um construtor e uma função protegida:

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

`immutable` é definido uma única vez no deploy e fica gravado no bytecode: é mais barato de ler do que o storage e impossível de mudar depois.

Compare com a versão de referência em [`Counter.sol`](../assets/Counter.sol). A sua deve ser igual, tirando a ordem. Três perguntas para discutir com quem está ao seu lado:

1. Por que `owner` é `immutable` e não uma variável de estado comum?
2. O que o `emit` faz de fato, e quem consegue ver o evento?
3. O que acontece se alguém que não é o owner chamar `reset()`?

### Parte 3: Faça o deploy na Fuji (10 min)

Fazer deploy custa gas, então você precisa de uma conta com saldo, e da chave privada dela em texto puro na sua máquina. Use **apenas uma conta descartável de testnet**. Nunca coloque uma chave que guarda fundos reais em uma variável de shell, em um `.env` ou em um workshop.

Crie uma conta nova:

```sh
cast wallet new
```

O comando mostra um endereço e uma chave privada. O endereço é público: compartilhe, mande fundos, cole onde quiser. A chave privada é a conta: quem tem a chave controla os fundos, então mantenha a chave neste terminal e use só para desenvolvimento.

Importe essa chave no Core para que o navegador use a mesma conta: Core → seletor de contas → **Add account** → **Import private key** → cole a chave. A Parte 6 precisa dessa conta no navegador para assinar pela página web.

Depois mande fundos para ela: no Core, mude para a sua conta do Primeiros passos e envie 0.2 AVAX para o novo endereço. O faucet permite um pedido por conta do Builder Hub a cada 24 horas, então um segundo pedido no mesmo dia falha. Confira se o valor chegou:

```sh
cast balance <your-address> --rpc-url https://api.avax-test.network/ext/bc/C/rpc --ether
```

Já tem uma conta da Fuji com saldo do [Primeiros passos](../../getting-started/pt-BR/README.md)? Exporte a chave dela no lugar (no Core: Settings → Advanced → Show private key), desde que seja uma conta só de testnet.

Coloque a chave e o endpoint RPC em um `.env` na raiz do projeto, para não colar os dois em todo comando. Crie o arquivo no seu editor com a sua própria chave:

```sh
PRIVATE_KEY=0x...   # a chave do cast wallet new
RPC=https://api.avax-test.network/ext/bc/C/rpc
```

Confirme que o .env está no .gitignore (o Foundry já faz isso por padrão).

Agora faça o deploy:

```sh
# carrega o .env
source .env
# faz o deploy
forge create src/Counter.sol:Counter --rpc-url $RPC --private-key $PRIVATE_KEY --broadcast
```

Anote o endereço em `Deployed to:`. Abra esse endereço em https://testnet.snowtrace.io. O contrato existe, mas o explorer só mostra o bytecode.

### Parte 4: Converse com o contrato pelo terminal (5 min)

```sh
COUNTER=0x...   # o seu endereço de 'Deployed to:'

cast call $COUNTER "count()(uint256)" --rpc-url $RPC            # leitura: gratuita, sem carteira
cast send $COUNTER "increment()" --rpc-url $RPC --private-key $PRIVATE_KEY   # escrita: assinada, paga
cast call $COUNTER "count()(uint256)" --rpc-url $RPC
```

### Parte 5: Verifique o código-fonte (15 min)

On-chain, um contrato é só bytecode: ninguém consegue dizer o que ele faz, e nenhum explorer consegue oferecer um botão de chamada que funcione. A verificação envia o seu código-fonte e prova que ele compila exatamente para aquele bytecode, para que qualquer pessoa leia o que está prestes a assinar.

O Snowtrace usa o Routescan, que faz a verificação por um endpoint compatível com o Etherscan para cada chain:

```sh
forge verify-contract $COUNTER src/Counter.sol:Counter \
  --chain 43113 \
  --verifier-url 'https://api.routescan.io/v2/network/testnet/evm/43113/etherscan' \
  --etherscan-api-key verifyContract \
  --compiler-version 0.8.28 --watch
```

Recarregue a página do Snowtrace. A aba **Contract** agora mostra o seu código-fonte e deixa qualquer pessoa chamar `count()` pelo navegador. A verificação transforma "confie em mim" em "leia você mesmo".

### Parte 6: A página web (15 min)

Salve o [`index.html`](../assets/index.html) como `web/index.html` no seu projeto e defina `ADDRESS` com o endereço do seu contrato. Ele fica em uma pasta própria de propósito: o `python3 -m http.server` serve tudo o que está abaixo da pasta onde você o inicia, e a raiz do projeto guarda o `.env`.

```sh
mkdir -p web   # depois coloque o index.html nela
cd web && python3 -m http.server 8000
```

Abra http://localhost:8000, clique em **Increment**, aprove na carteira e veja o contador mudar.

Agora leia o arquivo. Encontre onde cada uma destas coisas acontece e marque com um comentário:

- o contrato é **lido** sem quem assine
- a carteira recebe o pedido para **mudar para a Fuji**
- a transação é **assinada** e **enviada**
- a página **espera a confirmação**
- a página **escuta eventos** das transações de outras pessoas

Peça para todo mundo na sala clicar em Increment no mesmo endereço de contrato. A linha de status mostra cada incremento, seja de quem for.

## Exercícios

1. **Controle de acesso.** Adicione um botão `reset` que só aparece quando a conta conectada é a owner. Dica: adicione `"function owner() view returns (address)"` à ABI.
2. **Gas.** Faça o deploy de um segundo Counter. Compare o gas do deploy com o gas de uma chamada de `increment()`. Por que a diferença é tão grande?
3. **Quebre o contrato.** Chame `reset()` de uma conta que não é a owner com `cast send`. Leia o motivo do revert na saída.
4. **Desafio extra.** Troque `count += 1` por `count += amount`, com um parâmetro. Faça o deploy de novo, atualize a ABI no `index.html` e adicione um campo de entrada.

## Próximos passos

- Leve o contrato para um teste do Foundry (`forge test`) antes de adicionar mais funcionalidades.
- Tente o mesmo deploy na sua própria L1 da Avalanche em um workshop seguinte.
- Construa uma versão full-stack com Next.js e wagmi no workshop [On-chain Guestbook](../../guestbook/en/README.md) (em inglês).

## Recursos

- [Foundry book](https://getfoundry.sh)
- [Documentação do ethers.js v6](https://docs.ethers.org/v6/)
- [Snowtrace testnet](https://testnet.snowtrace.io)
- [Faucet da Fuji](https://go.team1.network/faucet)
- [Routescan: verificação com o Foundry](https://info.routescan.io/en/articles/11992459-deploying-and-verifying-contracts-foundry)
- [Quickstart do Foundry na Avalanche](https://build.avax.network/academy/blockchain/solidity-foundry/03-smart-contracts/03-foundry-quickstart)
- [Documentação da Avalanche](https://go.team1.network/docs)
