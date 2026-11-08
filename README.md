# Simulador de Sistema de Arquivos e Entrada/Saída (SO) - Etapas 1 e 2

> **Disciplina**: Sistemas Operacionais  
> **Professor**: Douglas Veras e Silva  
> **Tema**: Gerenciamento de Arquivos, Hierarquia em Árvore, Alocação de Blocos, Subsistema de E/S, Escalonamento de Braço (HDD), Wear Leveling (SSD) e Redundância via RAID

---

## 📌 Visão Geral do Projeto

Este projeto implementa um **Simulador Integrado de Sistema de Arquivos e Subsistema de Entrada/Saída (E/S)**, projetado para demonstrar na prática os conceitos fundamentais de armazenamento secundário em Sistemas Operacionais.

O simulador é dividido em duas grandes etapas integradas:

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

---

## 🚀 Como Executar

O projeto foi implementado tanto em **Python 3** (`simulator.py`) quanto em **Node.js** (`simulator.js`), utilizando apenas bibliotecas nativas (sem dependências externas).

### Opção 1: Com Python 3
```bash
# Modo interativo (Terminal do simulador)
python simulator.py

# Demonstração rápida dos Exemplos 2.1 e 2.2 da Etapa 2
python simulator.py demo2

# Demonstração completa (Etapa 1 + Etapa 2)
python simulator.py demo

# Executar bateria de testes automatizados
python test_all.py
```

### Opção 2: Com Node.js
```bash
# Modo interativo (Terminal do simulador)
node simulator.js

# Demonstração rápida dos Exemplos 2.1 e 2.2 da Etapa 2
node simulator.js demo2

# Demonstração completa (Etapa 1 + Etapa 2)
node simulator.js demo

# Executar bateria de testes automatizados
node test_all.js
```

---

## 💻 Guia de Comandos do Simulador

| Comando | Descrição | Exemplo |
|---|---|---|
| `write_file <caminho> ["texto"] [--size <tam>] [trilhas]` | Gravação integrada (E/S, RAID e Escalonamento) | `write_file /sistema/logs/app.log "Novo Registro" [E/S] Requisições de leitura/escrita pendentes nas trilhas: [98, 183, 37, 122, 14]` |
| `disk_schedule [trilhas] [--head N] [--algo ALGO]` | Simula o escalonador do braço (SSTF, SCAN, C-SCAN, FCFS) | `disk_schedule [98, 183, 37, 122, 14] --head 53 --algo sstf` |
| `raid_status` | Exibe o status e discos do arranjo RAID ativo | `raid_status` |
| `raid_config <raid0\|raid1\|raid4\|raid5> [num_discos]` | Altera o nível do arranjo RAID | `raid_config raid5 3` |
| `raid_fail <disco_id>` | Força falha em um disco específico | `raid_fail 2` |
| `raid_recover <disco_id>` | Reconstrói o disco falho usando paridade XOR | `raid_recover 2` |
| `ssd_status` | Exibe o mapa físico dos blocos flash, ciclos P/E e Wear Leveling | `ssd_status` |
| `ssd_write <caminho> [paginas]` | Simula escrita out-of-place e desgaste em SSD | `ssd_write /dados/teste.bin 4` |
| `mkdir <caminho>` | Cria um diretório (absoluto ou relativo) | `mkdir /sistema/logs` |
| `create <caminho> --size <tam>` | Cria arquivo no sistema de arquivos | `create /sistema/logs/app.log --size 10KB` |
| `read <caminho>` ou `cat <caminho>` | Lê metadados, blocos e conteúdo do arquivo | `read /sistema/logs/app.log` |
| `update <caminho> --size <tam>` | Altera o tamanho de um arquivo | `update /sistema/logs/app.log --size 14KB` |
| `rm <caminho>` | Remove arquivo ou diretório | `rm /sistema/logs/app.log` |
| `cd <caminho>` | Navega para outro diretório | `cd /sistema/logs` ou `cd ..` |
| `pwd` | Exibe o diretório de trabalho atual | `pwd` |
| `ls [caminho]` | Lista os arquivos e subdiretórios | `ls` |
| `tree` | Exibe graficamente a hierarquia de diretórios | `tree` |
| `fs_status [--details]` | Exibe o mapa físico do disco e fragmentação | `fs_status --details` |
| `strategy <tipo>` | Alterna a alocação física (`INDEXED`, `CONTIGUOUS`, `LINKED`) | `strategy contiguous` |
| `compact` | Desfragmenta o disco (elimina fragmentação externa) | `compact` |
| `demo` | Executa a demonstração completa (Etapas 1 e 2) | `demo` |
| `demo2` | Executa a demonstração focada na Etapa 2 | `demo2` |
| `exit` | Encerra o simulador | `exit` |

---

## 📊 Exemplos de Execução (Conforme Enunciado)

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

### Demonstração de SSD e Nivelamento de Desgaste (Wear Leveling)
```text
=== GERENCIAMENTO SSD (NAND FLASH) E WEAR LEVELING ===
Páginas por Bloco: 4 (4 KB/página) | Total: 8 Blocos
Mapeamento: Flash Translation Layer (FTL) com Escrita Out-of-Place

[MAPA FÍSICO DOS BLOCOS FLASH]
Bloco 00 [Ciclos P/E: 00] Páginas: [I] [I] [V] [V] | Saúde: 100.0%
Bloco 01 [Ciclos P/E: 00] Páginas: [V] [V] [L] [L] | Saúde: 100.0%
...
--- RELATÓRIO DE WEAR LEVELING (NIVELAMENTO DE DESGASTE) ---
Ciclos Mínimos de Apagamento : 0
Ciclos Máximos de Apagamento : 0
Desvio de Desgaste (Delta Max-Min): 0 ciclos
Diagnóstico de Vida Útil     : DESGASTE UNIFORME - Algoritmo de Wear Leveling balanceando perfeitamente a vida útil das células.
```
