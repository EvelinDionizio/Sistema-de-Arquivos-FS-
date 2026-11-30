# Simulador de Sistema de Arquivos, Entrada/Saída, Segurança, Gerenciamento de Memória & Processos (SO) - Etapas 1 a 5

> **Disciplina**: Sistemas Operacionais  
> **Professor**: Douglas Veras e Silva  
> **Tema**: Gerenciamento de Arquivos, Hierarquia em Árvore, Alocação de Blocos, Subsistema de E/S, Escalonamento de Braço (HDD), Wear Leveling (SSD), Redundância via RAID, Privilégios e Modos de Execução, Autenticação com Hashing/Salt, Controle de Acesso (ACL), Criptografia em Repouso, Integridade/Antivírus Simulado, Modelo de Alocação Híbrida de Memória (Área Reservada Contígua vs Memória Virtual Paginada), Tradução de Endereços, Page Faults, Swapping, Algoritmo LRU, Fragmentação Interna/Externa, Compactação de RAM, Criação de Processos com Perfil de I/O (Syscalls Agendadas/Aleatórias), Ciclo de Vida de Processos, Exclusão Mútua de Threads via Mutex, Escalonamento Multinível Combinado (Prioridades + Round-Robin com Quantum) e Cálculo de Métricas (WT, TAT, AWT, ATT, Trocas de Contexto).

---

## 📌 Visão Geral do Projeto

Este projeto implementa um **Simulador Integrado de Sistema de Arquivos, Subsistema de Entrada/Saída (E/S), Segurança/Proteção, Gerenciamento de Memória Real/Virtual e Gerenciamento de Processos/Concorrência**, projetado para demonstrar na prática os conceitos fundamentais de sistemas operacionais modernos.

O simulador integra cinco grandes etapas:

### 🗂️ ETAPA 1 — Sistema de Arquivos (File System)
1. **Hierarquia em Árvore**: Diretórios e arquivos navegáveis com suporte a caminhos absolutos (ex: `/sistema/logs/app.log`) e relativos (ex: `logs/app.log`, `../arquivo.txt`).
2. **Operações CRUD**: Criar, Ler, Atualizar e Deletar arquivos e diretórios (`mkdir`, `create`, `read`, `update`, `rm`).
3. **Mapeamento e Alocação Física de Blocos**:
   - **Alocação Indexada (i-node)**: Cada arquivo possui um bloco de índice apontando para seus blocos de dados.
   - **Alocação Contígua**: Blocos estritamente sequenciais no disco.
   - **Alocação Encadeada (Linked / FAT)**: Cada bloco armazena ponteiro para o próximo bloco.
4. **Diagnóstico do Disco e Fragmentação**:
   - Mapa gráfico e detalhado da ocupação dos blocos.
   - Cálculo preciso de **Fragmentação Interna** (desperdício no último bloco).
   - Cálculo de **Fragmentação Externa** (blocos livres dispersos) e comando `compact` para desfragmentação.

### 💾 ETAPA 2 — Entrada/Saída, Escalonamento e RAID
1. **Integração com o Sistema de Arquivos**: Cada operação de gravação/leitura (`write_file`, `create`, `read`) gera requisições de E/S traduzidas em operações físicas de disco.
2. **Escalonamento do Braço de Disco (HDD)**:
   - Simulação e ordenação das requisições na fila de E/S do disco com cálculo do deslocamento total do braço.
   - Algoritmos implementados:
     - **SSTF** (Shortest Seek Time First) — *Conforme Exemplo 2.1*
     - **SCAN** (Algoritmo do Elevador)
     - **C-SCAN** (Circular SCAN)
     - **FCFS** (First-Come, First-Served)
3. **Gerenciamento Alternativo para SSDs (Wear Leveling)**:
   - Organização em **Páginas de Leitura/Gravação** (4 KB) e **Blocos de Apagamento** (Erase Blocks).
   - Mapeamento lógico-físico via **Flash Translation Layer (FTL)** com escrita *Out-of-Place*.
   - **Wear Leveling Dinâmico e Estático** para homogeneizar ciclos de apagamento (P/E cycles), prevenindo desgaste prematuro de células de memória flash.
   - **Garbage Collection (GC)** automático para reciclagem de blocos com páginas inválidas.
4. **Redundância e Tolerância a Falhas via RAID**:
   - **RAID 0** (Striping sem redundância).
   - **RAID 1** (Espelhamento / Mirroring).
   - **RAID 4** (Striping com disco de paridade dedicado).
   - **RAID 5** (Striping com paridade rotativa distribuída) — *Conforme Exemplo 2.2*:
     - Divisão do arquivo em blocos físicos de 4 KB distribuídos pelos discos.
     - Cálculo matemático real de paridade bit a bit / byte a byte via operação **XOR**.
     - Simulação de falha forçada de disco e reconstrução transparente instantânea via XOR: `(Disco 1 XOR Disco 3) -> Reconstrução [OK]`.

