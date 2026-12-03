# 🎙️ Guia Mastigado de Apresentação e Falas — Pedro & Evelin (Blocos de 2 Slides)

> [!TIP]
> **Dica de ouro pro dia da apresentação:** Vocês **não precisam decorar palavra por palavra**! Agora a fala segue em **blocos de 2 slides seguidos** para dar mais ritmo (Pedro fala 2 → Evelin fala 2). Leia a **"Ideia em 5 segundos"** pra entender a lógica e fale olhando pros desenhos do slide com as suas palavras.

---

## 🗺️ Mapa Rápido da Divisão (2 em 2 Slides • Começando pelo Pedro)

| Blocos de Slides | Quem Fala | Assunto dos 2 Slides |
| :--- | :---: | :--- |
| **Slides 01 e 02** | 👨‍💻 **Pedro Henrique** | Capa (5 Etapas) + Integração Modular entre Subsistemas |
| **Slides 03 e 04** | 👩‍💻 **Evelin Dionizio** | Etapa 1: Árvore (`FSNode`)/CRUD + Alocação Física (Indexada, Contígua, Encadeada) |
| **Slides 05 e 06** | 👨‍💻 **Pedro Henrique** | Etapa 1: Fragmentação/Compactação + Etapa 2: Braço de Disco (`SSTF` = 208 trilhas) |
| **Slides 07 e 08** | 👩‍💻 **Evelin Dionizio** | Etapa 2: RAID 5 (`XOR`) + Gerenciamento de SSD (`FTL` e `Wear Leveling`) |
| **Slides 09 e 10** | 👨‍💻 **Pedro Henrique** | Etapa 3: Dual Mode/SHA-256 + Matriz ACL `750` e Auditoria |
| **Slides 11 e 12** | 👩‍💻 **Evelin Dionizio** | Etapa 3: Criptografia/Antivírus + Etapa 4: RAM Reservada Contígua e Compactação |
| **Slides 13 e 14** | 👨‍💻 **Pedro Henrique** | Etapa 4: Paginação sob Demanda + Tradução, `Page Fault` e Algoritmo `LRU` |
| **Slides 15 e 16** | 👩‍💻 **Evelin Dionizio** | Etapa 5: Ciclo de 5 Estados/RAM + Bloqueio por Syscall e `Mutex` |
| **Slides 17 e 18** | 👨‍💻 **Pedro Henrique** | Etapa 5: Escalonador `Priority_RR`/Métricas + Conclusão e 23 Testes (100% OK) |

---

# 🎬 Roteiro Slide a Slide (Na Ordem da Apresentação)

---

## 🔹 BLOCO 1 — SLIDES 01 e 02 (👨‍💻 PEDRO HENRIQUE)

### Slide 01 — 👨‍💻 PEDRO HENRIQUE
**Título no slide:** *Simulador de Sistema Operacional Modular*
- **🧠 Ideia em 5 segundos:** Abrir a apresentação apresentando a dupla e mostrando que criamos um mini SO completo em 5 etapas integradas.
- **👉 Onde apontar:** Nos 5 cards (`01` a `05`) no meio do slide e nos 3 cards de baixo.
- **🗣️ Fala sugerida:**
  > *"Boa noite, professor e pessoal. Eu sou o Pedro e junto com a Evelin vamos apresentar o nosso Simulador de Sistema Operacional Modular. A ideia do projeto foi construir uma infraestrutura única ao longo das 5 etapas — começando no sistema de arquivos e blocos físicos, passando por entrada e saída com RAID e SSD, segurança transversal, memória híbrida e chegando até o escalonamento concorrente de processos e threads. Tudo desenvolvido do zero em Python e Node.js, sem bibliotecas externas, e validado com 23 testes automatizados."*

