# 🎙️ Roteiro Completo de Apresentação Online (Vídeo ≤ 30 min) — Evelin & Pedro

> [!IMPORTANT]
> **Alinhamento às 4 Rubricas de Avaliação (não leiam travado!):**
> 1. **Originalidade & Fluidez (Individual):** Usem as falas abaixo como *guia de raciocínio* e expliquem apontando para os blocos, gráficos e terminal **com as próprias palavras**.
> 2. **Detalhamento Conceitual (Individual):** Em cada tópico, citem **por que** o algoritmo funciona daquele jeito e **qual estrutura interna** está rodando (`FSNode`, `i-node`, `XOR`, `Salt+SHA-256`, `PageTableEntry`, `LRU`, `Mutex`, `Priority_RR`).
> 3. **Completude & Complexidade (Coletivo):** Juntando os slides da Evelin (Início + Etapas 1–2), os slides do Pedro (Etapas 3–5 + Conclusão) e a demonstração ao vivo no Terminal Web, cobrimos 100% das 5 etapas.

---

## ⏱️ Cronograma Geral do Vídeo (Meta: ~23 a 25 minutos • Limite Máximo: 30 min)

| Bloco | Quem Apresenta | Escopo | Duração Sugerida |
| :--- | :--- | :--- | :---: |
| **PARTE 1** | 👩‍💻 **Evelin Dionizio** | **Slides 01 a 08** (Início, Arquitetura, Etapa 1 e Etapa 2) | **~9 a 10 min** (~1m10s/slide) |
| **PARTE 2A** | 👨‍💻 **Pedro Henrique** | **Slides 09 a 18** (Etapa 3, Etapa 4, Etapa 5 e Terminal Web) | **~8 a 9 min** (~50s/slide) |
| **PARTE 2B** | 👨‍💻 **Pedro Henrique** | **Terminal Web ao Vivo** (Tour Etapas 1→5 + 5 Abas + 23 Testes) | **~5 a 6 min** (~1 min/etapa) |
| **TOTAL** | **Dupla (Juntando as gravações)** | **Apresentação Completa + Demo Real Executando** | **~22 a 25 min** *(sobra 5+ min de margem!)* |

---

# 👩‍💻 PARTE 1 — FALAS DA EVELIN DIONIZIO (Slides 01 a 08 • ~9–10 min)

### Slide 01 — Simulador de Sistema Operacional Modular *(~1m10s)*
- **🧠 Conceitos-chave (Rubrica 2):** Projeto incremental coeso em 5 subsistemas integrados; dupla implementação nativa sem libs externas (Python, Node.js e Web Browser).
- **👉 Onde apontar:** Nos 5 cards (`01` a `05`) no centro e nos 3 cards da base.
- **🗣️ Fala sugerida:**
  > *"Olá, professor Douglas e pessoal. Eu sou a Evelin, e junto com o Pedro vou apresentar o nosso **Simulador de Sistema Operacional Modular**, dividido em 5 etapas incrementais. A proposta central foi construir uma infraestrutura coesa e interligada — que começa lá na abstração do armazenamento em arquivos e discos na Etapa 1 e Etapa 2, atravessa segurança transversal na Etapa 3, chega à memória real e virtual na Etapa 4 e culmina no escalonamento concorrente de processos na CPU na Etapa 5. Tudo foi implementado do zero sem dependências externas, rodando tanto no terminal CLI em Python e Node.js quanto direto no navegador, validado por 23 testes automatizados. Nesta gravação, eu apresento a abertura e as Etapas 1 e 2, e na sequência o Pedro assume com as Etapas 3, 4, 5 e a demonstração ao vivo no Terminal Web."*

