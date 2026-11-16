# 📋 Guia de Testes do Simulador (Etapas 1, 2 e 3)

Este guia orienta a validação de todos os requisitos exigidos pelo Prof. Douglas Veras e Silva para as **Etapas 1, 2 e 3** da disciplina de Sistemas Operacionais.

---

## ⚡ 1. Teste Rápido (Demonstração Automática)

### Demonstração dos Requisitos da ETAPA 3 (Segurança, ACL, Criptografia e Antivírus):
```bash
# Com Python 3:
python simulator.py demo3

# Ou com Node.js:
node simulator.js demo3
```

### Demonstração dos Requisitos da ETAPA 2 (E/S, Escalonamento SSTF, RAID 5 e SSD):
```bash
# Com Python 3:
python simulator.py demo2

# Ou com Node.js:
node simulator.js demo2
```

### Demonstração Completa (Etapas 1, 2 e 3):
```bash
# Com Python 3:
python simulator.py demo

# Ou com Node.js:
node simulator.js demo
```

---

## 🧪 2. Bateria de Testes Automatizados (Asserts de 100%)

Executa a validação de 13 suítes completas de testes unitários e de integração (Etapas 1, 2 e 3):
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

### Teste do Requisito 1, 2 e 3 da Etapa 3: Autenticação e Matriz/ACL (Exemplo 3.1)
1. Conecte-se como o usuário `carlos`:
```text
login --user carlos
```
*Senha padrão: `senha123`*

2. Verifique sua identidade e modo de operação:
```text
whoami
```
*Saída: `Usuário: 'carlos' | Grupo: 'devs' | Modo: MODO_USUARIO`*

3. Tente ler o arquivo restrito do sistema operacional:
```text
read_file /sistema/config.sys
```
*Saída esperada (Bloqueio estrito com relatório da ACL):*
```text
[SISTEMA DE SEGURANÇA - VERIFICAÇÃO DE ACL]
Objeto      : /sistema/config.sys
Proprietário: root (Grupo: admin)
Permissões  : rwxr-x--- (750)
Ação Pedida : LEITURA por 'carlos' (Grupo: devs)

[NEGADO]: O usuário 'carlos' não possui permissão de leitura no objeto '/sistema/config.sys'.
Tentativa não autorizada registrada nos logs do sistema.
```

4. Tente executar uma operação crítica de kernel enquanto em `MODO_USUARIO`:
```text
compact
```
*Saída esperada:*
```text
[NEGADO]: Operação crítica 'compact_disk' requer privilégios elevados (Modo Kernel / Superusuário/Root).
Tentativa não autorizada registrada nos logs do sistema.
```

---

### Teste do Requisito 4 e 5 da Etapa 3: Criptografia e Anti-Vírus Simulado (Exemplo 3.2)
1. Criptografe um arquivo confidencial:
```text
encrypt_file /home/carlos/segredo.txt --key "MinhaChave123"
```
*Saída esperada:*
```text
Arquivo '/home/carlos/segredo.txt' criptografado com sucesso.
Conteúdo gravado nos blocos físicos: "0xA52741B... (Encrypted Ciphertext)"
```

2. Execute a varredura do antivírus no sistema:
```text
antivirus_scan /
```
*Saída esperada:*
```text
[MÓDULO DE SEGURANÇA - VARREDURA DE INTEGRIDADE]
Analisando 3 arquivos em busca de assinaturas maliciosas e hashes corrompidos...
- /sistema/config.sys      : [OK - Íntegro]
- /sistema/logs/app.log    : [ALERTA] Hash do bloco difere do registro oficial!
Resultado: Possível modificação direta não autorizada no bloco do disco.
- /home/carlos/segredo.txt : [OK - Criptografado e Íntegro]
```

3. Descriptografe o arquivo e verifique a restauração íntegra:
```text
decrypt_file /home/carlos/segredo.txt --key "MinhaChave123"
```

4. Consulte a trilha de auditoria e eventos registrados:
```text
audit_log
```

---

### Teste dos Requisitos da Etapa 2: Escalonamento de Disco e RAID 5
1. Escalonamento SSTF integrado:
```text
write_file /sistema/logs/app.log "Novo Registro" [E/S] Requisições de leitura/escrita pendentes nas trilhas: [98, 183, 37, 122, 14]
```
2. Gravação e tolerância a falhas via RAID 5 com XOR:
```text
write_file /dados/planilha.csv --size 8KB
```
3. Gerenciamento e Wear Leveling de SSD:
```text
ssd_status
ssd_write /dados/planilha.csv 4
ssd_status
```