### 🛡️ ETAPA 3 — Segurança e Proteção
1. **Privilégios e Modos de Execução**:
   - Diferenciação entre **Modo Usuário** (`MODO_USUARIO`) e **Modo Kernel / Superusuário/Root** (`MODO_KERNEL`).
   - Operações críticas do sistema exigem privilégios elevados.
2. **Gerenciamento de Identidade e Autenticação**:
   - Cadastro de múltiplos usuários e grupos (`root:admin`, `carlos:devs`, `maria:devs`, `joao:users`).
   - Armazenamento seguro de senhas utilizando algoritmo de hashing **SHA-256** com geração de **Salt** individual aleatório.
3. **Controle de Acesso ao Sistema de Arquivos (Matriz / ACL)**:
   - Permissões de **leitura (r)**, **escrita (w)** e **execução (x)** para **Proprietário**, **Grupo** e **Outros** (*Conforme Exemplo 3.1*).
4. **Criptografia e Proteção de Dados em Repouso**:
   - Gravação dos blocos criptografados diretamente na mídia antes da persistência (*Conforme Exemplo 3.2*).
5. **Mecanismos de Integridade e Anti-Vírus Simulado**:
   - Auditoria de hashes SHA-256 de blocos e detecção de vírus/assinaturas maliciosas.

### 🧠 ETAPA 4 — Gerenciamento de Memória (Memória Real e Virtual)
1. **Modelo de Alocação Híbrida**:
   - **Região Estática/Fixa (Reservada)**: Espaço exclusivo de 4 MB na RAM física para o Kernel e processos críticos com alocação contígua e sem paginação.
   - **Região Dinâmica (Memória Virtual)**: Gerenciada por Paginação com molduras de 4 KB para processos comuns de usuários sob demanda (*demand paging*).
2. **Tradução de Endereços**: Conversão de Página Lógica em Moldura Física com detecção de HIT e PAGE FAULT.
3. **Gerenciamento de Page Faults e Substituição LRU**:
   - Algoritmo LRU explícito, descarregando página vítima para Swap (Disco) e mapeando a nova moldura (*Conforme Exemplo 4.2*).
4. **Identificação de Fragmentação e Compactação**:
   - Relatórios de fragmentação interna (desperdício em páginas) e externa (lacunas na área reservada), com compactação contígua (*Conforme Exemplo 4.1*).

### ⚙️ ETAPA 5 — Gerenciamento de Processos e Concorrência
1. **Interface de Criação com Perfil de I/O (Syscalls Embutidas)**:
   - Criação de processos definindo nome, burst time (`--burst <N>ms`), prioridade (`--priority <1|2>`), tipo (`critical` ou `normal`) e agendamento de Syscalls (`--syscall "<spec>"` com instante e duração especificados ou evento aleatório) (*Conforme Exemplo 5.1*).
   - Gestão explícita do ciclo de vida: `NOVO` → `PRONTO` → `EXECUTANDO` → `BLOQUEADO` → `CONCLUÍDO`.
2. **Simulação de Referências a Páginas e Atualização da RAM**:
   - Durante o ciclo de instrução, o processo faz referências dinâmicas a páginas de memória virtual (`run_simulation --process <nome> --steps <N>`).
   - Identificação dinâmica de [HIT] e [PAGE FAULT!], com execução do algoritmo LRU e exibição do resumo das molduras da RAM (*Conforme Exemplo 5.2*).
3. **Bloqueio Automático (Syscalls e Exclusão Mútua via Mutex)**:
   - Transição automática para o estado `BLOQUEADO` quando a CPU atinge o tempo agendado de uma Syscall (com cálculo do instante de retorno/desbloqueio).
   - Bloqueio automático de Threads concorrentes disputando regiões críticas protegidas por `Mutex` (`'Buffer_Video'`) (*Conforme Exemplo 5.3*).
4. **Escalonamento Combinado (Prioridades + Round-Robin)**:
   - Escalonador com filas multinível de prioridade (Prioridade 1 = Alta, Prioridade 2 = Baixa) e política Round-Robin com preempção por Quantum especificado (`schedule --algorithm Priority_RR --quantum 2ms`).
   - Simulação completa da linha do tempo da CPU com preempção por quantum, bloqueios, eventos de retorno de E/S e finalização de processos (*Conforme Exemplo 5.4*).
5. **Relatório de Métricas do Sistema**:
   - Cálculo rigoroso de Tempo de Espera (**WT**), Turnaround Time (**TAT**), Tempo Médio de Espera (**AWT** = 6.33 ms), Tempo Médio de Retorno (**ATT** = 12.00 ms), **Trocas de Contexto Totais** (6 trocas) e **Utilização Global da CPU** (100%).

---

## 🚀 Como Executar

O projeto foi implementado tanto em **Python 3** (`simulator.py`) quanto em **Node.js** (`simulator.js`), utilizando apenas bibliotecas nativas padrão (sem dependências externas).