### Slide 02 — 👨‍💻 PEDRO HENRIQUE *(continua direto)*
**Título no slide:** *Integração Modular entre os 5 Subsistemas*
- **🧠 Ideia em 5 segundos:** Explicar que os 5 módulos conversam entre si pelo núcleo `FileSystem` (Segurança valida Memória/Disco; Memória usa o Disco como *Swap*; Escrita aciona E/S e RAID).
- **👉 Onde apontar:** Nas 5 caixinhas alinhadas no topo e depois no card da esquerda.
- **🗣️ Fala sugerida:**
  > *"Passando pra arquitetura interna, o grande diferencial é que não fizemos 5 códigos isolados, mas sim 5 camadas que conversam através da classe central `FileSystem`. Por exemplo: criar um processo crítico na memória ou compactar o disco exige permissão na camada de Segurança (`MODO_KERNEL`). Da mesma forma, quando falta espaço na RAM, o algoritmo LRU usa o próprio disco para fazer Swap. E gravar um arquivo já valida a ACL, agenda trilhas no HD e calcula paridade no RAID. Agora a Evelin entra detalhando a Etapa 1."*

---

## 🔹 BLOCO 2 — SLIDES 03 e 04 (👩‍💻 EVELIN DIONIZIO)

### Slide 03 — 👩‍💻 EVELIN DIONIZIO
**Título no slide:** *Hierarquia em Árvore (FSNode) e Operações CRUD*
- **🧠 Ideia em 5 segundos:** Explicar como as pastas e arquivos são guardados numa árvore (`FSNode`), aceitando caminhos absolutos/relativos e CRUD completo.
- **👉 Onde apontar:** Na árvore desenhada dentro da janela do terminal à direita.
- **🗣️ Fala sugerida:**
  > *"Obrigada, Pedro. Entrando na Etapa 1, toda a hierarquia do sistema de arquivos foi modelada com a classe `FSNode`, onde cada diretório ou arquivo guarda o ponteiro pro diretório pai, seus metadados e um mapa pros filhos. Isso permite navegar por caminhos absolutos a partir da raiz `/` ou relativos usando `..`. Ali no terminal vemos o CRUD funcionando: criamos diretórios aninhados e o `app.log` de 10 KB; ao editar com `update` ou apagar com `rm`, os blocos físicos são atualizados ou liberados na hora."*

### Slide 04 — 👩‍💻 EVELIN DIONIZIO *(continua direto)*
**Título no slide:** *Alocação Física de Blocos: Indexada, Contígua e Encadeada*
- **🧠 Ideia em 5 segundos:** Nosso disco tem 16 blocos de 4 KB (64 KB totais). Pra guardar `app.log` (10 KB), na alocação Indexada usamos 1 bloco `i-node` (Bloco 01) + 3 blocos de dados (`02, 03, 04`).
- **👉 Onde apontar:** Nos bloquinhos coloridos no centro (`Bloco 00` a `Bloco 04`) e depois nos 3 cards de baixo.
- **🗣️ Fala sugerida:**
  > *"E pra armazenar esses dados fisicamente, simulamos um disco de 64 KB dividido em 16 blocos de 4 KB cada, suportando três estratégias de alocação. Aqui no mapa colorido temos o `app.log` de 10 KB na alocação Indexada: o Bloco 01 vira um `i-node` — uma ficha-índice que guarda os ponteiros pros Blocos 02, 03 e 04, evitando fragmentação externa. Também implementamos a Contígua, que exige blocos vizinhos em sequência, e a Encadeada, onde cada bloco aponta pro próximo. Agora o Pedro mostra a fragmentação e a Etapa 2."*

---

## 🔹 BLOCO 3 — SLIDES 05 e 06 (👨‍💻 PEDRO HENRIQUE)

