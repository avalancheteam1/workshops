# Primeiros passos com a Avalanche

## Visão geral

Neste workshop você configura uma carteira, pega AVAX de teste no faucet da testnet Fuji, envia sua primeira transação e a encontra num explorador de blocos. No final, você entende o que é a Primary Network, por que a Avalanche tem mais de uma chain e onde ficam os smart contracts.

## Objetivos de aprendizagem

- Explicar a Primary Network e suas três chains (P-Chain, X-Chain, C-Chain) em uma frase cada.
- Instalar a carteira Core e mudá-la para a testnet Fuji.
- Receber fundos do faucet num endereço e enviar uma transação.
- Encontrar uma transação e um endereço no explorador da Fuji.
- Adicionar a C-Chain da Fuji a qualquer carteira EVM pela URL de RPC e pelo chain ID.

## Pré-requisitos

- Um computador com Chrome, Brave ou Firefox.
- Nenhuma experiência prévia com blockchain. Nenhum saldo prévio.

## Workshop

### Parte 1: O que é a Avalanche? (10 min)

A Avalanche é uma rede de blockchains. A **Primary Network**, validada por quem faz staking de AVAX, tem três chains:

| Chain | Para que serve | Você usa para |
|---|---|---|
| P-Chain | Plataforma: validadores, staking, criação de novas blockchains | Fazer staking, lançar uma L1 |
| X-Chain | Exchange: transferências rápidas de ativos | Hoje, raramente |
| C-Chain | Contratos: uma chain EVM | Quase tudo: dApps, tokens, NFTs |

Além da Primary Network, qualquer pessoa pode lançar a sua própria **Avalanche L1** (antes chamada de Subnet), com seus próprios validadores, token de gás e regras. Os validadores de uma L1 acompanham só a P-Chain e pagam uma taxa na P-Chain. O workshop `build-your-first-dapp` fica na C-Chain. Os workshops seguintes tratam de L1s.

Duas redes importam para você:

- **Mainnet**: AVAX de verdade, com valor real.
- **Testnet Fuji**: AVAX de teste gratuito, mesmo software. Tudo neste workshop acontece na Fuji.

### Parte 2: Instale a carteira Core (10 min)

1. Instale a extensão Core para navegador em <https://go.team1.network/core>.
2. Crie uma carteira nova. Anote a frase de recuperação em papel. Nunca digite essa frase em um site.
3. Clique no ícone de engrenagem (Settings) e ative o **Testnet mode**. O saldo passa a mostrar a Fuji.
4. Copie o seu endereço da C-Chain (começa com `0x`).

Se você já usa MetaMask ou outra carteira EVM, adicione a Fuji manualmente:

| Campo | Valor |
|---|---|
| Nome da rede | Avalanche Fuji C-Chain |
| URL de RPC | `https://api.avax-test.network/ext/bc/C/rpc` |
| Chain ID | `43113` |
| Símbolo da moeda | `AVAX` |
| Explorador | `https://testnet.snowtrace.io` |

### Parte 3: Crie uma conta no Builder Hub (5 min)

O Avalanche Builder Hub é onde ficam a documentação, os cursos da Academy e o faucet. Crie uma conta em https://go.team1.network/builderhub e entre nela. Você vai precisar dela no próximo passo e em todos os workshops seguintes.

### Parte 4: Pegue AVAX de teste (5 min)

1. Abra o faucet em https://go.team1.network/faucet e entre na sua conta.
2. Conecte a Core (com o Testnet mode ativado). Clique em **Request tokens** no cartão da **C-Chain** da Fuji. Os tokens vão para a carteira conectada.
3. Em até um minuto, o saldo na Core é atualizado.

O faucet envia 0,5 AVAX, uma vez por conta a cada 24 horas, e só para endereços com 1 AVAX ou menos. Os workshops seguintes usam esta mesma carteira, então guarde-a.

### Parte 5: Envie uma transação (5 min)

1. Forme uma dupla. Troquem endereços.
2. Na Core, clique em **Send**, cole o endereço da sua dupla e envie 0,1 AVAX.
3. Anote o hash da transação que a Core mostra.
4. Abra https://testnet.snowtrace.io e cole o hash. Encontre:
   - o número do bloco
   - o gás usado e a taxa paga
   - os endereços `from` e `to`
5. Clique no seu endereço. Agora você vê todas as transações das quais ele participou. Isso é público, para sempre.

Discussão: o que "finalidade" significa aqui, e quanto tempo levou?

**Para facilitadores:** desde o upgrade Helicon (setembro de 2026, ACP-194), a C-Chain primeiro aceita um bloco e logo depois o executa. Aceito é final: o bloco não pode ser revertido. O recibo aparece quando o bloco é executado. No JSON-RPC, `latest` é o último bloco executado e `finalized` é o último bloco liquidado. A liquidação vem pelo menos 5 segundos depois da execução, então `finalized` fica alguns blocos atrás de `latest`.

### Parte 6: Leia a chain sem carteira (10 min)

Toda carteira conversa com um nó por JSON-RPC. Você pode fazer o mesmo com `curl`:

```sh
curl -s https://api.avax-test.network/ext/bc/C/rpc \
  -H 'content-type: application/json' \
  -d '{"jsonrpc":"2.0","id":1,"method":"eth_getBalance","params":["0xSEU_ENDERECO","latest"]}'
```

O resultado é o seu saldo em wei, como uma string hexadecimal. Divida por 10^18 para ter o valor em AVAX.

Teste também `eth_blockNumber` e `eth_chainId`. Todo frontend de dApp que você construir faz exatamente isso por baixo dos panos.

## Exercícios

1. **Conferindo o chain ID.** Chame `eth_chainId` e converta o resultado hexadecimal para decimal. Ele bate com a tabela da Parte 2?
2. **Conta da taxa.** Para a sua transação da Parte 5, calcule taxa = gás usado × preço do gás a partir da página do explorador. Compare com a taxa mostrada.
3. **Caça no explorador.** Encontre o bloco mais recente da Fuji. Quantas transações ele tinha? Quantos segundos se passaram desde o bloco anterior?
4. **Desafio extra.** Adicione a Fuji a uma segunda carteira (MetaMask) e importe a mesma frase de recuperação. Confirme que as duas carteiras mostram o mesmo endereço e o mesmo saldo. Depois, apague essa carteira.

**Para facilitadores (Exercício 2):** desde o Helicon, uma transação paga pelo menos metade do seu limite de gás: gás cobrado = máximo(gás usado, limite de gás / 2). O "gás usado" no recibo e no explorador já é esse gás cobrado, então a conta continua batendo. Uma carteira que define um limite de gás alto paga pelo menos metade dele.

## Próximos passos

- Continue com [Build Your First dApp](../../build-your-first-dapp/en/README.md): publique um contrato na Fuji e chame esse contrato a partir de uma página web.
- Leia a visão geral da arquitetura da Avalanche na documentação indicada abaixo.

## Recursos

- [Documentação da Avalanche](https://go.team1.network/docs)
- [Carteira Core](https://go.team1.network/core)
- [Builder Hub](https://go.team1.network/builderhub)
- [Faucet da Fuji](https://go.team1.network/faucet)
- [Explorador da Fuji (Snowtrace)](https://testnet.snowtrace.io)
- [Endpoints públicos de RPC](https://build.avax.network/integrations#RPC%20Endpoints)