### Slide 02 — Integração Modular entre os 5 Subsistemas *(~1m15s)*
- **🧠 Conceitos-chave:** Classe orquestradora `FileSystem`; acoplamento real entre Segurança × Memória/Disco (`MODO_KERNEL`), Memória Virtual × Disco (`Swap`/`LRU`) e Arquivos × E/S (`ACL`, cifra, braço HDD, paridade `XOR`).
- **👉 Onde apontar:** Na linha superior dos 5 módulos e depois no card da esquerda.
- **🗣️ Fala sugerida:**
  > *"Antes de entrar na Etapa 1, vale destacar nossa arquitetura interna: em vez de cinco programas soltos, nós unificamos todas as camadas dentro da classe central `FileSystem`. Na prática, os subsistemas se comunicam exatamente como num SO real: por exemplo, criar um processo crítico na memória ou reconfigurar o RAID exige validação em `MODO_KERNEL` na camada de Segurança; quando ocorre falta de página na RAM cheia, o algoritmo `LRU` usa o próprio disco como área de `Swap`; e ao gravar um arquivo, o núcleo verifica a matriz ACL, cifra blocos, agenda trilhas no HD mecânico e calcula a paridade `XOR` no RAID 5. E mantivemos fidelidade determinística em bytes, trilhas, molduras e milissegundos tanto no motor Python quanto no JavaScript que alimenta o Terminal Web."*

### Slide 03 — Etapa 1: Hierarquia em Árvore (`FSNode`) e Operações CRUD *(~1m10s)*
- **🧠 Conceitos-chave:** Estrutura `FSNode` (`parent`, mapa `children`, metadados de dono/grupo/permissão, `data_blocks`); resolução de caminhos absolutos e relativos (`..`); ciclo CRUD completo com atualização física.
- **👉 Onde apontar:** Na árvore dentro do terminal à direita (`/sistema/logs/app.log`).
- **🗣️ Fala sugerida:**
  > *"Entrando agora na **Etapa 1 — Sistema de Arquivos**, modelamos toda a hierarquia lógica através da estrutura `FSNode`. Cada nó representa um diretório ou arquivo e guarda o ponteiro pro diretório pai (`parent`), o mapa dos filhos (`children`), além de metadados como proprietário, grupo, permissões e lista de blocos físicos alocados. Graças a essa árvore, o shell resolve tanto caminhos absolutos a partir da raiz `/` quanto caminhos relativos com `..`, `cd` e `pwd`. Aqui no terminal vemos o ciclo CRUD funcionando: criamos `/sistema/logs`, criamos `app.log` com 10 KB, listamos a árvore com `tree`, e ao editar com `update` ou apagar com `rm`, os blocos físicos correspondentes são realocados ou liberados recursivamente."*

### Slide 04 — Etapa 1: Alocação Física de Blocos: Indexada, Contígua e Encadeada *(~1m20s)*
- **🧠 Conceitos-chave:** Disco simulado `SimulatedDisk` de 64 KB = 16 blocos × 4 KB; funcionamento comparativo da alocação **Indexada** (`i-node` no Bloco 01 apontando para `[02, 03, 04]`), **Contígua** e **Encadeada** (`next_block`).
- **👉 Onde apontar:** Nos blocos coloridos no topo (`Bloco 00` a `Bloco 04`) e depois nos 3 cards de baixo.
- **🗣️ Fala sugerida:**
  > *"Para simular o armazenamento físico, construímos a classe `SimulatedDisk` com 64 KB divididos em 16 blocos fixos de 4 KB cada, implementando três estratégias clássicas de alocação. Aqui em cima ilustramos o arquivo `app.log` de 10 KB usando a estratégia **Indexada**: o Bloco 01 é reservado exclusivamente como um bloco de índice — o `i-node` — que guarda o vetor de ponteiros para os Blocos de dados 02, 03 e 04. A vantagem da Indexada é permitir leitura direta sem exigir que os blocos fiquem juntos, evitando fragmentação externa. Também suportamos a alocação **Contígua**, onde o arquivo precisa de blocos livres adjacentes em sequência — ótima pra leitura sequencial, mas vulnerável a buracos — e a **Encadeada**, onde cada bloco guarda o campo `next_block` apontando pro próximo elo da corrente."*

### Slide 05 — Etapa 1: Análise de Fragmentação e Rotina de Compactação *(~1m10s)*
- **🧠 Conceitos-chave:** Matemática da fragmentação interna (`10.240 B` alocados em `3 × 4.096 = 12.288 B` → `2.048 B` ociosos = 50% do Bloco 04); fragmentação externa no modo contíguo; comando `compact` consolidando espaço livre.
- **👉 Onde apontar:** Nos números amarelos do terminal à direita (`Fragmentação Interna: 2048 bytes - 50% no Bloco 04`).
- **🗣️ Fala sugerida:**
  > *"Fechando a Etapa 1, o simulador mede os dois tipos de desperdício de espaço no disco. Olhando pro terminal à direita, o arquivo `app.log` tem tamanho lógico de 10.240 bytes, mas como nossos blocos têm tamanho fixo de 4.096 bytes, ele precisa alocar 3 blocos inteiros — 12.288 bytes. A diferença de **2.048 bytes** fica presa sem uso dentro do Bloco 04, o que equivale a 50% de **fragmentação interna** naquele bloco. Já a **fragmentação externa** aparece quando mudamos pra estratégia Contígua e apagamos arquivos do meio, deixando lacunas livres espalhadas que somam espaço mas não servem pra um arquivo grande. Para resolver isso, implementamos a rotina `compact`, que desloca todos os blocos ocupados pro início do disco e consolida o espaço livre no final."*