### Slide 05 — 👨‍💻 PEDRO HENRIQUE
**Título no slide:** *Análise de Fragmentação e Rotina de Compactação*
- **🧠 Ideia em 5 segundos:** 3 blocos de 4 KB = 12 KB; como o arquivo tem 10 KB, sobram 2 KB vazios dentro do Bloco 04 (50% de fragmentação interna). Já buracos externos no modo contíguo são resolvidos com `compact`.
- **👉 Onde apontar:** Na linha amarela do terminal (`Fragmentação Interna: 2048 bytes - 50% no Bloco 04`).
- **🗣️ Fala sugerida:**
  > *"Fechando a Etapa 1, o simulador calcula os dois tipos de fragmentação. No relatório à direita vemos a fragmentação interna: o `app.log` tem 10 KB, mas alocou 3 blocos de 4 KB — 12 KB no total — deixando 2.048 bytes ociosos dentro do Bloco 04, um desperdício de 50% naquele último bloco. Já na alocação contígua, apagar arquivos do meio cria buracos livres espalhados, que é a fragmentação externa; pra resolver, implementamos o comando `compact`, que puxa os blocos ocupados pro início e junta todo o espaço livre no final."*

### Slide 06 — 👨‍💻 PEDRO HENRIQUE *(continua direto)*
**Título no slide:** *Escalonamento do Braço de Disco Mecânico (HDD)*
- **🧠 Ideia em 5 segundos:** O braço do HD começa na trilha 53. Em vez de fazer zigue-zague por ordem de chegada (469 trilhas no FCFS), o `SSTF` vai sempre na trilha mais próxima e gasta só 208 trilhas!
- **👉 Onde apontar:** Na sequência laranja do terminal (`53 -> 37 -> 14 -> 98 -> 122 -> 183 = 208 trilhas`).
- **🗣️ Fala sugerida:**
  > *"Já entrando na Etapa 2, toda leitura ou escrita gera requisições nas trilhas do disco mecânico. Implementamos quatro algoritmos partindo da trilha 53 pra atender essa fila pendente. Se atendermos só na ordem bruta de chegada (FCFS), o braço anda 469 trilhas. Usando o **SSTF**, destacado no terminal, a cabeça escolhe sempre a trilha mais próxima de onde está — indo da 53 pra 37 e 14 primeiro, e depois subindo até a 183 — reduzindo o deslocamento para apenas **208 trilhas**! Agora a Evelin segue com RAID e SSD."*

---

## 🔹 BLOCO 4 — SLIDES 07 e 08 (👩‍💻 EVELIN DIONIZIO)

### Slide 07 — 👩‍💻 EVELIN DIONIZIO
**Título no slide:** *Tolerância a Falhas com Arranjos RAID e Paridade XOR*
- **🧠 Ideia em 5 segundos:** No RAID 5 com 3 discos, dividimos o arquivo em 2 discos e gravamos a paridade `XOR` no 3º. Se o Disco 2 falhar, o cálculo `(Disco 1 XOR Disco 3)` reconstrói tudo!
- **👉 Onde apontar:** Nos 3 cards de discos no topo (especialmente o Disco 2 em vermelho) e nas duas últimas linhas do terminal.
- **🗣️ Fala sugerida:**
  > *"Na parte de tolerância a falhas, suportamos RAID 0, 1, 4 e o RAID 5. Nesse exemplo com 3 discos, ao gravar a planilha de 8 KB, a Parte 1 vai pro Disco 1, a Parte 2 pro Disco 2 e no Disco 3 o sistema calcula byte a byte a paridade matemática `XOR` entre os dois blocos. Em seguida forçamos uma pane no Disco 2: graças à reversibilidade do `XOR`, o simulador faz `(Disco 1 XOR Disco 3)` e reconstrói 100% do Bloco 02 sem perda de dados."*

### Slide 08 — 👩‍💻 EVELIN DIONIZIO *(continua direto)*
**Título no slide:** *Gerenciamento de SSD (NAND Flash), FTL e Wear Leveling*
- **🧠 Ideia em 5 segundos:** SSD não tem braço mecânico, mas células Flash gastam se sobrescritas no mesmo lugar. Por isso usa FTL *Out-of-Place* (grava em página livre `[L]`) e *Wear Leveling* pra equilibrar os ciclos P/E.
- **👉 Onde apontar:** Nas letras coloridas `[I]`, `[V]` e `[L]` no terminal à direita e no `Desvio de Desgaste: 0 ciclos`.
- **🗣️ Fala sugerida:**
  > *"Como SSDs não têm partes mecânicas nem busca por trilha, criamos o `SSDManager` pra simular a memória NAND Flash. Nela não dá pra sobrescrever um dado direto por cima sem apagar o bloco todo. Então a camada FTL faz escrita Out-of-Place: ao atualizar um dado, grava numa página Livre `[L]` e marca a antiga como Inválida `[I]` pro Garbage Collector. Já o Wear Leveling escolhe sempre os blocos menos usados pra manter o desgaste uniforme em 100% de saúde. Agora passo pro Pedro apresentar a Segurança."*

