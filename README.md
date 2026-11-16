# Simulador de Sistema de Arquivos, Entrada/Saída & Segurança (SO) - Etapas 1, 2 e 3

> **Disciplina**: Sistemas Operacionais  
> **Professor**: Douglas Veras e Silva  
> **Tema**: Gerenciamento de Arquivos, Hierarquia em Árvore, Alocação de Blocos, Subsistema de E/S, Escalonamento de Braço (HDD), Wear Leveling (SSD), Redundância via RAID, Privilégios e Modos de Execução, Autenticação com Hashing/Salt, Controle de Acesso (ACL), Criptografia em Repouso e Integridade/Antivírus Simulado.

---

## 📌 Visão Geral do Projeto

Este projeto implementa um **Simulador Integrado de Sistema de Arquivos, Subsistema de Entrada/Saída (E/S) e Segurança/Proteção**, projetado para demonstrar na prática os conceitos fundamentais de sistemas operacionais modernos.

O simulador integra três grandes etapas:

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
   - Operações críticas do sistema (configuração de disco, compactação, alteração de RAID, criação de usuários/grupos, injeção/tamper direto em blocos físicos) exigem privilégios elevados.
2. **Gerenciamento de Identidade e Autenticação**:
   - Cadastro de múltiplos usuários e grupos (`root:admin`, `carlos:devs`, `maria:devs`, `joao:users`).
   - Armazenamento seguro de senhas utilizando algoritmo de hashing **SHA-256** com geração de **Salt** aleatório e independente por usuário.
   - Comandos: `login`, `logout`, `whoami`, `useradd`, `groupadd`, `users`.
3. **Controle de Acesso ao Sistema de Arquivos (Matriz / ACL)**:
   - Matriz de Controle de Acesso associada a todos os arquivos e diretórios: permissões de **leitura (r)**, **escrita (w)** e **execução (x)** para **Proprietário**, **Grupo** e **Outros** (formatos octal como `750`, `644`, `777` e simbólico como `rwxr-x---`).
   - Relatório detalhado e bloqueio estrito em caso de violação de acesso (*Conforme Exemplo 3.1*).
   - Comandos: `chmod`, `chown`.
4. **Criptografia e Proteção de Dados em Repouso**:
   - Criptografia simétrica com keystream derivado via HMAC-SHA256 CTR (zero dependências externas).
   - O conteúdo confidencial é gravado diretamente criptografado nos blocos físicos do disco antes da persistência (*Conforme Exemplo 3.2*).
   - Comandos: `encrypt_file <caminho> --key <chave>`, `decrypt_file <caminho> --key <chave>`.
5. **Mecanismos de Integridade e Anti-Vírus Simulado**:
   - Rotina de auditoria e varredura de integridade em profundidade (`antivirus_scan <caminho>`).
   - Verificação de integridade física através de hashes SHA-256 de cada bloco no disco: detecta adulteração direta ou bypass do sistema de arquivos (*Conforme Exemplo 3.2*).
   - Motor de detecção heurística e por assinaturas maliciosas de vírus (Trojans, Ransomwares, Rootkits, Backdoors).
   - Comandos de simulação: `tamper_block <id> [dado]` (adulteração direta em baixo nível), `infect_file <caminho> [assinatura]`.
6. **Auditoria e Logs de Segurança**:
   - Registro cronológico detalhado de todos os eventos de autenticação, acessos negados, modificações de permissão, criptografia e alertas de integridade (`audit_log`).

---

## 🚀 Como Executar

O projeto foi implementado tanto em **Python 3** (`simulator.py`) quanto em **Node.js** (`simulator.js`), utilizando apenas bibliotecas nativas padrão (sem dependências externas).

### Opção 1: Com Python 3
```bash
# Modo interativo (Terminal do simulador)
python simulator.py

# Demonstração rápida da ETAPA 3 (Exemplos 3.1 e 3.2)
python simulator.py demo3

# Demonstração rápida da ETAPA 2 (Exemplos 2.1 e 2.2)
python simulator.py demo2

# Demonstração completa (Etapas 1, 2 e 3)
python simulator.py demo

# Executar bateria de 13 testes automatizados (100% asserts)
python test_all.py
```

### Opção 2: Com Node.js
```bash
# Modo interativo (Terminal do simulador)
node simulator.js

# Demonstração rápida da ETAPA 3 (Exemplos 3.1 e 3.2)
node simulator.js demo3

# Demonstração rápida da ETAPA 2 (Exemplos 2.1 e 2.2)
node simulator.js demo2

# Demonstração completa (Etapas 1, 2 e 3)
node simulator.js demo

# Executar bateria de 13 testes automatizados (100% asserts)
node test_all.js
```

### Opção 3: Script em Lote (Windows)
```cmd
testar.bat
```

---

## 💻 Guia de Comandos do Simulador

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
| `demo` | Executa a demonstração completa (Etapas 1, 2 e 3) | `demo` |
| `demo2` | Executa a demonstração focada na Etapa 2 | `demo2` |
| `demo3` | Executa a demonstração focada na Etapa 3 | `demo3` |
| `exit` | Encerra o simulador | `exit` |

---

## 📊 Exemplos de Execução (Conforme Enunciado)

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