### Slide 06 — Etapa 2: Escalonamento do Braço de Disco Mecânico (HDD) *(~1m15s)*
- **🧠 Conceitos-chave:** Classe `DiskScheduler`; posição inicial na Trilha `53` e fila `[98, 183, 37, 122, 14]`; comparação quantitativa entre **SSTF** (`208`), **SCAN** (`331`), **C-SCAN** (`382`) e **FCFS** (`469`).
- **👉 Onde apontar:** Na sequência laranja do terminal (`53 -> 37 -> 14 -> 98 -> 122 -> 183 = 208 trilhas`).
- **🗣️ Fala sugerida:**
  > *"Passando para a **Etapa 2 — Entrada/Saída e Armazenamento**, toda gravação ou leitura no disco mecânico é convertida pela classe `DiskScheduler` em requisições de movimento da cabeça leitora. Tomando a fila clássica `[98, 183, 37, 122, 14]` com o braço inicialmente parado na Trilha `53`, implementamos quatro algoritmos. Se atendêssemos puramente na ordem de chegada (**FCFS**), a cabeça faria vários zigue-zagues percorrendo **469 trilhas**. Com o **SCAN** (elevador), que vai até a borda 199 e volta, cai pra **331 trilhas**, e no **C-SCAN** circular dá **382 trilhas**. Já no **SSTF**, destacado no terminal, o escalonador escolhe sempre a requisição mais próxima da posição atual: vai de `53` pra `37` e `14`, e depois sobe `98 → 122 → 183`, reduzindo o percurso mecânico total para apenas **208 trilhas**."*

### Slide 07 — Etapa 2: Tolerância a Falhas com Arranjos RAID e Paridade XOR *(~1m15s)*
- **🧠 Conceitos-chave:** Classe `RAIDArray` com suporte a RAID 0, 1, 4 e RAID 5; *striping* em blocos de 4 KB + paridade rotativa bit-a-bit `XOR` real sobre os bytes; reconstrução matemática automática após falha no Disco 2.
- **👉 Onde apontar:** Nos 3 cards dos discos físicos (destacando o Disco 2 vermelho) e na linha verde do terminal.
- **🗣️ Fala sugerida:**
  > *"Para garantir redundância e tolerância a falhas, a classe `RAIDArray` simula arranjos RAID 0, 1, 4 e o **RAID 5** com cálculo byte a byte real da operação lógica `XOR`. Ao gravar `planilha.csv` de 8 KB num arranjo RAID 5 com 3 discos, o simulador fatia o arquivo em dois blocos de 4 KB: o Bloco 01 vai pro Disco 1, o Bloco 02 pro Disco 2 e no Disco 3 gravamos a paridade rotativa `XOR(Bloco 01, Bloco 02)`. Em seguida, simulamos uma falha física forçada desligando o Disco 2. Como a operação `XOR` é reversível — se A XOR B = P, então A XOR P = B — o simulador aplica `(Disco 1 XOR Disco 3)` e reconstrói 100% do Bloco 02 sem perder nenhum byte."*

