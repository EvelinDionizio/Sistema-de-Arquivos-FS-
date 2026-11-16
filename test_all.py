#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
BATERIA DE TESTES AUTOMATIZADOS (ETAPAS 1 E 2)
Valida todos os requisitos do enunciado do Prof. Douglas Veras e Silva.
"""

import sys
if sys.platform == 'win32':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
        sys.stderr.reconfigure(encoding='utf-8')
    except Exception:
        pass

from simulator import FileSystem, DiskScheduler, RAIDArray, SSDManager

print("=== INICIANDO BATERIA DE TESTES DO SIMULADOR (ETAPAS 1, 2 E 3) ===")

fs = FileSystem()

# ---------------------------------------------------------
# TESTE 1: Hierarquia e caminhos absolutos / relativos
# ---------------------------------------------------------
print("\n[TESTE 1] Hierarquia e caminhos:")
fs.mkdir("/sistema")
fs.mkdir("/sistema/logs")
fs.cd("/sistema/logs")
assert fs.pwd() == "/sistema/logs", f"Falha no PWD: {fs.pwd()}"

fs.create_file("app.log", 10 * 1024)
assert fs.resolve_node("/sistema/logs/app.log") is not None, "Falha ao criar app.log relativo"

fs.create_file("../doc.txt", 4 * 1024)
assert fs.resolve_node("/sistema/doc.txt") is not None, "Falha ao criar doc.txt relativo com .."

print("  -> Hierarquia e caminhos relativos: OK!")

# ---------------------------------------------------------
# TESTE 2: CRUD de Arquivos
# ---------------------------------------------------------
print("\n[TESTE 2] Operações CRUD:")
read_app = fs.read_file("/sistema/logs/app.log")
assert read_app['size'] == 10 * 1024
assert read_app['inode_block'] is not None

fs.update_file("/sistema/doc.txt", 8 * 1024)
read_doc = fs.read_file("/sistema/doc.txt")
assert read_doc['size'] == 8 * 1024

fs.delete("/sistema/doc.txt")
assert fs.resolve_node("/sistema/doc.txt") is None

print("  -> Create, Read, Update, Delete: OK!")

# ---------------------------------------------------------
# TESTE 3: Alocação Contígua e Fragmentação Externa
# ---------------------------------------------------------
print("\n[TESTE 3] Alocação Contígua e Fragmentação Externa:")
fs_contig = FileSystem(strategy='CONTIGUOUS')
fs_contig.create_file("/arqA.bin", 4 * 1024)
fs_contig.create_file("/arqB.bin", 8 * 1024)
fs_contig.create_file("/arqC.bin", 4 * 1024)

# Deleta arqB para criar buraco
fs_contig.delete("/arqB.bin")
ext_stats = fs_contig.disk.get_external_fragmentation_stats()
assert ext_stats['fragmented_free_blocks'] > 0, "Deveria haver fragmentação externa"

# Compacta
fs_contig.compact_disk()
ext_stats_after = fs_contig.disk.get_external_fragmentation_stats()
assert ext_stats_after['fragmented_free_blocks'] == 0, "Compactação deveria eliminar fragmentação externa"
print("  -> Alocação Contígua, Fragmentação Externa e Compactação: OK!")

# ---------------------------------------------------------
# TESTE 4: Escalonamento do Braço de Disco (Exemplo 2.1)
# ---------------------------------------------------------
print("\n[TESTE 4] Escalonamento do Braço de Disco (SSTF, SCAN, C-SCAN, FCFS):")
sched = DiskScheduler(initial_head=53)
tracks = [98, 183, 37, 122, 14]

# SSTF
sstf_res = sched.schedule(tracks, head=53, algo='SSTF')
assert sstf_res['total_movement'] == 208, f"Esperado 208 trilhas no SSTF, obteve {sstf_res['total_movement']}"
assert sstf_res['order'] == [53, 37, 14, 98, 122, 183], f"Ordem incorreta: {sstf_res['order']}"
print(f"  -> SSTF: {sstf_res['order']} com {sstf_res['total_movement']} trilhas: OK!")

# SCAN
scan_res = sched.schedule(tracks, head=53, algo='SCAN')
assert scan_res['total_movement'] > 0
print(f"  -> SCAN: {scan_res['order']} com {scan_res['total_movement']} trilhas: OK!")

# C-SCAN
cscan_res = sched.schedule(tracks, head=53, algo='C-SCAN')
assert cscan_res['total_movement'] > 0
print(f"  -> C-SCAN: {cscan_res['order']} com {cscan_res['total_movement']} trilhas: OK!")

# FCFS
fcfs_res = sched.schedule(tracks, head=53, algo='FCFS')
assert fcfs_res['total_movement'] == 469, f"Esperado 469 no FCFS, obteve {fcfs_res['total_movement']}"
print(f"  -> FCFS: {fcfs_res['order']} com {fcfs_res['total_movement']} trilhas: OK!")

# ---------------------------------------------------------
# TESTE 5: Redundância e Tolerância a Falhas via RAID 5 (Exemplo 2.2)
# ---------------------------------------------------------
print("\n[TESTE 5] Redundância e Tolerância a Falhas via RAID 5:")
raid5 = RAIDArray(level='RAID 5', num_disks=3, block_size=4096)
write_res = raid5.write_file("/dados/planilha.csv", 8 * 1024)
assert len(write_res['stripes']) == 1, "8KB em 3 discos (2 de dados) deve ter 1 faixa"

# Teste de falha forçada no Disco 2 e reconstrução via XOR
fail_lines = raid5.simulate_failure_and_recovery("/dados/planilha.csv", failed_disk_id=2)
status_line = [l for l in fail_lines if "Reconstrução [OK]" in l]
assert len(status_line) > 0, "Falha na reconstrução XOR do Bloco 02!"
print("  -> RAID 5 Gravação, Distribuição e Reconstrução via XOR: OK!")

# ---------------------------------------------------------
# TESTE 6: Gerenciamento de SSD e Wear Leveling
# ---------------------------------------------------------
print("\n[TESTE 6] Gerenciamento de SSD e Wear Leveling:")
ssd = SSDManager(num_blocks=8, pages_per_block=4, page_size=4096)
ssd.write_pages("/dados/teste.bin", 6)
assert ssd.total_writes == 6
erase_counts = [b.erase_count for b in ssd.blocks]
assert max(erase_counts) - min(erase_counts) <= 2, "Wear leveling deve balancear os ciclos de apagamento"
print("  -> Gerenciamento de Páginas Flash, FTL e Wear Leveling: OK!")

# ---------------------------------------------------------
# TESTE 7: Integração Completa com o Sistema de Arquivos (Requisito 1)
# ---------------------------------------------------------
print("\n[TESTE 7] Integração Completa (write_file gerando E/S, RAID e Escalonamento):")
out_full = fs.write_file(
    "/sistema/logs/app.log",
    content="Novo Registro",
    size_bytes=8 * 1024,
    pending_tracks=[98, 183, 37, 122, 14],
    test_failure=True
)
assert "ESCALONAMENTO DE DISCO: SSTF" in out_full
assert "DISTRIBUIÇÃO EM DISCO" in out_full
assert "Recuperação do Bloco 02 via operação XOR" in out_full
print("  -> Integração Sistema de Arquivos -> Camada de E/S -> RAID/Disco: OK!")

# ---------------------------------------------------------
# TESTE 8: Autenticação de Usuários, Senhas com Salt e Hashing SHA-256
# ---------------------------------------------------------
print("\n[TESTE 8] Autenticação de Usuários, Salt e Hashing SHA-256:")
fs3 = FileSystem()
fs3.init_stage3_sample_files()

# Login com sucesso
auth_root = fs3.login('root', 'root123')
assert fs3.current_user.username == 'root'
assert fs3.current_user.mode == 'MODO_KERNEL'

auth_carlos = fs3.login('carlos', 'senha123')
assert fs3.current_user.username == 'carlos'
assert fs3.current_user.mode == 'MODO_USUARIO'
assert fs3.current_user.group == 'devs'

# Login com senha incorreta
login_failed = False
try:
    fs3.login('carlos', 'senha_errada')
except PermissionError as e:
    login_failed = True
    assert "FALHA DE AUTENTICAÇÃO" in str(e)
assert login_failed, "Deveria ter lançado PermissionError para senha incorreta"

# Usuário inexistente
user_not_found = False
try:
    fs3.login('usuario_fantasma', '123')
except PermissionError:
    user_not_found = True
assert user_not_found, "Deveria ter lançado PermissionError para usuário inexistente"

# Verifica se os salts de diferentes usuários são distintos
carlos_u = fs3.user_manager.get_user('carlos')
maria_u = fs3.user_manager.get_user('maria')
assert carlos_u.salt != maria_u.salt, "Salts devem ser únicos e gerados aleatoriamente por usuário"
assert len(carlos_u.password_hash) == 64, "Hash SHA-256 deve ter 64 caracteres hexadecimais"
print("  -> Autenticação, Salt individual e Hash SHA-256: OK!")

# ---------------------------------------------------------
# TESTE 9: Privilégios e Modos de Execução (MODO_USUARIO vs MODO_KERNEL)
# ---------------------------------------------------------
print("\n[TESTE 9] Privilégios e Modos de Execução (MODO_USUARIO vs MODO_KERNEL):")
fs3.login('carlos', 'senha123')
assert fs3.current_user.mode == 'MODO_USUARIO'

# Tenta operação crítica de kernel enquanto em modo usuário
priv_blocked = False
try:
    fs3.compact_disk()
except PermissionError as e:
    priv_blocked = True
    assert "requer privilégios elevados" in str(e)
assert priv_blocked, "Operação de compactação de disco deveria ser bloqueada em MODO_USUARIO"

# Tenta tamper_block em modo usuário
tamper_blocked = False
try:
    fs3.tamper_block(1)
except PermissionError:
    tamper_blocked = True
assert tamper_blocked, "tamper_block deve exigir MODO_KERNEL"

# Retorna para MODO_KERNEL
fs3.logout()
assert fs3.current_user.username == 'root'
assert fs3.current_user.mode == 'MODO_KERNEL'
print("  -> Enforçamento de Privilégios MODO_USUARIO vs MODO_KERNEL: OK!")

# ---------------------------------------------------------
# TESTE 10: Controle de Acesso (ACL) e Permissões rwx (Exemplo 3.1)
# ---------------------------------------------------------
print("\n[TESTE 10] Controle de Acesso ao Sistema de Arquivos (Matriz/ACL):")
# /sistema/config.sys tem owner root, group admin, perm 750 (rwxr-x---)
cfg_node = fs3.resolve_node('/sistema/config.sys')
assert cfg_node.permissions_symbolic == 'rwxr-x---'
assert cfg_node.permissions_octal == '750'

# carlos (devs) tenta ler -> NEGADO (Exemplo 3.1)
fs3.login('carlos', 'senha123')
acl_denied = False
try:
    fs3.read_file('/sistema/config.sys')
except PermissionError as e:
    acl_denied = True
    err_str = str(e)
    assert "[SISTEMA DE SEGURANÇA - VERIFICAÇÃO DE ACL]" in err_str
    assert "Objeto      : /sistema/config.sys" in err_str
    assert "Proprietário: root (Grupo: admin)" in err_str
    assert "Permissões  : rwxr-x--- (750)" in err_str
    assert "Ação Pedida : LEITURA por 'carlos' (Grupo: devs)" in err_str
    assert "[NEGADO]: O usuário 'carlos' não possui permissão de leitura" in err_str
assert acl_denied, "Leitura de /sistema/config.sys por carlos deveria ter sido negada"

# Carlos tenta alterar permissão de arquivo de root -> NEGADO
chmod_denied = False
try:
    fs3.chmod('/sistema/config.sys', '777')
except PermissionError:
    chmod_denied = True
assert chmod_denied, "Apenas dono ou root pode fazer chmod"

# Root altera para 754 (rwxr-xr--) e carlos consegue ler
fs3.logout()
fs3.chmod('/sistema/config.sys', '754')
fs3.login('carlos', 'senha123')
res_read = fs3.read_file('/sistema/config.sys')
assert res_read['name'] == 'config.sys'
print("  -> Verificação de Matriz/ACL e bloqueio conforme Exemplo 3.1: OK!")

# ---------------------------------------------------------
# TESTE 11: Criptografia e Proteção de Dados em Repouso (Exemplo 3.2)
# ---------------------------------------------------------
print("\n[TESTE 11] Criptografia de Conteúdo em Repouso nos Blocos Físicos:")
# Carlos criptografa seu próprio arquivo
fs3.login('carlos', 'senha123')
enc_res = fs3.encrypt_file('/home/carlos/segredo.txt', 'MinhaChave123')
assert "criptografado com sucesso" in enc_res
assert 'Conteúdo gravado nos blocos físicos: "0xA52741B... (Encrypted Ciphertext)"' in enc_res

# Verifica que os blocos físicos agora armazenam bytes criptografados (não o texto puro)
sec_node = fs3.resolve_node('/home/carlos/segredo.txt')
assert sec_node.encrypted is True
target_block_id = sec_node.data_blocks[0]
raw_on_disk = fs3.disk.blocks[target_block_id].raw_data
assert "Segredo confidencial" not in raw_on_disk, "Texto puro não pode estar nos blocos físicos"
assert raw_on_disk.startswith("A52741B"), "Bloco deve conter o ciphertext em hexadecimal"

# Tenta descriptografar com chave errada -> NEGADO
wrong_key_denied = False
try:
    fs3.decrypt_file('/home/carlos/segredo.txt', 'ChaveIncorreta')
except PermissionError as e:
    wrong_key_denied = True
    assert "inválida" in str(e).lower()
assert wrong_key_denied, "Descriptografia com chave errada deve falhar"

# Descriptografa com chave certa -> Sucesso e restauração dos blocos
dec_res = fs3.decrypt_file('/home/carlos/segredo.txt', 'MinhaChave123')
assert "descriptografado com sucesso" in dec_res
assert "Segredo confidencial do Carlos - Dados do projeto." in fs3.disk.blocks[target_block_id].raw_data
print("  -> Criptografia AES/CTR nos blocos e proteção em repouso: OK!")

# ---------------------------------------------------------
# TESTE 12: Mecanismos de Integridade e Anti-Vírus Simulado (Exemplo 3.2)
# ---------------------------------------------------------
print("\n[TESTE 12] Mecanismos de Integridade e Anti-Vírus Simulado:")
fs3.logout()  # root

# Re-criptografa segredo.txt
fs3.encrypt_file('/home/carlos/segredo.txt', 'MinhaChave123')

# Adulteração forçada de bloco em baixo nível em /sistema/logs/app.log
app_log = fs3.resolve_node('/sistema/logs/app.log')
b_target = app_log.data_blocks[0]
fs3.tamper_block(b_target, "MODIFICACAO_NAO_AUTORIZADA_NO_BLOCO_FISICO")

# Executa varredura do antivírus
scan_report = fs3.antivirus_scan('/')
assert "[MÓDULO DE SEGURANÇA - VARREDURA DE INTEGRIDADE]" in scan_report
assert "/home/carlos/segredo.txt : [OK - Criptografado e Íntegro]" in scan_report
assert "/sistema/logs/app.log    : [ALERTA] Hash do bloco difere do registro oficial!" in scan_report
assert "Resultado: Possível modificação direta não autorizada no bloco do disco." in scan_report

# Injeta assinatura maliciosa e testa detecção de vírus
fs3.infect_file('/sistema/logs/app.log', 'TROJAN_PAYLOAD')
scan_virus = fs3.antivirus_scan('/sistema/logs/app.log')
assert "[AMEAÇA DETECTADA] Assinatura maliciosa 'TROJAN_PAYLOAD'" in scan_virus
print("  -> Detecção de alteração física de bloco (hash mismatch) e vírus: OK!")

# ---------------------------------------------------------
# TESTE 13: Auditoria de Eventos e Logs de Segurança
# ---------------------------------------------------------
print("\n[TESTE 13] Auditoria de Eventos e Logs de Segurança:")
audit_report = fs3.get_audit_log_string()
assert "[LOGS DE AUDITORIA DE SEGURANÇA DO SISTEMA]" in audit_report
assert "[LOGIN SUCESSO]" in audit_report
assert "[FALHA ACL]" in audit_report
assert "[CRIPTOGRAFIA]" in audit_report
assert "[ANTIVIRUS]" in audit_report or "[INTEGRIDADE]" in audit_report
print("  -> Trilha de Auditoria e Logs de Segurança: OK!")

print("\n=== TODOS OS 13 TESTES PASSARAM COM 100% DE SUCESSO! ===")