### Opção 1: Com Python 3
```bash
# Modo interativo (Terminal do simulador)
python simulator.py

# Demonstração rápida da ETAPA 5 (Exemplos 5.1, 5.2, 5.3 e 5.4)
python simulator.py demo5

# Demonstração rápida da ETAPA 4 (Exemplos 4.1 e 4.2)
python simulator.py demo4

# Demonstração rápida da ETAPA 3 (Exemplos 3.1 e 3.2)
python simulator.py demo3

# Demonstração rápida da ETAPA 2 (Exemplos 2.1 e 2.2)
python simulator.py demo2

# Demonstração completa (Etapas 1, 2, 3, 4 e 5)
python simulator.py demo

# Executar bateria de 23 testes automatizados (100% asserts)
python test_all.py
```

### Opção 2: Com Node.js
```bash
# Modo interativo (Terminal do simulador)
node simulator.js

# Demonstração rápida da ETAPA 5 (Exemplos 5.1, 5.2, 5.3 e 5.4)
node simulator.js demo5

# Demonstração rápida da ETAPA 4 (Exemplos 4.1 e 4.2)
node simulator.js demo4

# Demonstração rápida da ETAPA 3 (Exemplos 3.1 e 3.2)
node simulator.js demo3

# Demonstração rápida da ETAPA 2 (Exemplos 2.1 e 2.2)
node simulator.js demo2

# Demonstração completa (Etapas 1, 2, 3, 4 e 5)
node simulator.js demo

# Executar bateria de 23 testes automatizados (100% asserts)
node test_all.js
```

### Opção 3: Script em Lote (Windows)
```cmd
testar.bat
```

---

## 💻 Guia de Comandos do Simulador

### ⚙️ Comandos de Processos, Concorrência e Escalonamento (Etapa 5)
| Comando | Descrição | Exemplo |
|---|---|---|
| `create_process --name <nome> [--burst <N>ms] [--priority <1\|2>] [--syscall <spec>]` | Cria processo com perfil de E/S, prioridade e ciclo de vida PRONTO | `create_process --name "App_Web" --burst 8ms --priority 1 --syscall "read_disk at 3ms (duration: 4ms)"` |
| `run_simulation --process <nome> [--steps <N>]` | Simula ciclos de CPU com referências a páginas, Page Faults e resumo LRU da RAM | `run_simulation --process App_Web --steps 3` |
| `simulate_concurrency` | Demonstra transição para BLOQUEADO por Syscall e disputa de Mutex entre Threads | `simulate_concurrency` |
| `schedule [--algorithm Priority_RR] [--quantum <N>ms]` | Executa escalonamento combinado (Prioridades + Round-Robin) e emite métricas | `schedule --algorithm Priority_RR --quantum 2ms` |
| `demo5` | Executa a demonstração focada na Etapa 5 | `demo5` |

### 🧠 Comandos de Gerenciamento de Memória (Etapa 4)
| Comando | Descrição | Exemplo |
|---|---|---|
| `create_process --name <nome> --size <tam> --type <critical\|normal>` | Cria processo crítico (área contígua) ou comum (memória virtual paginada) | `create_process --name "Kernel_DiskDriver" --size 512KB --type critical` |
| `terminate_process --name <nome>` | Encerra processo e libera suas páginas/molduras ou área contígua | `terminate_process --name "Kernel_NetDriver"` |
| `translate_address --process <nome> --page <n>` | Traduz página lógica para moldura física na RAM com detecção de HIT/PAGE FAULT | `translate_address --process App_Navegador --page 1` |
| `execute_step --process <nome> --instruction <instrucao>` | Simula execução de CPU, detecção de falta de página e substituição LRU | `execute_step --process App_Navegador --instruction "LOAD_DATA Página 2"` |
| `memory_status [--reserved\|--virtual]` | Exibe o mapa contíguo da área reservada, diagnóstico de fragmentação externa ou tabelas de páginas | `memory_status --reserved` |
| `memory_compact [--reserved]` | Compacta os blocos da área reservada eliminando a fragmentação externa (requer Modo Kernel) | `memory_compact --reserved` |
| `demo4` | Executa a demonstração focada na Etapa 4 | `demo4` |