### Slide 08 — Etapa 2: Gerenciamento de SSD (NAND Flash), FTL e Wear Leveling *(~1m15s)*
- **🧠 Conceitos-chave:** Classe `SSDManager` (8 blocos × 4 páginas de 4 KB); escrita *Out-of-Place* via FTL (`[L]` Livre → `[V]` Válida, antiga → `[I]` Inválida); nivelamento de ciclos P/E (*Wear Leveling*) e *Garbage Collection*.
- **👉 Onde apontar:** Nos estados `[I]`, `[V]` e `[L]` do terminal e no `Desvio de Desgaste: 0 ciclos`.
- **🗣️ Fala sugerida:**
  > *"Por fim, fechando a Etapa 2, como SSDs modernos são eletrônicos e não possuem braço mecânico, criamos o `SSDManager` para simular memória **NAND Flash**. Na memória Flash existe uma restrição física importante: você não consegue sobrescrever uma página diretamente no mesmo endereço sem antes apagar o bloco inteiro. Por isso, nossa camada de tradução **FTL** executa escrita **Out-of-Place**: ao atualizar um dado, ela grava a versão nova em outra página Livre `[L]`, atualiza o ponteiro lógico e marca a página antiga como **Inválida `[I]`** para futura reciclagem pelo *Garbage Collector*. Além disso, o algoritmo de **Wear Leveling** seleciona sempre os blocos com menos ciclos de apagamento (P/E), mantendo o desvio em 0 ciclos e a vida útil homogênea em 100%. Passo agora a palavra para o Pedro seguir com as Etapas 3, 4, 5 e o simulador ao vivo."*

---

# 👨‍💻 PARTE 2A — FALAS DO PEDRO HENRIQUE: SLIDES (Slides 09 a 18 • ~8–9 min)

### Slide 09 — Etapa 3: Modos de Privilégio e Autenticação com SHA-256 + Salt *(~50s)*
- **🧠 Conceitos-chave:** Separação estrita Dual Mode (`MODO_USUARIO` vs `MODO_KERNEL`); `UserManager` armazenando **Salt aleatório individual** + hash **SHA-256** (neutralizando Rainbow Tables).
- **👉 Onde apontar:** Card esquerdo (Dual Mode), card direito (SHA-256 + Salt) e barra de login embaixo.
- **🗣️ Fala sugerida:**
  > *"Obrigado, Evelin. Entrando na **Etapa 3 — Segurança e Proteção**, aplicamos segurança transversal em todo o SO começando pela separação **Dual Mode**: quando uma conta padrão como o `carlos` faz login, a sessão entra em `MODO_USUARIO` e fica impedida pelo kernel de rodar operações privilegiadas — como compactar disco/RAM, mexer no RAID ou criar processos críticos, que exigem `MODO_KERNEL` do root. Já na autenticação pelo `UserManager`, nunca guardamos senha em texto plano: cada usuário recebe um **Salt hexadecimal aleatório único**, concatenado à senha antes do hash `SHA-256`, neutralizando ataques por Rainbow Tables mesmo se duas contas tiverem a mesma senha."*

### Slide 10 — Etapa 3: Matriz de Controle de Acesso (ACL) e Trilha de Auditoria *(~50s)*
- **🧠 Conceitos-chave:** Matriz ACL UNIX (`rwx` Proprietário, Grupo, Outros = `750`); verificação em leitura/escrita; registro automático em `securityLogs` (`audit_log`).
- **👉 Onde apontar:** Permissão `rwxr-x--- (750)` à esquerda e bloco vermelho `[NEGADO]` à direita.
- **🗣️ Fala sugerida:**
  > *"Sobre cada nó `FSNode` aplicamos uma **Matriz de Controle de Acesso (ACL)** estilo UNIX com bits de leitura, escrita e execução para Proprietário, Grupo e Outros. No exemplo do terminal, o arquivo `/sistema/config.sys` pertence ao `root` e ao grupo `admin` com permissão `750` (`rwxr-x---`): ou seja, dono faz tudo (`7`), grupo `admin` lê e executa (`5`), e Outros têm acesso zero (`0`). Como o `carlos` é do grupo `devs`, ele cai na classe Outros, recebe `[NEGADO]` imediatamente ao tentar ler o arquivo e essa violação gera um evento rastreável com timestamp no `audit_log`."*

### Slide 11 — Etapa 3: Criptografia em Repouso e Varredura de Integridade *(~50s)*
- **🧠 Conceitos-chave:** Cifra em fluxo `HMAC-SHA256 CTR` antes de gravar nos blocos físicos (`[DADO_CRIP]`); comparação de hash SHA-256 por bloco + assinaturas de malware no `antivirus_scan`.
- **👉 Onde apontar:** `[OK - Criptografado e Íntegro]` verde e `[ALERTA] Hash difere` vermelho no terminal.
- **🗣️ Fala sugerida:**
  > *"Para fechar a Etapa 3, protegemos os dados em repouso diretamente nos blocos físicos. Com o comando `encrypt_file`, o `segredo.txt` é cifrado via fluxo `HMAC-SHA256` em modo contador (`CTR`) antes mesmo de tocar os blocos do disco, e também propagado para o RAID e o SSD. Já o `antivirus_scan` faz dupla verificação: procura assinaturas de malwares e recalcula o hash `SHA-256` de cada bloco físico comparando com o registro oficial — tanto que ele aprova o `segredo.txt` cifrado, mas dispara um alerta vermelho no `app.log` quando alguém adultera um bloco físico por fora do sistema de arquivos."*