---

## 🔹 BLOCO 5 — SLIDES 09 e 10 (👨‍💻 PEDRO HENRIQUE)

### Slide 09 — 👨‍💻 PEDRO HENRIQUE
**Título no slide:** *Modos de Privilégio e Autenticação com SHA-256 + Salt*
- **🧠 Ideia em 5 segundos:** Separamos usuário comum (`MODO_USUARIO`) de administrador (`MODO_KERNEL`), e salvamos senhas com `Salt` aleatório individual + hash `SHA-256`.
- **👉 Onde apontar:** Nos dois cards principais (Dual Mode à esquerda e Salt + SHA-256 à direita).
- **🗣️ Fala sugerida:**
  > *"Entrando na Etapa 3 de Segurança, começamos pela separação de privilégios no modelo Dual Mode: contas comuns como o `carlos` entram em `MODO_USUARIO` e ficam barradas de executar comandos críticos de hardware ou memória, que exigem `MODO_KERNEL` do root. Além disso, no `UserManager`, nenhuma senha fica salva em texto puro: cada conta recebe um Salt aleatório único concatenado à senha antes do hash `SHA-256`, impedindo ataques por tabelas prontas."*

### Slide 10 — 👨‍💻 PEDRO HENRIQUE *(continua direto)*
**Título no slide:** *Matriz de Controle de Acesso (ACL) e Trilha de Auditoria*
- **🧠 Ideia em 5 segundos:** Permissão `750` (`rwxr-x---`): Dono `root` faz tudo (`7`), grupo `admin` lê (`5`), e outros (`0`) têm tudo negado. O `carlos` (grupo `devs`) cai no `0`, toma `[NEGADO]` e fica registrado no `audit_log`!
- **👉 Onde apontar:** Na mensagem vermelha `[NEGADO]` dentro do terminal à direita.
- **🗣️ Fala sugerida:**
  > *"Para proteger cada arquivo e pasta, associamos uma Matriz ACL estilo UNIX controlando leitura, escrita e execução para Proprietário, Grupo e Outros. No terminal, o arquivo `/sistema/config.sys` pertence ao `root` e grupo `admin` com permissão `750`: ou seja, `rwx` pro dono, `r-x` pro grupo admin e zero permissão para outros. Como o `carlos` é do grupo `devs`, ao tentar ler o arquivo ele toma `[NEGADO]` na hora e a tentativa invasora fica gravada nos logs de auditoria. A Evelin mostra agora criptografia e antivírus."*

---

## 🔹 BLOCO 6 — SLIDES 11 e 12 (👩‍💻 EVELIN DIONIZIO)

### Slide 11 — 👩‍💻 EVELIN DIONIZIO
**Título no slide:** *Criptografia em Repouso e Varredura de Integridade*
- **🧠 Ideia em 5 segundos:** `encrypt_file` cifra o conteúdo nos blocos com `HMAC-SHA256 CTR`; e `antivirus_scan` confere assinaturas de malware e recalcula o hash dos blocos físicos, pegando adulteração no `app.log`!
- **👉 Onde apontar:** Nas duas linhas finais do terminal (`[OK - Criptografado e Íntegro]` verde e `[ALERTA] Hash difere` vermelho).
- **🗣️ Fala sugerida:**
  > *"Fechando a Etapa 3, implementamos proteção direta nos blocos físicos do disco. Com o `encrypt_file`, o `segredo.txt` é cifrado via fluxo `HMAC-SHA256 CTR` antes mesmo de ir pro bloco físico. E o `antivirus_scan` faz varredura dupla procurando assinaturas de malwares e conferindo o hash SHA-256 de cada bloco: ali no terminal ele aprova o `segredo.txt`, mas dispara alerta vermelho no `app.log` ao detectar uma alteração física direta não autorizada no disco."*