### 🛡️ Comandos de Segurança e Proteção (Etapa 3)
| Comando | Descrição | Exemplo |
|---|---|---|
| `login --user <usr> [--password <pwd>]` | Autentica um usuário no sistema com senha e salt | `login --user carlos` |
| `logout` | Desconecta a sessão atual e retorna para o modo superusuário/root | `logout` |
| `whoami` | Exibe o usuário ativo, grupo e modo de execução atual | `whoami` |
| `users` | Exibe a tabela de identidades, salts e hashes SHA-256 das senhas | `users` |
| `audit_log` | Exibe a trilha de auditoria e eventos de segurança recentes | `audit_log` |
| `useradd <usr> [--group <grp>] [--password <pwd>]` | Cadastra novo usuário (requer Modo Kernel) | `useradd ana --group devs` |
| `groupadd <grupo>` | Cadastra novo grupo de segurança (requer Modo Kernel) | `groupadd financeiro` |
| `chmod <permissao> <caminho>` | Altera permissões octais/simbólicas (dono ou root) | `chmod 750 /sistema/config.sys` |
| `chown <usuario>[:<grupo>] <caminho>` | Altera dono e/ou grupo do arquivo/diretório (requer Modo Kernel) | `chown carlos:devs /dados/planilha.csv` |
| `encrypt_file <caminho> --key <chave>` | Criptografa o conteúdo gravado nos blocos físicos do disco | `encrypt_file /home/carlos/segredo.txt --key "MinhaChave123"` |
| `decrypt_file <caminho> --key <chave>` | Descriptografa e restaura o arquivo nos blocos físicos | `decrypt_file /home/carlos/segredo.txt --key "MinhaChave123"` |
| `antivirus_scan [caminho]` | Varredura de integridade de hashes físicos e assinaturas maliciosas | `antivirus_scan /` |
| `tamper_block <id> [conteudo]` | Simula adulteração direta de bloco físico (requer Modo Kernel) | `tamper_block 2` |
| `infect_file <caminho> [assinatura]` | Injeta assinatura maliciosa para teste do antivírus (requer Modo Kernel) | `infect_file /sistema/logs/app.log TROJAN_PAYLOAD` |

### 💾 Comandos de Entrada/Saída & Armazenamento (Etapa 2)
| Comando | Descrição | Exemplo |
|---|---|---|
| `write_file <caminho> ["texto"] [--size <tam>] [trilhas]` | Gravação integrada (E/S, RAID e Escalonamento) | `write_file /sistema/logs/app.log "Novo Registro" [E/S] Requisições de leitura/escrita pendentes nas trilhas: [98, 183, 37, 122, 14]` |
| `disk_schedule [trilhas] [--head N] [--algo ALGO]` | Simula o escalonador do braço (SSTF, SCAN, C-SCAN, FCFS) | `disk_schedule [98, 183, 37, 122, 14] --head 53 --algo sstf` |
| `raid_status` | Exibe o status e discos do arranjo RAID ativo | `raid_status` |
| `raid_config <raid0\|raid1\|raid4\|raid5> [num_discos]` | Altera o nível do arranjo RAID (requer Modo Kernel) | `raid_config raid5 3` |
| `raid_fail <disco_id>` | Força falha em um disco específico | `raid_fail 2` |
| `raid_recover <disco_id>` | Reconstrói o disco falho usando paridade XOR | `raid_recover 2` |
| `ssd_status` | Exibe o mapa físico dos blocos flash, ciclos P/E e Wear Leveling | `ssd_status` |
| `ssd_write <caminho> [paginas]` | Simula escrita out-of-place e desgaste em SSD | `ssd_write /dados/teste.bin 4` |

### 🗂️ Comandos do Sistema de Arquivos (Etapa 1)
| Comando | Descrição | Exemplo |
|---|---|---|
| `mkdir <caminho>` | Cria um diretório (absoluto ou relativo) | `mkdir /sistema/logs` |
| `create <caminho> --size <tam>` | Cria arquivo no sistema de arquivos | `create /sistema/logs/app.log --size 10KB` |
| `read <caminho>` ou `read_file <caminho>` | Lê metadados, permissões, blocos e conteúdo do arquivo | `read /sistema/logs/app.log` |
| `update <caminho> --size <tam>` | Altera o tamanho de um arquivo | `update /sistema/logs/app.log --size 14KB` |
| `rm <caminho>` | Remove arquivo ou diretório | `rm /sistema/logs/app.log` |
| `cd <caminho>` | Navega para outro diretório | `cd /sistema/logs` ou `cd ..` |
| `pwd` | Exibe o diretório de trabalho atual | `pwd` |
| `ls [caminho]` | Lista os arquivos e subdiretórios | `ls` |
| `tree` | Exibe graficamente a hierarquia de diretórios | `tree` |
| `fs_status [--details]` | Exibe o mapa físico do disco e fragmentação | `fs_status --details` |
| `strategy <tipo>` | Alterna a alocação física (`INDEXED`, `CONTIGUOUS`, `LINKED`) | `strategy contiguous` |
| `compact` | Desfragmenta o disco (requer Modo Kernel) | `compact` |
| `demo` | Executa a demonstração completa (Etapas 1, 2, 3 e 4) | `demo` |
| `demo2` | Executa a demonstração focada na Etapa 2 | `demo2` |
| `demo3` | Executa a demonstração focada na Etapa 3 | `demo3` |
| `demo4` | Executa a demonstração focada na Etapa 4 | `demo4` |
| `exit` | Encerra o simulador | `exit` |

