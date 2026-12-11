# Planejamento VLSM — 172.16.0.0/16

Projeto de redes: dimensionar e distribuir as sub-redes de uma empresa fictícia com a matriz em São Paulo, três filiais e três links ligando as filiais à Matriz, usando VLSM (Variable Length Subnet Mask) dentro do bloco `172.16.0.0/16`.

Fiz à mão primeiro. Depois conferi a conta com um script em Python (`vlsm.py`, só biblioteca padrão) que reproduz a tabela e garante que nenhum bloco se sobrepõe.

## O cenário

| Setor | Hosts necessários |
| --- | --- |
| São Paulo (Matriz) | 1000 |
| Rio de Janeiro | 400 |
| Curitiba | 120 |
| Salvador | 50 |
| Link São Paulo–Rio | 2 |
| Link São Paulo–Curitiba | 2 |
| Link São Paulo–Salvador | 2 |
| **Total de hoje** | **1576** |

São 1570 computadores nas quatro unidades, mais 6 hosts dos três links ponto a ponto. O bloco `/16` tem 65.534 hosts úteis. Os 1576 cabem com folga, então a empresa pode crescer sem trocar de bloco.

## O método (4 passos, vale para qualquer filial)

1. **Somar o desperdício fixo:** hosts necessários + 2 (endereço de rede + broadcast) = total de endereços.
2. **Achar a próxima potência de 2** que cabe esse total. É o tamanho do bloco.
3. **O expoente dessa potência é o número de bits de host.** Ex.: bloco de 128 = 2⁷, então 7 bits de host.
4. **O prefixo é 32 − bits de host.** Ex.: 32 − 7 = **/25**.

Depois de achar o tamanho certo, distribuir do **maior para o menor**, começando no início do bloco, para cada rede começar num endereço alinhado ao seu tamanho.

## Resultado

| Setor | Hosts | Rede | Máscara | Endereços úteis | Faixa útil | Broadcast |
| --- | --- | --- | --- | --- | --- | --- |
| São Paulo (Matriz) | 1000 | `172.16.0.0/22` | 255.255.252.0 | 1022 | 172.16.0.1 – 172.16.3.254 | 172.16.3.255 |
| Rio de Janeiro | 400 | `172.16.4.0/23` | 255.255.254.0 | 510 | 172.16.4.1 – 172.16.5.254 | 172.16.5.255 |
| Curitiba | 120 | `172.16.6.0/25` | 255.255.255.128 | 126 | 172.16.6.1 – 172.16.6.126 | 172.16.6.127 |
| Salvador | 50 | `172.16.6.128/26` | 255.255.255.192 | 62 | 172.16.6.129 – 172.16.6.190 | 172.16.6.191 |
| Link São Paulo–Rio | 2 | `172.16.6.192/30` | 255.255.255.252 | 2 | 172.16.6.193 – 172.16.6.194 | 172.16.6.195 |
| Link São Paulo–Curitiba | 2 | `172.16.6.196/30` | 255.255.255.252 | 2 | 172.16.6.197 – 172.16.6.198 | 172.16.6.199 |
| Link São Paulo–Salvador | 2 | `172.16.6.200/30` | 255.255.255.252 | 2 | 172.16.6.201 – 172.16.6.202 | 172.16.6.203 |

Próximo endereço livre depois do último bloco: `172.16.6.204`.

Folga por filial: São Paulo +22 endereços, Rio +110, Curitiba +6, Salvador +12. Os links `/30` usam exatamente os 2 hosts úteis. Nada sobra, nada falta.

## Segurança lógica: por que não uma rede /16 única?

Numa rede única, um computador infectado pode afetar todos, porque todos estão no mesmo domínio. O broadcast é uma mensagem para todos dentro daquele domínio. Com 1570 hosts na mesma rede, toda vez que um broadcast é enviado, os 1570 precisam interpretar a mensagem, o que gera tráfego indesejado. Se um malware começa a mandar broadcast sem parar, os switches replicam para todo mundo e a rede fica sobrecarregada, a ponto de o tráfego importante não passar. É a tempestade de broadcast.

Com a rede segmentada em sub-redes VLSM, cada filial é um domínio de broadcast separado, e o roteador não repassa broadcast para outra sub-rede. A comunicação com uma rede específica fica isolada. Se a rede de Salvador, com 50 hosts, cai, a do Rio continua operando com seus 400 hosts. Também dá para aplicar regras no roteador/firewall controlando quem pode falar com quem, por setor.

## Diagrama e hardware

```text
                    São Paulo (Matriz)
                    172.16.0.0/22
                          |
        +-----------------+-----------------+
        |                 |                 |
Link SP–Rio        Link SP–Curitiba   Link SP–Salvador
172.16.6.192/30    172.16.6.196/30    172.16.6.200/30
        |                 |                 |
 Rio de Janeiro       Curitiba          Salvador
 172.16.4.0/23      172.16.6.0/25    172.16.6.128/26
```

Cada filial se liga à Matriz por um link ponto a ponto `/30`, com um endereço útil para o roteador de cada lado. O broadcast de cada unidade fica dentro da sua própria sub-rede. O tráfego entre unidades passa pelos roteadores, onde dá para aplicar regras de firewall/ACL por setor.

Hardware básico por unidade (quantidade de switches estimada só pelas portas de acesso, sem contar uplinks e redundância):

| Unidade | Roteador | Switches de acesso de 48 portas (estimativa) |
| --- | --- | --- |
| São Paulo (Matriz) | 1, com interfaces para os 3 links WAN e firewall | 21 para 1000 hosts |
| Rio de Janeiro | 1 | 9 para 400 hosts |
| Curitiba | 1 | 3 para 120 hosts |
| Salvador | 1 | 2 para 50 hosts |

Além disso: cabeamento estruturado Cat6, patch panels e racks em cada unidade, e os links WAN contratados ligando cada filial à Matriz.

## Erros que encontrei no caminho (e corrigi)

- **Curitiba como /24:** 120 hosts + 2 = 122, que cabe em 128. O bloco certo é /25, não /24. Com /24 a tabela final se sobrepunha.
- **65.534 não é “o IP da rede e o broadcast”:** 65.534 é a quantidade de hosts *úteis* no /16 (65.536 − 2). O endereço de rede é `172.16.0.0` e o broadcast é `172.16.255.255` — dois endereços, não 65.534.
- **Passos 3 e 4 enrolados:** nada de dividir por 32. Passo 3 = expoente vira bits de host. Passo 4 = prefixo = 32 − bits de host.

## Como rodar a verificação

```bash
python3 vlsm.py
```

Saída esperada: a tabela acima, linha por linha, terminando em `Próximo endereço livre: 172.16.6.204`. O script usa `ipaddress` (biblioteca padrão), ordena do maior para o menor, aloca a partir de `172.16.0.0/16` e falha se qualquer bloco escapar do /16 ou se dois blocos se sobrepuserem.

## O que aprendi

O tamanho certo de cada rede não é “o número de hosts”. É a menor potência de 2 que cabe hosts + rede + broadcast. Distribuir do maior para o menor, começando pela Matriz em São Paulo, é o que mantém tudo alinhado, sem sobreposição. Segmentar também isola cada filial no seu próprio domínio de broadcast, então um problema numa unidade não derruba as outras.
