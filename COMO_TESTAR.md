# 📋 Guia de Testes do Simulador (Etapas 1 e 2)

Este guia orienta a validação de todos os requisitos exigidos pelo Prof. Douglas Veras e Silva para as **Etapas 1 e 2** da disciplina de Sistemas Operacionais.

---

## ⚡ 1. Teste Rápido (Demonstração Automática)

### Demonstração dos Requisitos da ETAPA 2 (Exemplos 2.1, 2.2 e SSD):
```bash
# Com Python 3:
python simulator.py demo2

# Ou com Node.js:
node simulator.js demo2
```

### Demonstração Completa (Etapa 1 + Etapa 2):
```bash
# Com Python 3:
python simulator.py demo

# Ou com Node.js:
node simulator.js demo
```

---

## 🧪 2. Bateria de Testes Automatizados (Asserts de 100%)

Executa a validação de 7 suítes completas de testes unitários e de integração:
```bash
# Com Python 3:
python test_all.py

# Com Node.js:
node test_all.js
```

---

## 🖥️ 3. Teste Interativo Passo a Passo (No Terminal)

Inicie o simulador interativo:
```bash
python simulator.py
# ou: node simulator.js
```

### Teste do Requisito 1 & 2: Escalonamento do Braço de Disco (Exemplo 2.1)
Copie e cole:
```text
write_file /sistema/logs/app.log "Novo Registro" [E/S] Requisições de leitura/escrita pendentes nas trilhas: [98, 183, 37, 122, 14]
```
**Resultado esperado:**
* Posição da cabeça: Trilha 53
* Atendimento SSTF: `53 -> 37 -> 14 -> 98 -> 122 -> 183`
* Deslocamento: `|53-37| + |37-14| + |14-98| + |98-122| + |122-183|`
* Total de movimento: `16 + 23 + 84 + 24 + 61 = 208 trilhas`

Você também pode comparar com os outros algoritmos de escalonamento:
```text
disk_schedule [98, 183, 37, 122, 14] --head 53 --algo scan
disk_schedule [98, 183, 37, 122, 14] --head 53 --algo c-scan
disk_schedule [98, 183, 37, 122, 14] --head 53 --algo fcfs
```

---

### Teste do Requisito 3: Gravação Física e Tolerância a Falhas via RAID 5 (Exemplo 2.2)
Copie e cole:
```text
write_file /dados/planilha.csv --size 8KB
```
**Resultado esperado:**
* Distribuição nos 3 discos físicos (Blocos de 4 KB).
* Disco 1: Bloco 01 (Part 1).
* Disco 2: Bloco 02 (Part 2).
* Disco 3: Bloco de Paridade `XOR(Bloco 01, Bloco 02)`.
* Falha forçada simulada no Disco 2.
* Reconstrução automática via XOR do Disco 1 com o Disco 3: `Reconstrução [OK]`.

Para testar falhas e reconstrução manuais:
```text
raid_status
raid_fail 2
raid_status
raid_recover 2
raid_status
```

---

### Teste do Requisito 2 (Alternativa SSD): Acesso por Páginas e Wear Leveling
Copie e cole:
```text
ssd_status
ssd_write /dados/planilha.csv 4
ssd_status
```
**Resultado esperado:**
* Visualização dos blocos físicos e das páginas (`[V] Válida`, `[I] Inválida`, `[L] Livre`).
* Relatório dos ciclos de apagamento (P/E) e cálculo do desvio de desgaste (Δ Max - Min).
* Diagnóstico de balanceamento de vida útil pelo algoritmo de Wear Leveling.

---

## 🖱️ 4. No Windows (Execução com 1 Clique)
Basta dar duplo clique no arquivo `testar.bat` presente na raiz do projeto. Ele executará os testes automatizados e a demonstração completa da Etapa 2 diretamente no prompt de comando.