### Slide 12 — 👩‍💻 EVELIN DIONIZIO *(continua direto)*
**Título no slide:** *Alocação Híbrida: Área Reservada Contígua e Compactação*
- **🧠 Ideia em 5 segundos:** Iniciando a Etapa 4: dividimos a RAM num modelo híbrido! A Área Reservada (4 MB) é fixa/contígua pro Kernel; ao encerrar o `NetDriver`, surgem 2 lacunas de 1 MB separadas e o `memory_compact` junta 2048 KB contíguos.
- **👉 Onde apontar:** Nas duas linhas amarelas `[LACUNA]` e na última linha verde `Bloco Livre Contíguo (2048 KB)` do terminal.
- **🗣️ Fala sugerida:**
  > *"Entrando na Etapa 4, implementamos um modelo híbrido dividindo a RAM física em duas áreas. A primeira é essa Área Reservada de 4 MB exclusiva pro Kernel e drivers críticos, usando alocação contígua sem paginação. No terminal, quando encerramos o `Kernel_NetDriver` do meio, ficam dois fragmentos livres de 1 MB separados pelo `CryptoEngine` — ou seja, 2 MB livres totais, mas que falhariam pra um processo de 1,5 MB. Rodando `memory_compact`, o sistema move o `CryptoEngine` e libera um bloco único de 2.048 KB. O Pedro continua mostrando a Memória Virtual."*

---

## 🔹 BLOCO 7 — SLIDES 13 e 14 (👨‍💻 PEDRO HENRIQUE)

### Slide 13 — 👨‍💻 PEDRO HENRIQUE
**Título no slide:** *Memória Virtual Paginada sob Demanda (Demand Paging)*
- **🧠 Ideia em 5 segundos:** Processos comuns de usuário vão pra Região Dinâmica fatiados em páginas de 4 KB (`App_Navegador` de 10 KB → 3 Páginas Lógicas, com 2 KB de fragmentação interna na Página 2) sem alocar molduras iniciais na RAM.
- **👉 Onde apontar:** No terminal mostrando `2.5 -> 3 Páginas` e `Página Lógica 2: 2048 Bytes (50% de uso)`.
- **🗣️ Fala sugerida:**
  > *"Obrigado, Evelin. A segunda região da RAM híbrida é a Memória Virtual Paginada, voltada pros processos comuns de usuário. Ao criar o `App_Navegador` de 10 KB com páginas de 4 KB, o cálculo dá 2,5, gerando 3 Páginas Lógicas na Tabela de Páginas. As duas primeiras páginas enchem 100% e a última fica com 50%, gerando 2.048 bytes de fragmentação interna, mas zero fragmentação externa. E tudo funciona com alocação por demanda: nenhuma moldura física da RAM é gasta até a CPU acessar a página."*

### Slide 14 — 👨‍💻 PEDRO HENRIQUE *(continua direto)*
**Título no slide:** *Tradução de Endereços, Page Faults, Swap e Algoritmo LRU*
- **🧠 Ideia em 5 segundos:** Página 1 já está na Moldura 12 (`[HIT]`). Página 2 não está na RAM (`[PAGE FAULT]`)! Com a RAM cheia, o **LRU** escolhe a página mais velha sem uso (45 ms atrás), salva no Swap e carrega a Página 2 na Moldura 88.
- **👉 Onde apontar:** No `[HIT]` verde da primeira linha e no `[PAGE FAULT DETECTADO]` vermelho + linha do `LRU` no terminal.
- **🗣️ Fala sugerida:**
  > *"Na sequência, vemos a tradução de endereços e o tratamento de falta de página na prática. Ao traduzir a Página Lógica 1, ela já reside na Moldura Física 12, gerando um `HIT` direto. Mas quando a CPU executa uma instrução na Página 2, ela está fora da RAM e dispara um `Page Fault`. Como a RAM está cheia, entra nosso algoritmo **LRU**: ele analisa os timestamps, vê que a Página 0 do PID 102 está sem uso há 45 milissegundos, salva ela no Swap em disco e carrega a Página 2 na Moldura 88. Agora a Evelin abre a Etapa 5."*