### Exemplo 5.1 — Criação de Processos com Perfil de I/O (Syscalls Agendadas)
```text
> create_process --name "App_Web" --burst 8ms --priority 1 --syscall "read_disk at 3ms (duration: 4ms)"
[CRIAÇÃO DE PROCESSO] PID: 101 | Nome: App_Web | Prioridade: 1 (Alta)
Alocação     : Memória Virtual Paginada (Tabela de Páginas criada)
Syscall/I/O  : Agendada para t=3ms (Duração do Bloqueio: 4ms)
Estado Inicial: PRONTO

> create_process --name "App_Render" --burst 5ms --priority 2 --syscall "random"
[CRIAÇÃO DE PROCESSO] PID: 102 | Nome: App_Render | Prioridade: 2 (Baixa)
Alocação     : Memória Virtual Paginada (Tabela de Páginas criada)
Syscall/I/O  : Evento Aleatório Habilitado
Estado Inicial: PRONTO
```

### Exemplo 5.2 — Execução com Referências a Páginas e Atualização da RAM
```text
> run_simulation --process App_Web --steps 3
--- STEP 1 (t=1ms) | Executando PID 101 ---
CPU acessa: Página Lógica 02 -> [RAM: Moldura 05 - HIT] | Histórico LRU: Pág 02 atualizada (t=1ms)

--- STEP 2 (t=2ms) | Executando PID 101 ---
CPU acessa: Página Lógica 07 -> [RAM: Moldura 12 - HIT] | Histórico LRU: Pág 07 atualizada (t=2ms)

--- STEP 3 (t=3ms) | Executando PID 101 ---
CPU acessa: Página Lógica 04 -> [PAGE FAULT!]
Substituição LRU: Página Lógica 01 do PID 102 (não usada há 30ms) removida para o Swap.
Página Lógica 04 alocada na Moldura 08.

[RESUMO DA GERÊNCIA DE MEMÓRIA (RAM DINÂMICA)]
+------------------+---------------+-------------------+---------------------+
| Moldura RAM (F)  | Processo/Pág  | Estado de Acesso  | Último Acesso (LRU) |
+------------------+---------------+-------------------+---------------------+
|    Moldura 05    | PID 101 / P2  | HIT               | t = 1 ms            |
|    Moldura 12    | PID 101 / P7  | HIT               | t = 2 ms            |
|    Moldura 08    | PID 101 / P4  | PAGE FAULT (NEW)  | t = 3 ms            |
+------------------+---------------+-------------------+---------------------+
```

### Exemplo 5.3 — Bloqueio por Syscall Embutida e Mutex Concorrente
```text
--- CONTINUAÇÃO DA EXECUÇÃO (t=3ms) ---
[SYSCALL DETECTADA]: PID 101 atingiu a instrução de leitura de disco agendada para t=3ms!
- Mudança de Estado: EXECUTANDO -> BLOQUEADO (E/S de Disco).
- Tempo de Retorno Previsto do Bloqueio: 4ms (Desbloqueio em t=7ms).
- CPU liberada -> Escalonador seleciona próximo processo da Fila de Pronto.

[CONCORRÊNCIA DE THREADS EM PID 102]
[t=4ms] Thread T1 (PID 102) tenta acessar Região Crítica ('Buffer_Video').
        Mutex [LIVRE] -> T1 adquire o Mutex [BLOQUEADO].
[t=5ms] Thread T2 (PID 102) tenta acessar Região Crítica ('Buffer_Video').
        Mutex [BLOQUEADO por T1]!

        - Mudança de Estado de T2: EXECUTANDO -> BLOQUEADO (Aguardando Mutex).
```

### Exemplo 5.4 — Escalonamento Combinado (Prioridade + Round-Robin) e Métricas Finais
```text
> schedule --algorithm Priority_RR --quantum 2ms
Fila de Pronto Inicial:
- Prioridade 1 (Alta) : [PID 101 (Burst 8ms), PID 103 (Burst 4ms)]
- Prioridade 2 (Baixa): [PID 102 (Burst 5ms)]

--- LINHA DO TEMPO DA CPU ---
[0ms - 2ms] Executando PID 101 | Quantum 2ms expirou -> Volta p/ Fila P1
[2ms - 4ms] Executando PID 103 | Quantum 2ms expirou -> Volta p/ Fila P1
[4ms - 7ms] Executando PID 101 | Dispara Syscall -> Estado BLOQUEADO (até t=8ms)
[7ms - 9ms] Executando PID 103 | PID 103 CONCLUÍDO!
[8ms]       Evento E/S: PID 101 encerra leitura -> Estado BLOQUEADO -> PRONTO
[9ms -11ms] Executando PID 101 | PID 101 CONCLUÍDO! (Fila P1 VAZIA)
[11ms-13ms] Executando PID 102 | Quantum 2ms expirou -> Volta p/ Fila P2
[13ms-16ms] Executando PID 102 | PID 102 CONCLUÍDO!

================ METRICAS FINAIS DO ESCALONADOR ================
+----------+------------+---------------+-------------------+---------------------+
| Processo | Prioridade | Tempo Chegada | Tempo Espera (WT) | Turnaround Time(TAT)|
+----------+------------+---------------+-------------------+---------------------+
| PID 101  |     1      |      0 ms     |        3 ms       |        11 ms        |
| PID 103  |     1      |      0 ms     |        5 ms       |         9 ms        |
| PID 102  |     2      |      0 ms     |       11 ms       |        16 ms        |
+----------+------------+---------------+-------------------+---------------------+

* Tempo Médio de Espera (AWT)  : 6.33 ms
* Tempo Médio de Retorno (ATT) : 12.00 ms
* Trocas de Contexto Totais    : 6 trocas
* Utilização Global da CPU     : 100%
```

