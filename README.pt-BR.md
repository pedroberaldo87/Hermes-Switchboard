# Hermes Switchboard

<div align="center">

# Todos os limites. Uma chave só.

Você quer saber quanto resta em cada plano de IA.<br>Não quer abrir três sites para descobrir.

**O Hermes Switchboard mostra os limites das suas contas no Hermes e troca de conta em todos os perfis de uma vez.**

[English](README.md) · **Português**

[![Estrelas no GitHub](https://img.shields.io/github/stars/pedroberaldo87/hermes-switchboard?style=for-the-badge&logo=github)](https://github.com/pedroberaldo87/hermes-switchboard/stargazers)
[![Licença: MIT](https://img.shields.io/badge/license-MIT-yellow.svg?style=for-the-badge)](LICENSE)
![Hermes Agent ≥ 1.0.8](https://img.shields.io/badge/Hermes%20Agent-%E2%89%A5%201.0.8-blueviolet?style=for-the-badge)

[Recursos](#recursos) · [Instalação](#instalação) · [Uso](#uso) · [Privacidade](#privacidade) · [Como funciona](#como-funciona)

**Se o Hermes Switchboard for útil para você, uma estrela neste repositório ajuda outras pessoas a encontrá-lo.**

</div>

![Capa do Hermes Switchboard: estátua grega de Hermes como telefonista, ligando um cabo azul aceso numa mesa telefônica, ao lado de dois medidores, um baixo e um cheio](assets/hermes-switchboard.jpg)

### O que o Hermes Switchboard faz

<table>
<tr>
<td valign="top">
<ul>
<li><b>Limites na barra, sempre à vista</b></li>
<li><b>Todos os limites de cada conta num pop-up</b></li>
<li><b>Diz se o limite dura até renovar</b></li>
</ul>
</td>
<td valign="top">
<ul>
<li><b>Um clique troca de conta, em uma máquina ou em todas</b></li>
<li><b>Se um perfil falhar, aquela máquina volta atrás</b></li>
<li><b>Funciona no chat também, com <code>/accounts</code></b></li>
</ul>
</td>
</tr>
</table>

**O Hermes guarda seus logins. O plugin escolhe qual deles cada perfil usa.**

![O pop-up com dados de exemplo: Claude em 86 por cento com duas contas de reserva abaixo, OpenAI em 34 por cento com uma, e a barra embaixo mostrando as duas](docs/screenshots/hero.png)

<p align="center"><sub>Todas as contas lado a lado, com dados de exemplo. A barra fica embaixo.</sub></p>

## Sobre

| Faz | Não faz |
|:---|:---|
| Mostra os limites que o Hermes consegue ler | Inventa um número quando o provedor não dá nenhum |
| Troca a conta em todos os perfis, ou em nenhum | Troca de conta sozinho, a menos que você ligue isso |
| Abre o login do provedor para mais uma conta | Pede senha ou guarda token |
| Troca a conta que o Hermes usa | Mexe nos apps do Claude, do ChatGPT ou do terminal |

> [!WARNING]
> Cada provedor tem regras próprias sobre usar mais de uma conta. Leia antes de adicionar a segunda.

> [!NOTE]
> A leitura dos limites foi **testada** com contas reais no macOS. A troca foi testada só com contas falsas. [O que rodou e o que não rodou](#recursos)

## Recursos

<table>
<tr>
<td width="50%" valign="top">
<p align="center">
<img src="docs/screenshots/change.png" alt="O pop-up depois de uma troca, com dados de exemplo: a conta Work está em uso e o rodapé oferece Undo" width="100%">
</p>
<h3>Troque de conta num clique</h3>
<p>Todos os perfis do Hermes mudam juntos.</p>
<ul><li>Outro clique desfaz</li><li>Se um perfil falhar, todos voltam</li></ul>
<p><kbd>Desktop</kbd> <kbd>Chat</kbd></p>
</td>
<td width="50%" valign="top">
<p align="center">
<img src="docs/screenshots/automatic.png" alt="Os ajustes da troca automática com dados de exemplo: ligada, em 90 por cento, a conta que renova primeiro e quais contas ela pode usar" width="100%">
</p>
<h3>Ou deixe trocar sozinho</h3>
<p>Desligado até você ligar.</p>
<ul><li>Você define a porcentagem e a ordem</li><li>Um ajuste para cada assinatura</li></ul>
<p><kbd>Desktop</kbd></p>
</td>
</tr>
</table>

<table>
<tr>
<td width="50%" valign="top">
<p align="center">
<img src="docs/screenshots/machines.png" alt="O pop-up com três máquinas e All escolhido, com dados de exemplo: cada conta de reserva tem o botão Use on all" width="100%">
</p>
<h3>Todas as máquinas de uma vez</h3>
<p>Para quem tem Hermes em mais de um computador.</p>
<ul><li>Escolha uma máquina, ou todas</li><li>Os logins nunca passam entre elas</li></ul>
<p><kbd>Desktop</kbd></p>
</td>
<td width="50%" valign="top">
<p align="center">
<img src="docs/screenshots/hover.png" alt="O resumo ao passar o mouse, com dados de exemplo: nesse ritmo o Claude acaba na segunda, e a OpenAI dura até renovar" width="100%">
</p>
<h3>Saiba antes de acabar</h3>
<p>Pare o mouse sobre a barra.</p>
<ul><li>Quando o limite acaba nesse ritmo</li><li>Avisos em 75% e em 90%</li></ul>
<p><kbd>Desktop</kbd></p>
</td>
</tr>
</table>

<details>
<summary><b>Todos os recursos</b></summary>

| Recurso | O que você ganha |
|:---|:---|
| **Barra** | O mesmo percentual do cartão da conta em uso, sem média. A reserva aparece ao lado quando qualquer limite chega a 75% de uso |
| **Mouse em cima** | Todos os limites da conta em uso e quando renovam |
| **Painel** | Escolha a máquina em cima e a conta embaixo. Cada cartão mostra os limites e quais máquinas usam a conta |
| **Todas as máquinas** | Troque de conta em tudo de uma vez. Ele diz onde ainda falta um login |
| **Troca automática** | Para cada assinatura: em qual porcentagem, para qual conta e se volta depois |
| **A conversa continua** | Com a troca automática ligada, a mensagem que o Claude recusa por limite esgotado vai de novo pela próxima conta, com o mesmo modelo e histórico |
| **Previsão** | Se o limite dura até renovar, ou quando acaba |
| **Avisos** | Um aviso em 75% e outro em 90%, com botão para trocar |
| **Descanso** | Deixe uma conta fora de uso até o limite dela renovar |
| **Uso por perfil** | Desligado até você ligar. Tokens que cada perfil gastou nos últimos 7 dias |
| **E-mails ocultos** | Para capturas e telas compartilhadas. No chat ficam sempre ocultos |

</details>

<details>
<summary><b>Assinaturas e o que cada uma mostra</b></summary>

| Assinatura | Limites | Trocar de conta | Adicionar conta |
|:---|:---|:---|:---|
| Claude (login do Agent SDK) | Sim | Sim | No pop-up, em qualquer máquina |
| OpenAI (login do Codex) | Sim | Sim | No pop-up |
| Google AI | Sim | Não, um login só | No plugin dele |
| Grok | Só a conta | Não testado | No pop-up |
| Nous Portal, OpenCode Go | Só a conta | Não testado | No Hermes |
| MiniMax, Qwen, Kimi, GitHub Copilot | Não testado | Não testado | No Hermes |

- **Claude** precisa do plugin oficial `claude-subscription-directsdk`.
- **Google AI** precisa do plugin oficial `google`.

</details>

<details>
<summary><b>O que rodou e o que não rodou</b></summary>

- **Testes automáticos:** o servidor e a tela, no macOS, com contas falsas.
  - Trocar, desfazer depois de uma falha e se recuperar depois de uma queda.
  - Duas trocas ao mesmo tempo.
  - O limite que acaba no meio da conversa, com o agente do próprio Hermes e respostas do Claude simuladas.
- **Contas reais:** a leitura de contas e limites rodou em três Macs.
- **Ainda não rodou:**
  - Uma troca entre duas contas reais, manual ou automática.
  - Linux e Windows.

</details>

## Instalação

| Você precisa de | Observações |
|:---|:---|
| Hermes Agent 1.0.8 ou mais novo | Com o app Desktop, para ter a barra |
| Uma assinatura logada no Hermes | Duas ou mais para trocar de conta |

1. Instale o plugin:

   ```bash
   hermes plugins install pedroberaldo87/hermes-switchboard/plugin --enable
   ```

2. No Hermes Desktop, abra **Hermes Market → Plugins** e ligue o **Hermes Switchboard**. No visual clássico, o menu se chama **Capabilities**.
3. Clique no item novo da barra.

- **Não aparece na lista?** Aperte `⌘K` (`Ctrl K` no Windows e no Linux) e rode **Reload desktop plugins**.
- **Mais de uma máquina:** instale em cada Hermes que você quer ver.
- **Mais de um perfil:** uma instalação mostra e troca a conta de todos.
  - Para a conversa continuar quando o limite do Claude acaba, instale também em cada perfil: `hermes --profile NOME plugins install pedroberaldo87/hermes-switchboard/plugin --enable`, e reinicie o Hermes.
- **Antes de desinstalar em cada máquina**, mande `/accounts release` num chat do Hermes para liberar as contas reservadas.
  - Confira cada assinatura. Se alguma não carregar ou uma conta continuar reservada, resolva o problema e tente de novo antes de remover o plugin.
  - Depois rode `hermes plugins remove hermes-switchboard`.

<details>
<summary><b>Por que <code>/accounts release</code> vem antes</b></summary>

- Ele devolve ao Hermes a escolha da conta, naquela máquina.
- As contas em descanso e as pastas de login do Claude voltam para a lista do Hermes.
- Sem ele, seus logins continuam no Hermes, e a última escolha que você fez também.
- **Já removeu?** Instale de novo, mande `/accounts release` e remova.

</details>

## Uso

| Onde | Experimente |
|:---|:---|
| Barra | Pare o mouse em cima, ou clique |
| Pop-up | **Usar** em outra conta. **Desfazer** volta atrás |
| Pop-up | O nome de uma conta, para ver os detalhes |
| Qualquer chat | `/accounts` para ver os limites |
| Qualquer chat | `/accounts use 2` para trocar de conta |

<details>
<summary><b>Quando a troca começa a valer</b></summary>

- **Claude:** na próxima mensagem, até em conversa aberta.
  - Uma conversa aberta antes da primeira troca pode ficar na conta antiga: abra outra.
  - Se você deixava o próprio Hermes alternar as contas, as conversas abertas também ficam.
- **OpenAI:** conversas abertas podem ficar na conta antiga. As novas usam a conta nova.
- **Um perfil com login próprio** fica nele, e o plugin diz qual é.
- **Troca automática:** fica numa conta até a porcentagem que você escolheu.
  - Sem outra conta com folga, ou sem leitura dos limites, não troca nada e avisa.
  - O seu clique sempre vence.
  - O Hermes precisa estar aberto naquela máquina.
- **Quando o limite acaba no meio da conversa (Claude):** com a troca automática ligada, ele troca a conta e o Hermes manda a mensagem de novo.
  - Segue a sua ordem e as contas que você deixou de fora. Se nenhuma estiver abaixo da sua porcentagem, serve uma que ainda tenha saldo.
  - A conta nova lê a conversa inteira uma vez, o que gasta um pouco do limite dela. Toda troca de conta faz isso.
  - Com todas as contas cheias, a conversa para com a mensagem de limite, como antes.
  - Uma conversa que fica na conta antiga, como descrito acima, não é movida.
  - Vale nos perfis em que o plugin está ligado. Veja [Instalação](#instalação).
  - Não vale com `plugins.isolation: host`. O resto do plugin funciona.

</details>

## Configuração

- **Suas escolhas** ficam no pop-up, no ícone de ajustes.
- **A troca automática** fica ao lado do nome de cada assinatura com duas ou mais contas.

<details>
<summary><b>Todos os ajustes</b></summary>

| Ajuste | Padrão | O que faz |
|:---|:---|:---|
| Limite principal | Sessão | Escolha **Semana** nos Ajustes para mudar o cartão, a barra e o resumo ao passar o mouse. Se houver só um limite, ele sempre aparece. |
| Usado ou Falta | Usado | Qual lado da porcentagem você vê |
| Troca automática | Desligada | Para cada assinatura com duas ou mais contas |
| Trocar com | 95% de uso | De 50% a 100%, de um em um ou digitado |
| Próxima conta | Renova antes | Ou a ordem que você escolher |
| Quando uma conta da frente renovar | Ficar | Ou voltar para ela |
| Contas que ela pode usar | Todas | Desmarque as que ficam de fora |
| Avisar perto do limite | Ligado | Avisos em 75% e 90% |
| Mostrar uso por perfil | Desligado | Lê o banco de sessões de cada perfil |
| Esconder e-mails | Desligado | Mostra `a•••` no lugar do endereço |
| Idioma | Auto | Inglês ou português |

</details>

## Privacidade

| O quê | Em resumo |
|:---|:---|
| Logins | Guardados pelo Hermes. O plugin não abre o arquivo deles |
| Rede | Os limites são lidos pelo Hermes, em cada provedor |
| Telemetria | Nenhuma |

<details>
<summary><b>O que ele muda no Hermes</b></summary>

- **Lista de contas:** a ordem das contas e quais descansam, pelas funções do próprio Hermes.
- **Claude:** a pasta de login escolhida vai para o `config.yaml` de cada perfil, no ajuste `claude_config_dir` do provedor do Claude.
  - As referências às pastas de login saem da lista do Hermes. Voltam com `/accounts release`.
- Trocar de conta não copia, move nem apaga login.

</details>

<details>
<summary><b>O que ele roda e lê</b></summary>

- **`claude auth status`:** para saber de quem é o login de cada pasta.
- **O que o login recebe:** só as configurações de sistema e rede selecionadas, não o ambiente inteiro do perfil que iniciou o login.
  - `hermes auth add` usa a pasta padrão do Hermes e as bibliotecas Python da instalação em uso.
  - O Claude Code usa a pasta do login escolhido. Os dois utilitários do macOS recebem um ambiente vazio.
- **No Mac:** `scutil --get ComputerName`, para o nome da máquina.
  - E `security show-keychain-info`, que só diz se as Chaves estão trancadas.
- **Só quando você faz login:** `claude auth login` para o Claude, ou `hermes auth add <provedor>` para os outros.
  - O código que você cola vai para o Claude Code e não é guardado.
  - Se você entrar na conta errada, `claude auth logout` tira aquele login.
- **Um token do Claude num perfil:** ele pergunta ao Hermes se existe, porque venceria a sua escolha.
  - O Hermes olha o `.env` do perfil para responder. O plugin não abre esse arquivo, não guarda nem mostra o token.
- **O banco de sessões de cada perfil:** só com **Mostrar uso por perfil** ligado.
- **Em segundo plano:** a barra pede uma leitura nova a cada um ou dois minutos.
  - Com a troca automática ligada, um Hermes em cada máquina lê a conta em uso a cada dois a cinco minutos.
- **Mensagens:** cada pedido ao modelo passa pelo plugin na saída, para ele poder agir quando o Claude recusa um.
  - Ele olha para qual provedor o pedido vai e o erro que volta. Não lê, não muda e não guarda o que você escreve.

</details>

<details>
<summary><b>O que ele guarda, e onde</b></summary>

- **`plugin-data/hermes-switchboard/`, na sua pasta do Hermes:**
  - Os nomes que você deu às contas e os ajustes da troca automática, com a última troca feita.
  - Onde fica cada pasta de login do Claude, com o e-mail da conta, em texto puro. Só o seu usuário abre esses arquivos.
  - A última ordem que o `/accounts` mostrou, uma trava e um diário enquanto uma troca acontece.
  - Um arquivo estragado fica guardado ao lado do novo, como `.damaged`.
  - Nenhum deles contém um login.
- **`cli-logins/`, na sua pasta do Hermes:** uma pasta para cada conta nova do Claude, escrita pelo Claude Code.
- **No seu computador:** o app Desktop guarda suas escolhas de exibição e o último aviso dado.
- **Outras máquinas:** o app Desktop chega a cada uma pela conexão que o Hermes já tem.

</details>

## Como funciona

| **Você** | ⇄ **Pop-up ou chat** | ⇄ **Plugin** | ⇄ **Lista de contas do Hermes** |
|:-:|:-:|:-:|:-:|
| escolhe uma conta | mostra limites, oferece desfazer | põe a conta em primeiro em cada perfil | guarda e renova os logins |

- **Antes:** o plugin anota a ordem que cada perfil tinha.
- **Durante:** põe a conta na frente e deixa as outras em descanso.
- **Depois:** pergunta ao Hermes qual conta cada perfil usaria. Uma resposta errada desfaz tudo.

<details>
<summary><b>Onde está o código</b></summary>

| Caminho | O que tem |
|:---|:---|
| `plugin/dashboard/engine/` | Contas, limites, troca e desfazer |
| `plugin/dashboard/plugin_api.py` | As rotas que a tela chama |
| `plugin/command.py` | O comando `/accounts` |
| `plugin/desktop/plugin.js` | Barra, resumo e pop-up |
| `testes/` | Os testes |

</details>

## Segurança

- Avise sobre falhas em particular, em **Report a vulnerability**, na aba Security deste repositório.

## Contribuir

- Issues e pull requests são bem-vindos, principalmente de quem usa Linux ou Windows.

## Licença

[MIT](LICENSE). Feito por Pedro Beraldo.

Projeto independente, sem vínculo nem apoio da Nous Research, da Anthropic, da OpenAI, do Google ou de qualquer outro provedor citado aqui.

<details>
<summary><b>Créditos e avisos</b></summary>

- **Pedro Beraldo** definiu o produto, as regras e o que é publicado.
- **Um agente de IA com modelos Claude** escreveu o código e os testes.
- **[@shigaeff](https://github.com/shigaeff)** deu a ideia de seguir na próxima conta quando o Claude recusa uma mensagem.
- **O Hermes Agent** é feito pela Nous Research, com licença MIT.
- Os nomes de produtos pertencem aos seus donos.

</details>