### Slide 12 — Etapa 4: Alocação Híbrida: Área Reservada Contígua e Compactação *(~55s)*
- **🧠 Conceitos-chave:** `MemoryManager` híbrido: **Área Reservada Contígua de 4 MB** (sem paginação) vs Região Dinâmica; lacunas após encerrar `Kernel_NetDriver`; `memory_compact` consolidando 2048 KB contíguos.
- **👉 Onde apontar:** Linhas amarelas `[LACUNA]` e linha verde `Bloco Livre Contíguo (2048 KB)`.
- **🗣️ Fala sugerida:**
  > *"Na **Etapa 4 — Gerenciamento de Memória**, implementamos no `MemoryManager` uma arquitetura híbrida que divide a RAM física em duas áreas. A primeira é a **Área Reservada de 4 MB**, alocada de forma contígua e fixa sem paginação para o Núcleo Base (1 MB) e drivers críticos. Quando encerramos o `Kernel_NetDriver` que estava no meio, surgem duas lacunas de 1 MB separadas pelo `CryptoEngine` — temos 2 MB livres no total, mas uma requisição contígua de 1,5 MB falharia por **fragmentação externa**. Ao executar `memory_compact`, realocamos o `CryptoEngine` para `[1.5–2.0 MB]` e consolidamos um único bloco livre contíguo de **2.048 KB**."*

### Slide 13 — Etapa 4: Memória Virtual Paginada sob Demanda (`Demand Paging`) *(~50s)*
- **🧠 Conceitos-chave:** Região Dinâmica de 100 molduras de 4 KB; `PageTableEntry`; `App_Navegador` (10 KB → 3 Páginas); 2.048 B de fragmentação interna na Página 2; zero moldura alocada até a referência pela CPU.
- **👉 Onde apontar:** `2.5 -> Requer 3 Páginas` e a linha amarela `Página Lógica 2: 2048 Bytes (50% de uso)`.
- **🗣️ Fala sugerida:**
  > *"A segunda região é a **Memória Virtual Paginada**, destinada aos processos comuns de usuário sobre molduras físicas de 4 KB. Quando criamos `App_Navegador` com 10 KB, o sistema divide `10 / 4 = 2,5` e instancia 3 Páginas Lógicas na Tabela de Páginas (`PageTableEntry`). As páginas 0 e 1 ficam 100% preenchidas e a Página 2 usa metade, gerando **2.048 bytes de fragmentação interna**, mas eliminando completamente a fragmentação externa. Além disso, aplicamos **Paginação sob Demanda**: nenhuma moldura da RAM física é consumida até que a CPU realmente acesse aquela página."*

### Slide 14 — Etapa 4: Tradução de Endereços, Page Faults, Swap e Algoritmo `LRU` *(~55s)*
- **🧠 Conceitos-chave:** Tradução Página Lógica → Moldura Física; **Page HIT** (Moldura 12) vs **Page Fault** (Página 2); algoritmo **LRU** escolhendo vítima mais antiga (`45ms`), envio ao **Swap em disco** e atualização da Tabela de Páginas (Moldura 88).
- **👉 Onde apontar:** `[HIT]` verde e `[PAGE FAULT DETECTADO]` + linha `LRU` no terminal.
- **🗣️ Fala sugerida:**
  > *"Aqui vemos a tradução de endereços e o tratamento de falta de página em funcionamento. Quando traduzimos a Página Lógica 1, a Tabela de Páginas já aponta para a Moldura Física 12 na RAM, resultando em um **HIT** imediato. Porém, quando a CPU pede `LOAD_DATA` na Página 2, ela ainda não está residente e dispara um **Page Fault**. Como simulamos a RAM cheia, entra em ação o algoritmo de substituição **LRU** (*Least Recently Used*): ele inspeciona os timestamps, identifica que a Página 0 do `PID 102` está há 45 ms sem acesso, envia essa página vítima pro **Swap em disco** e carrega a Página 2 do navegador na Moldura 88."*