---

## 📊 Exemplos das Etapas Anteriores (Conforme Enunciado)

### Exemplo 4.1 — Área Reservada (Alocação Contígua, Fragmentação Externa e Compactação)
```text
> create_process --name "Kernel_DiskDriver" --size 512KB --type critical
- Alocado de forma contígua na Área Reservada: [1.0 MB até 1.5 MB] (512 KB)

> create_process --name "Kernel_NetDriver" --size 1024KB --type critical
- Alocado de forma contígua na Área Reservada: [1.5 MB até 2.5 MB] (1024 KB)

> create_process --name "Kernel_CryptoEngine" --size 512KB --type critical
- Alocado de forma contígua na Área Reservada: [2.5 MB até 3.0 MB] (512 KB)

> terminate_process --name "Kernel_NetDriver"
[ENCERRAMENTO DE PROCESSO CRÍTICO] Processo 'Kernel_NetDriver' finalizado.
Área de 1024 KB no intervalo [1.5 MB a 2.5 MB] liberada na Área Reservada da RAM.

> memory_status --reserved
--- MAPA DA ÁREA CRÍTICA/RESERVADA DA RAM (Total: 4 MB - Alocação Fixa) ---
[0.0 MB - 1.0 MB] : Núcleo Base do SO    (1024 KB) [OCUPADO]
[1.0 MB - 1.5 MB] : Kernel_DiskDriver   (512 KB)  [OCUPADO]
[1.5 MB - 2.5 MB] : FRAGMENTO LIVRE 1   (1024 KB) [LIVRE - LACUNA]
[2.5 MB - 3.0 MB] : Kernel_CryptoEngine (512 KB)  [OCUPADO]
[3.0 MB - 4.0 MB] : FRAGMENTO LIVRE 2   (1024 KB) [LIVRE - LACUNA]

--- DIAGNÓSTICO DE FRAGMENTAÇÃO EXTERNA ---
Total de Memória Livre na Área Reservada : 2048 KB (2.0 MB)
Maior Bloco Contíguo Disponível          : 1024 KB (1.0 MB)
Fragmentação Externa Detectada           : SIM (2 fragmentos não contíguos)
Status: Uma requisição contígua de 1536 KB falhará por ausência de bloco único.

> memory_compact --reserved
[EXECUTANDO COMPACTAÇÃO DA ÁREA RESERVADA DA RAM]
Realocando blocos contíguos para eliminar a fragmentação externa...
- Mapeamento de 'Kernel_CryptoEngine': [2.5 MB a 3.0 MB] -> Ajustado para: [1.5 MB a 2.0 MB]

--- MAPA APÓS COMPACTAÇÃO ---
[0.0 MB - 1.0 MB] : Núcleo Base do SO    (1024 KB) [OCUPADO]
[1.0 MB - 1.5 MB] : Kernel_DiskDriver   (512 KB)  [OCUPADO]
[1.5 MB - 2.0 MB] : Kernel_CryptoEngine (512 KB)  [OCUPADO]
[2.0 MB - 4.0 MB] : Bloco Livre Contíguo (2048 KB) [LIVRE]
Resultado: Fragmentação externa eliminada. Maior bloco contíguo: 2048 KB.
```

### Exemplo 4.2 — Área de Memória Virtual (Paginada, Fragmentação Interna e LRU)
```text
> create_process --name "App_Navegador" --size 10KB --type normal
[CRIAÇÃO DE PROCESSO NÃO CRÍTICO - MEMÓRIA VIRTUAL]
Tamanho do Processo : 10 KB (10240 Bytes)
Tamanho da Página   : 4 KB (4096 Bytes)
Cálculo de Páginas  : 10 KB / 4 KB = 2.5 -> Requer 3 Páginas Lógicas (Páginas 0, 1 e 2).

--- ANÁLISE DE FRAGMENTAÇÃO INTERNA ---
Página Lógica 0 : 4096 Bytes ocupados (100%)
Página Lógica 1 : 4096 Bytes ocupados (100%)
Página Lógica 2 : 2048 Bytes ocupados (50% de uso)
Fragmentação Interna Total: 2048 Bytes de desperdício na Página Lógica 2.
Status: Tabela de Páginas gerada sem alocar molduras na RAM (Alocação por demanda).

> translate_address --process App_Navegador --page 1
[TRADUÇÃO DE ENDEREÇO: PÁGINA LÓGICA -> MOLDURA FÍSICA]
Solicitação: Página Lógica 1 -> Mapeada na Moldura Física 12 (RAM Dinâmica) [HIT]

> execute_step --process App_Navegador --instruction "LOAD_DATA Página 2"
[CPU - REFERÊNCIA DE MEMÓRIA EM EXECUÇÃO]
App_Navegador requisita acesso à Página Lógica 2...
- Consulta Tabela de Páginas -> Página Lógica 2 NÃO ESTÁ NA RAM!

[PAGE FAULT DETECTADO]: Página Lógica 2 ausente na RAM!
Memória RAM cheia. Executando Substituição de Página (Algoritmo LRU):
- Analisando histórico de acesso: Página Lógica 0 do PID 102 não é usada há 45ms (Mais antiga).
- Removendo Página Lógica 0 do PID 102 da RAM -> Salvando no Swap (Disco).
- Carregando Página Lógica 2 do App_Navegador na Moldura Física 88 (RAM Dinâmica).
- Tabela de Páginas atualizada: Página Lógica 2 ---> Moldura Física 88.
```