---

## 🔹 BLOCO 8 — SLIDES 15 e 16 (👩‍💻 EVELIN DIONIZIO)

### Slide 15 — 👩‍💻 EVELIN DIONIZIO
**Título no slide:** *Ciclo de Vida de Processos, Syscalls e Acesso à RAM*
- **🧠 Ideia em 5 segundos:** Na Etapa 5, processos têm `Burst`, prioridade e Syscalls, passam pelos 5 estados (`NOVO` até `CONCLUÍDO`) e a cada passo de CPU consultam páginas da RAM atualizando o LRU!
- **👉 Onde apontar:** Nos 5 estados no topo e depois na tabela do terminal (`STEP 1`, `STEP 2` = HIT, `STEP 3` = Page Fault).
- **🗣️ Fala sugerida:**
  > *"Chegando na Etapa 5, integramos o gerenciamento de processos com a memória virtual. Agora cada processo é criado com Burst Time, prioridade e perfil de Syscalls agendadas ou aleatórias, passando explicitamente pelos 5 estados ali no topo: Novo, Pronto, Executando, Bloqueado e Concluído. No terminal, ao simular 3 passos de CPU do `App_Web`, vemos acessos dinâmicos à RAM: nos tempos 1 e 2 ocorrem `HITs` atualizando os tempos do LRU, e no passo 3 trata um `Page Fault` na Moldura 08."*

### Slide 16 — 👩‍💻 EVELIN DIONIZIO *(continua direto)*
**Título no slide:** *Bloqueio Automático por Syscall e Exclusão Mútua (Mutex)*
- **🧠 Ideia em 5 segundos:** Mostramos os 2 bloqueios automáticos: 1º quando o `PID 101` bate numa Syscall de disco aos 3 ms (`EXECUTANDO → BLOQUEADO` até 7 ms); 2º quando `T1` tranca o `Mutex` de `Buffer_Video` e `T2` bloqueia esperando!
- **👉 Onde apontar:** Na parte amarela `[SYSCALL DETECTADA]` e na disputa entre `T1` e `T2` no terminal à direita.
- **🗣️ Fala sugerida:**
  > *"Também simulamos os dois mecanismos de bloqueio automático. Primeiro por Syscall de E/S: aos 3 ms o `PID 101` atinge sua leitura de disco agendada, transiciona de `EXECUTANDO` pra `BLOQUEADO` até 7 ms e libera a CPU pra outro processo rodar. Segundo, na concorrência entre Threads no `PID 102` disputando a região crítica `Buffer_Video`: aos 4 ms a `Thread T1` adquire o `Mutex` livre; aos 5 ms quando a `T2` tenta entrar, encontra o Mutex trancado pela `T1` e vai pra `BLOQUEADO`. O Pedro fecha agora com o escalonador e os testes."*

---

## 🔹 BLOCO 9 — SLIDES 17 e 18 (👨‍💻 PEDRO HENRIQUE — ENCERRAMENTO)

### Slide 17 — 👨‍💻 PEDRO HENRIQUE
**Título no slide:** *Escalonador Combinado (Priority_RR) e Métricas Finais*
- **🧠 Ideia em 5 segundos:** Prioridade 1 Alta (`PID 101` e `103`) revezam com Quantum de 2 ms antes da Prioridade 2 Baixa (`PID 102`), fechando em 16 ms com `AWT = 6.33 ms`, `ATT = 12.00 ms`, `6 trocas` e `100%` de uso da CPU!
- **👉 Onde apontar:** Nos 7 bloquinhos da linha do tempo (`0–2ms` até `13–16ms`) e nos 4 cards grandes de métricas embaixo.
- **🗣️ Fala sugerida:**
  > *"Pra fechar a Etapa 5, implementamos o escalonador combinado de Prioridades com Round-Robin usando Quantum de 2 ms. Na linha do tempo, os processos de Prioridade 1 Alta (`PID 101` e `PID 103`) revezam de 2 em 2 ms — tratando inclusive o bloqueio e o retorno de E/S do `PID 101` aos 8 ms. Só aos 11 ms, quando a fila de alta prioridade esvazia, é que entra o `PID 102` de Prioridade 2. Isso resulta num Tempo Médio de Espera de 6,33 ms, Turnaround Médio de 12 ms, 6 trocas de contexto e 100% de aproveitamento da CPU."*