### Slide 15 — Etapa 5: Ciclo de Vida de Processos, Syscalls e Acesso à RAM *(~50s)*
- **🧠 Conceitos-chave:** Classe `Process` com 5 estados explícitos (`NOVO`, `PRONTO`, `EXECUTANDO`, `BLOQUEADO`, `CONCLUÍDO`), Burst Time, Prioridade, perfil de Syscall e atualização dinâmica LRU em cada passo de CPU.
- **👉 Onde apontar:** Os 5 estados no topo e os 3 `STEPs` no terminal.
- **🗣️ Fala sugerida:**
  > *"Chegando à **Etapa 5 — Processos, Concorrência e Escalonamento**, a classe `Process` controla explicitamente os **5 estados** ali do topo — Novo, Pronto, Executando, Bloqueado e Concluído — carregando `Burst Time`, prioridade e especificação de Syscalls agendadas ou aleatórias. Como tudo é integrado, ao executar 3 passos de CPU do `App_Web` com `run_simulation`, cada passo referencia páginas virtuais reais: nos tempos 1 e 2 ocorrem `HITs` nas molduras 05 e 12 atualizando os tempos do LRU, e no passo 3 ocorre um `Page Fault` que aloca a Moldura 08."*

### Slide 16 — Etapa 5: Bloqueio Automático por Syscall e Exclusão Mútua (`Mutex`) *(~55s)*
- **🧠 Conceitos-chave:** Preempção/bloqueio automático por Syscall de disco (`PID 101` em `t=3ms` por `4ms`); classe `Mutex` protegendo região crítica `'Buffer_Video'` entre `Thread T1` e `Thread T2` em `PID 102`.
- **👉 Onde apontar:** `[SYSCALL DETECTADA]` amarelo e a disputa `T1` vs `T2` no terminal.
- **🗣️ Fala sugerida:**
  > *"Implementamos também os dois gatilhos clássicos que levam à mudança `EXECUTANDO → BLOQUEADO`. Primeiro, o bloqueio por **Syscall de E/S**: em `t=3ms`, o `PID 101` atinge a leitura de disco agendada, sai da CPU até `t=7ms` e libera o processador para a Fila de Pronto. Segundo, na concorrência entre **Threads** dentro do `PID 102` disputando a região crítica `'Buffer_Video'`: aos 4 ms a `Thread T1` encontra o `Mutex` livre e adquire o lock; aos 5 ms, quando a `T2` tenta entrar, encontra o Mutex travado pela `T1` e é colocada na fila de espera em estado `BLOQUEADO`, evitando condição de corrida."*

### Slide 17 — Etapa 5: Escalonador Combinado (`Priority_RR`) e Métricas Finais *(~55s)*
- **🧠 Conceitos-chave:** Escalonador multinível de **Prioridade + Round-Robin (`Quantum = 2ms`)**; Fila Alta (`PID 101` e `103`) tratando bloqueio e retorno de E/S em `t=8ms`; Fila Baixa (`PID 102` em `11–16ms`); métricas exatas (`AWT 6,33 ms`, `ATT 12,00 ms`, `6 trocas`, `100% CPU`).
- **👉 Onde apontar:** Blocos da linha do tempo (`0–2ms` a `13–16ms`) e os 4 KPIs grandes embaixo.
- **🗣️ Fala sugerida:**
  > *"Fechando a Etapa 5, implementamos o escalonador combinado de **Filas de Prioridade com Round-Robin** usando Quantum de `2 ms`. Na linha do tempo, os processos de Prioridade 1 Alta (`PID 101` e `103`) revezam de 2 em 2 ms na CPU, inclusive suspendendo o `PID 101` na Syscall de E/S e devolvendo ele pra fila `PRONTO` aos 8 ms. Só aos 11 ms, quando toda a fila de Prioridade 1 conclui, é que o `PID 102` de Prioridade 2 entra e finaliza em 16 ms. As métricas comprovam o determinismo: Tempo Médio de Espera (`AWT`) de **6,33 ms**, Turnaround Médio (`ATT`) de **12,00 ms**, **6 trocas de contexto** e **100% de utilização da CPU**."*