### Exemplo 5.1 — Criação de Processos com Perfil de I/O (Syscalls Agendadas)
```text
> create_process --name "App_Web" --burst 8ms --priority 1 --syscall "read_disk at 3ms (duration: 4ms)"
[CRIAÇÃO DE PROCESSO] PID: 101 | Nome: App_Web | Prioridade: 1 (Alta)
Alocação     : Memória Virtual Paginada (Tabela de Páginas criada)
Syscall/I/O  : Agendada para t=3ms (Duração do Bloqueio: 4ms)
Estado Inicial: PRONTO

> create_process --name "App_Render" --burst 5ms --priority 2 --syscall "random"
[CRIAÇÃO DE PROCESSO] PID: 102 | Nome: App_Render | Prioridade: 2 (Baixa)
Alocação     : Memória Virtual Paginada (Tabela de Páginas criada)
Syscall/I/O  : Evento Aleatório Habilitado
Estado Inicial: PRONTO
```

### Exemplo 5.2 — Execução com Referências a Páginas e Atualização da RAM
```text
> run_simulation --process App_Web --steps 3
--- STEP 1 (t=1ms) | Executando PID 101 ---
CPU acessa: Página Lógica 02 -> [RAM: Moldura 05 - HIT] | Histórico LRU: Pág 02 atualizada (t=1ms)

--- STEP 2 (t=2ms) | Executando PID 101 ---
CPU acessa: Página Lógica 07 -> [RAM: Moldura 12 - HIT] | Histórico LRU: Pág 07 atualizada (t=2ms)

--- STEP 3 (t=3ms) | Executando PID 101 ---
CPU acessa: Página Lógica 04 -> [PAGE FAULT!]
Substituição LRU: Página Lógica 01 do PID 102 (não usada há 30ms) removida para o Swap.
Página Lógica 04 alocada na Moldura 08.

[RESUMO DA GERÊNCIA DE MEMÓRIA (RAM DINÂMICA)]
+------------------+---------------+-------------------+---------------------+
| Moldura RAM (F)  | Processo/Pág  | Estado de Acesso  | Último Acesso (LRU) |
+------------------+---------------+-------------------+---------------------+
|    Moldura 05    | PID 101 / P2  | HIT               | t = 1 ms            |
|    Moldura 12    | PID 101 / P7  | HIT               | t = 2 ms            |
|    Moldura 08    | PID 101 / P4  | PAGE FAULT (NEW)  | t = 3 ms            |
+------------------+---------------+-------------------+---------------------+
```

### Exemplo 5.3 — Bloqueio por Syscall Embutida e Mutex Concorrente
```text
--- CONTINUAÇÃO DA EXECUÇÃO (t=3ms) ---
[SYSCALL DETECTADA]: PID 101 atingiu a instrução de leitura de disco agendada para t=3ms!
- Mudança de Estado: EXECUTANDO -> BLOQUEADO (E/S de Disco).
- Tempo de Retorno Previsto do Bloqueio: 4ms (Desbloqueio em t=7ms).
- CPU liberada -> Escalonador seleciona próximo processo da Fila de Pronto.

[CONCORRÊNCIA DE THREADS EM PID 102]
[t=4ms] Thread T1 (PID 102) tenta acessar Região Crítica ('Buffer_Video').
        Mutex [LIVRE] -> T1 adquire o Mutex [BLOQUEADO].
[t=5ms] Thread T2 (PID 102) tenta acessar Região Crítica ('Buffer_Video').
        Mutex [BLOQUEADO por T1]!

        - Mudança de Estado de T2: EXECUTANDO -> BLOQUEADO (Aguardando Mutex).
```