### Slide 18 — 👨‍💻 PEDRO HENRIQUE *(encerra)*
**Título no slide:** *Validação Automatizada e Síntese do Projeto*
- **🧠 Ideia em 5 segundos:** Fechar mostrando que criamos 23 testes automáticos cobrindo da Etapa 1 à Etapa 5 e todos passaram 100%, agradecendo ao professor!
- **👉 Onde apontar:** Na barra verde `TODOS OS 23 TESTES PASSARAM COM 100% DE SUCESSO!` no terminal à direita.
- **🗣️ Fala sugerida:**
  > *"E pra finalizar, para garantir que todas as regras matemáticas e integrações entre os módulos funcionassem sem regressões, criamos 23 suítes de testes automatizados — tanto em Python quanto em Node.js — cobrindo da Etapa 1 até a Etapa 5. Como mostra o terminal, todos os 23 testes passaram com 100% de sucesso, e o código completo já está publicado no GitHub. Muito obrigado pela atenção, professor e pessoal, e estamos prontos para perguntas e para rodar o simulador ao vivo no terminal!"*

---

# 🛟 Cola Salva-Vidas: 5 Perguntas que o Professor Pode Fazer no Final

1. **❓ "Qual a diferença entre Fragmentação Interna e Externa no projeto de vocês?"**
   - **Resposta curta:** *"A **Interna** acontece **dentro** de um bloco ou página de tamanho fixo de 4 KB — por exemplo, um arquivo ou processo de 10 KB usa duas páginas cheias e só metade da terceira, sobrando 2 KB vazios lá dentro. Já a **Externa** acontece **fora**, na área contígua (como nos 4 MB reservados do Kernel), quando processos saem do meio e deixam buracos livres separados — e aí resolvemos rodando a compactação."*

2. **❓ "Por que na Memória Virtual Paginada não existe fragmentação externa?"**
   - **Resposta curta:** *"Porque na paginação as páginas lógicas do processo têm o mesmo tamanho exato das molduras físicas da RAM (4 KB), então qualquer página pode ser colocada em qualquer moldura livre espalhada pela RAM, sem precisar que fiquem juntas em sequência."*

3. **❓ "Por que usar um Salt aleatório junto com o SHA-256 na senha?"**
   - **Resposta curta:** *"Porque se dois usuários cadastrarem a mesma senha, sem o Salt o hash SHA-256 ficaria idêntico e seria vulnerável a Rainbow Tables. Como cada conta ganha um Salt aleatório único antes do hash, o resultado final fica diferente pra cada usuário."*

4. **❓ "Pra que serve o Mutex na Etapa 5? O que aconteceria sem ele?"**
   - **Resposta curta:** *"O Mutex garante **exclusão mútua** numa região crítica compartilhada, como o `Buffer_Video`. Sem o Mutex, `T1` e `T2` escreveriam ao mesmo tempo gerando condição de corrida e corrompendo os dados. Com o Mutex, enquanto a `T1` segura o lock, a `T2` fica bloqueada esperando."*

5. **❓ "No escalonador Priority_RR, quando um processo de Prioridade 2 (Baixa) consegue rodar?"**
   - **Resposta curta:** *"Somente quando não existe nenhum processo `PRONTO` na fila de Prioridade 1 (Alta) — seja porque todos já terminaram, como aconteceu aos 11 ms, ou caso todos estejam temporariamente `BLOQUEADOS` esperando E/S."*