### Slide 18 — Terminal Web Interativo, 23 Testes e Demonstração ao Vivo *(~45s)*
- **🧠 Conceitos-chave:** Cobertura integral de 23 testes unitários/integração; terminal web publicado e acessível de qualquer navegador sem instalação; transição direta para o compartilhamento de tela no navegador.
- **👉 Onde apontar:** Card esquerdo e link do Terminal Web no terminal à direita.
- **🗣️ Fala sugerida:**
  > *"Para encerrar os slides, toda a infraestrutura está validada por **23 suítes de testes automatizados** passando com 100% de sucesso tanto em Python 3 quanto em Node.js. E para facilitar o acesso de qualquer navegador sem instalar nada, subimos também o **ModularOS v5.0 no Terminal Web**, com prompt dinâmico, Painel Didático ao vivo e 5 abas inspecionando o hardware em tempo real. Vou alternar agora pra aba do navegador para demonstrar as 5 etapas executando ao vivo!"*

---

# 💻 PARTE 2B — PEDRO HENRIQUE: TERMINAL WEB AO VIVO (~5 a 6 min)

> [!TIP]
> **Regra de ouro pro vídeo ficar dinâmico e abaixo de 30 min:**
> Use os botões da coluna esquerda (**ou apenas clique em `▶ Próximo Passo`** no Tour Guiado!) e vá alternando o foco entre o **Terminal**, o **Painel Didático** logo acima e a **Aba da Direita** que abre automaticamente em cada etapa. **Total desta parte: ~5 minutos e meio!**

### 🎬 Abertura do Terminal Web *(~20s)*
- **Ação:** Mostre o navegador aberto no link do GitHub Pages (ou `index.html`) já com o boot `ModularOS Kernel v5.0-x64 SMP`.
- **🗣️ Fala:**
  > *"Aqui estamos direto no navegador com o Terminal Web do ModularOS v5.0 rodando o mesmo motor em memória. No topo temos a telemetria em tempo real — usuário, modo `[KERNEL]`/`[USUARIO]`, blocos de disco, RAID e RAM fixa; à esquerda o roteiro interativo; no centro o terminal e o painel didático; e à direita 5 abas visuais de hardware."*

### 🧱 Etapa 1 no Terminal Web *(~55s — clicar `1.1`, `1.2`, `1.3` e olhar aba `🧱 Disco`)*
- **Ação:** Clique em **`1.1 Árvore + app.log`** → **`1.2 Mapa i-node & Frag. Interna`** → **`1.3 Contígua + Frag. Externa + Compact`**.
- **🗣️ Fala:**
  > *"Começando pela Etapa 1, ao clicar em 1.1 criamos `/projetos/app.log` de 10 KB. Aqui na aba Disco já vemos o Bloco i-node em roxo e os 3 blocos de dados preenchidos. No 1.2, o relatório calcula exatamente os 2.048 bytes ociosos da fragmentação interna no último bloco. E no 1.3 mudamos pra alocação Contígua, criamos 3 arquivos, apagamos o do meio criando uma lacuna externa e rodamos `compact`, vendo o espaço livre voltar a ficar unificado no mapa físico."*

### 💿 Etapa 2 no Terminal Web *(~1m05s — clicar `2.1`, `2.2`, `2.3`, `2.4` e olhar aba `💿 E/S&RAID`)*
- **Ação:** Clique em **`2.1`**, **`2.2`**, **`2.3`** e **`2.4`** olhando para a aba **E/S & RAID**.
- **🗣️ Fala:**
  > *"Na Etapa 2, em 2.1 vemos no gráfico SVG o caminho da cabeça do HD partindo da trilha 53 com SSTF fechando em 208 trilhas; em 2.2 o comparativo lado a lado mostra as barras de 208 (SSTF), 331 (SCAN), 382 (C-SCAN) e 469 (FCFS). Em 2.3 gravamos em RAID 5, forçamos falha no Disco 2 — que muda pra `FALHA / RECONSTR.` — e recuperamos o bloco via `Disco 1 XOR Disco 3`. E em 2.4 gravamos duas vezes no SSD: aparecem as páginas `[I]` Inválidas em amarelo da escrita Out-of-Place e o `Delta P/E: 0` do Wear Leveling."*