### Exemplo 5.4 — Escalonamento Combinado (Prioridade + Round-Robin) e Métricas Finais
```text
> schedule --algorithm Priority_RR --quantum 2ms
Fila de Pronto Inicial:
- Prioridade 1 (Alta) : [PID 101 (Burst 8ms), PID 103 (Burst 4ms)]
- Prioridade 2 (Baixa): [PID 102 (Burst 5ms)]

--- LINHA DO TEMPO DA CPU ---
[0ms - 2ms] Executando PID 101 | Quantum 2ms expirou -> Volta p/ Fila P1
[2ms - 4ms] Executando PID 103 | Quantum 2ms expirou -> Volta p/ Fila P1
[4ms - 7ms] Executando PID 101 | Dispara Syscall -> Estado BLOQUEADO (até t=8ms)
[7ms - 9ms] Executando PID 103 | PID 103 CONCLUÍDO!
[8ms]       Evento E/S: PID 101 encerra leitura -> Estado BLOQUEADO -> PRONTO
[9ms -11ms] Executando PID 101 | PID 101 CONCLUÍDO! (Fila P1 VAZIA)
[11ms-13ms] Executando PID 102 | Quantum 2ms expirou -> Volta p/ Fila P2
[13ms-16ms] Executando PID 102 | PID 102 CONCLUÍDO!

================ METRICAS FINAIS DO ESCALONADOR ================
+----------+------------+---------------+-------------------+---------------------+
| Processo | Prioridade | Tempo Chegada | Tempo Espera (WT) | Turnaround Time(TAT)|
+----------+------------+---------------+-------------------+---------------------+
| PID 101  |     1      |      0 ms     |        3 ms       |        11 ms        |
| PID 103  |     1      |      0 ms     |        5 ms       |         9 ms        |
| PID 102  |     2      |      0 ms     |       11 ms       |        16 ms        |
+----------+------------+---------------+-------------------+---------------------+

* Tempo Médio de Espera (AWT)  : 6.33 ms
* Tempo Médio de Retorno (ATT) : 12.00 ms
* Trocas de Contexto Totais    : 6 trocas
* Utilização Global da CPU     : 100%
```

---

## 📊 Exemplos das Etapas Anteriores (Conforme Enunciado)

### Exemplo 3.1 — Autenticação e Verificação de Matriz/ACL
```text
> login --user carlos
Senha: **********
Autenticado com sucesso. Usuário: 'carlos' | Grupo: 'devs' | Modo: MODO_USUARIO

> read_file /sistema/config.sys
[SISTEMA DE SEGURANÇA - VERIFICAÇÃO DE ACL]
Objeto      : /sistema/config.sys
Proprietário: root (Grupo: admin)
Permissões  : rwxr-x--- (750)
Ação Pedida : LEITURA por 'carlos' (Grupo: devs)

[NEGADO]: O usuário 'carlos' não possui permissão de leitura no objeto '/sistema/config.sys'.
Tentativa não autorizada registrada nos logs do sistema.
```

### Exemplo 3.2 — Criptografia de Conteúdo e Anti-Vírus Simulado
```text
> encrypt_file /home/carlos/segredo.txt --key "MinhaChave123"
Arquivo '/home/carlos/segredo.txt' criptografado com sucesso.
Conteúdo gravado nos blocos físicos: "0xA52741B... (Encrypted Ciphertext)"

> antivirus_scan /
[MÓDULO DE SEGURANÇA - VARREDURA DE INTEGRIDADE]
Analisando 3 arquivos em busca de assinaturas maliciosas e hashes corrompidos...
- /sistema/config.sys      : [OK - Íntegro]
- /sistema/logs/app.log    : [ALERTA] Hash do bloco difere do registro oficial!
Resultado: Possível modificação direta não autorizada no bloco do disco.
- /home/carlos/segredo.txt : [OK - Criptografado e Íntegro]
```

### Exemplo 2.1 — Escalonamento do Braço do Disco (SSTF)
```text
> write_file /sistema/logs/app.log "Novo Registro" [E/S] Requisições de leitura/escrita pendentes nas trilhas: [98, 183, 37, 122, 14]
Posição atual da cabeça de leitura: Trilha 53
--- ESCALONAMENTO DE DISCO: SSTF (Shortest Seek Time First) ---
Ordem de Atendimento: 53 -> 37 -> 14 -> 98 -> 122 -> 183
Deslocamento da Cabeça: |53-37| + |37-14| + |14-98| + |98-122| + |122-183|
Total de Movimento: 16 + 23 + 84 + 24 + 61 = 208 trilhas
```

### Exemplo 2.2 — Gravação Física sob Arranjo RAID 5
```text
> write_file /dados/planilha.csv --size 8KB
Arranjo Ativo: RAID 5 (3 Discos Físicos, Blocos de 4 KB)

[E/S - DISTRIBUIÇÃO EM DISCO]
Disco 1: [Bloco 01: Dados da Planilha - Part 1 (4 KB)]
Disco 2: [Bloco 02: Dados da Planilha - Part 2 (4 KB)]
Disco 3: [PARIDADE : XOR(Bloco 01, Bloco 02)]

[TESTE DE FALHA SIMULADO]
* Falha forçada no Disco 2!
* Recuperação do Bloco 02 via operação XOR: (Disco 1 XOR Disco 3) -> Reconstrução [OK]
```