### 🔐 Etapa 3 no Terminal Web *(~1m05s — clicar `3.1`, `3.2`, `3.3`, `3.4` e olhar aba `🔐 Segurança`)*
- **Ação:** Clique em **`3.1`**, **`3.2`**, **`3.3`** e **`3.4`** olhando para a aba **Segurança** e pro prompt do terminal.
- **🗣️ Fala:**
  > *"Passando pra Etapa 3 na aba Segurança: em 3.1 temos a tabela de usuários com cada `Salt` único e prefixo `SHA-256`. Em 3.2 fazemos login como `carlos` — reparem que o prompt do terminal muda na hora para `[USUARIO]$` em amarelo — e ao tentar ler `/sistema/config.sys` (`750`) ele toma `[NEGADO]`. Em 3.3 provamos que em `[USUARIO]$` ele também é barrado ao tentar `compact`, e damos `logout` voltando ao `[KERNEL]#`. No 3.4 ciframos `segredo.txt` em CTR e rodamos `antivirus_scan /`, que detecta o `[ALERTA]` de hash adulterado no `app.log` e atualiza o `audit_log` ao vivo."*

### 🧠 Etapa 4 no Terminal Web *(~55s — clicar `4.1`, `4.2`, `4.3` e olhar aba `🧠 Memória`)*
- **Ação:** Clique em **`4.1`**, **`4.2`** e **`4.3`** olhando para a aba **Memória**.
- **🗣️ Fala:**
  > *"Na Etapa 4, em 4.1 alocamos 3 drivers críticos nos 4 MB contíguos e encerramos o `Kernel_NetDriver` do meio — a barra gráfica mostra claramente as duas lacunas amarelas de 1024 KB (`FRAG. EXTERNA`). Em 4.2 rodamos `memory_compact`, consolidando os 2048 KB contíguos num bloco só. E em 4.3 criamos o `App_Navegador` de 10 KB paginado: vejam a Tabela de Páginas mostrando a Página 0 fora da RAM por demanda, a Página 1 em `HIT` na Moldura 12 e a Página 2 carregada na Moldura 88 depois que o `LRU` mandou uma página antiga pro Swap."*

### ⚙️ Etapa 5 + 23 Testes no Terminal Web *(~1m10s — clicar `5.1`, `5.2`, `5.3`, `5.4` + `✅ 23 Testes`)*
- **Ação:** Clique em **`5.1`**, **`5.2`**, **`5.3`**, **`5.4`** na aba **Processos** e finalize clicando em **`✅ Rodar 23 Testes Automáticos`** (ou digitando `t`).
- **🗣️ Fala:**
  > *"Por fim, na Etapa 5 na aba Processos: em 5.1 criamos `App_Web` (Prio 1) e `App_Render` (Prio 2); em 5.2 simulamos 3 passos de CPU atualizando molduras LRU; em 5.3 vemos a barra dos 5 estados destacar `BLOQ.` quando o `PID 101` dispara a Syscall de disco e quando o `Mutex Buffer_Video` fica `LOCKED (T1)` segurando a `T2`. Em 5.4 rodamos o escalonador `Priority_RR` com Quantum de 2 ms — exibindo o gráfico de Gantt de 0 a 16 ms e as métricas (`AWT 6.33 ms`, `ATT 12.00 ms`, `6 trocas` e `100% CPU`). E para encerrar nossa apresentação, clico em Rodar 23 Testes Automáticos confirmando que todos os 23 testes passaram com 100% de sucesso aqui no navegador. Muito obrigado pela atenção, professor!"*

---

## ✅ Checklist Rápido da Entrega Online

- [ ] **GitHub (Código):** `https://github.com/EvelinDionizio/Sistema-de-Arquivos-FS-` atualizado no último commit.
- [ ] **Executável / Link Web (GitHub Pages):** No GitHub → `Settings` → `Pages` → `Deploy from a branch` (`main` / `/root`) → link `https://evelindionizio.github.io/Sistema-de-Arquivos-FS-/`.
- [ ] **Vídeo (YouTube "Não Listado"):** Juntar gravação da **Evelin (Slides 01–08)** + gravação do **Pedro (Slides 09–18 + Terminal Web)** totalizando ~22–25 min (**máximo 30 min**).
- [ ] **Submissão:** Enviar link do GitHub, link do GitHub Pages e link do YouTube na atividade (e deixar também nos comentários particulares para garantir!).
