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

print("=== INICIANDO BATERIA DE TESTES DO SIMULADOR (ETAPAS 1, 2, 3, 4 E 5) ===")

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

# ---------------------------------------------------------
# TESTE 14: Modelo de Alocação Híbrida - Área Reservada Contígua (Exemplo 4.1)
# ---------------------------------------------------------
print("\n[TESTE 14] Modelo de Alocação Híbrida - Área Reservada Contígua:")
fs4 = FileSystem()
fs4.init_stage4_sample_environment()

out_kd = fs4.create_process("Kernel_DiskDriver", 512 * 1024, "critical")
assert "[1.0 MB até 1.5 MB] (512 KB)" in out_kd

out_net = fs4.create_process("Kernel_NetDriver", 1024 * 1024, "critical")
assert "[1.5 MB até 2.5 MB] (1024 KB)" in out_net

out_crypto = fs4.create_process("Kernel_CryptoEngine", 512 * 1024, "critical")
assert "[2.5 MB até 3.0 MB] (512 KB)" in out_crypto

out_term = fs4.terminate_process("Kernel_NetDriver")
assert "Processo 'Kernel_NetDriver' finalizado" in out_term
assert "Área de 1024 KB no intervalo [1.5 MB a 2.5 MB] liberada" in out_term
print("  -> Alocação e liberação contígua na Área Reservada: OK!")

# ---------------------------------------------------------
# TESTE 15: Diagnóstico de Fragmentação Externa e Compactação (Exemplo 4.1)
# ---------------------------------------------------------
print("\n[TESTE 15] Diagnóstico de Fragmentação Externa e Compactação:")
status_res = fs4.memory_status("--reserved")
assert "FRAGMENTO LIVRE 1" in status_res
assert "FRAGMENTO LIVRE 2" in status_res
assert "Total de Memória Livre na Área Reservada : 2048 KB (2.0 MB)" in status_res
assert "Maior Bloco Contíguo Disponível          : 1024 KB (1.0 MB)" in status_res
assert "Fragmentação Externa Detectada           : SIM (2 fragmentos não contíguos)" in status_res
assert "Status: Uma requisição contígua de 1536 KB falhará por ausência de bloco único." in status_res

# Verifica que alocação de 1536 KB contígua falha devido a fragmentação externa
failed_ext = False
try:
    fs4.create_process("Kernel_BigDriver", 1536 * 1024, "critical")
except MemoryError as me:
    failed_ext = True
    assert "Fragmentação Externa" in str(me)
assert failed_ext, "Deveria falhar por fragmentação externa"

# Executa compactação
compact_res = fs4.memory_compact("--reserved")
assert "[EXECUTANDO COMPACTAÇÃO DA ÁREA RESERVADA DA RAM]" in compact_res
assert "Mapeamento de 'Kernel_CryptoEngine': [2.5 MB a 3.0 MB] -> Ajustado para: [1.5 MB a 2.0 MB]" in compact_res
assert "[2.0 MB - 4.0 MB] : Bloco Livre Contíguo (2048 KB) [LIVRE]" in compact_res
assert "Resultado: Fragmentação externa eliminada. Maior bloco contíguo: 2048 KB." in compact_res
print("  -> Diagnóstico de Fragmentação Externa e Compactação: OK!")

# ---------------------------------------------------------
# TESTE 16: Memória Virtual Paginada e Fragmentação Interna (Exemplo 4.2)
# ---------------------------------------------------------
print("\n[TESTE 16] Memória Virtual Paginada e Fragmentação Interna:")
out_nav = fs4.create_process("App_Navegador", 10 * 1024, "normal")
assert "Tamanho do Processo : 10 KB (10240 Bytes)" in out_nav
assert "Tamanho da Página   : 4 KB (4096 Bytes)" in out_nav
assert "Cálculo de Páginas  : 10 KB / 4 KB = 2.5 -> Requer 3 Páginas Lógicas (Páginas 0, 1 e 2)." in out_nav
assert "Página Lógica 0 : 4096 Bytes ocupados (100%)" in out_nav
assert "Página Lógica 1 : 4096 Bytes ocupados (100%)" in out_nav
assert "Página Lógica 2 : 2048 Bytes ocupados (50% de uso)" in out_nav
assert "Fragmentação Interna Total: 2048 Bytes de desperdício na Página Lógica 2." in out_nav
assert "Status: Tabela de Páginas gerada sem alocar molduras na RAM (Alocação por demanda)." in out_nav
print("  -> Cálculo de páginas e fragmentação interna: OK!")

# ---------------------------------------------------------
# TESTE 17: Tradução de Endereços Lógicos -> Físicos (Exemplo 4.2)
# ---------------------------------------------------------
print("\n[TESTE 17] Tradução de Endereços Lógicos -> Físicos:")
# Mapeia Moldura 12 para Página 1
p_nav = fs4.memory_manager.processes["App_Navegador"]
p_nav.pages[1].present = True
p_nav.pages[1].frame_id = 12
f12 = fs4.memory_manager.frames[12]
f12.is_free = False
f12.owner_pid = p_nav.pid
f12.owner_name = p_nav.name
f12.logical_page = 1
f12.last_accessed_ms = 5

trans_hit = fs4.translate_address("App_Navegador", 1)
assert "Solicitação: Página Lógica 1 -> Mapeada na Moldura Física 12 (RAM Dinâmica) [HIT]" in trans_hit

trans_fault = fs4.translate_address("App_Navegador", 2)
assert "Solicitação: Página Lógica 2 -> NÃO ESTÁ NA RAM! [PAGE FAULT]" in trans_fault
print("  -> Tradução de endereço com detecção de HIT e PAGE FAULT: OK!")

# ---------------------------------------------------------
# TESTE 18: Execução de Instrução, Page Fault, Swap e Substituição LRU (Exemplo 4.2)
# ---------------------------------------------------------
print("\n[TESTE 18] Execução de Instrução, Page Fault e Substituição LRU:")
# Configura Moldura 88 com PID 102 Página 0 (45ms de idade - LRU)
f88 = fs4.memory_manager.frames[88]
f88.is_free = False
f88.owner_pid = 102
f88.owner_name = "App_Anterior"
f88.logical_page = 0
f88.last_accessed_ms = 45

fs4.memory_manager.active_frame_ids = [12, 88]

exec_res = fs4.execute_step("App_Navegador", "LOAD_DATA Página 2")
assert "App_Navegador requisita acesso à Página Lógica 2..." in exec_res
assert "Consulta Tabela de Páginas -> Página Lógica 2 NÃO ESTÁ NA RAM!" in exec_res
assert "[PAGE FAULT DETECTADO]: Página Lógica 2 ausente na RAM!" in exec_res
assert "Memória RAM cheia. Executando Substituição de Página (Algoritmo LRU):" in exec_res
assert "- Analisando histórico de acesso: Página Lógica 0 do PID 102 não é usada há 45ms (Mais antiga)." in exec_res
assert "- Removendo Página Lógica 0 do PID 102 da RAM -> Salvando no Swap (Disco)." in exec_res
assert "- Carregando Página Lógica 2 do App_Navegador na Moldura Física 88 (RAM Dinâmica)." in exec_res
assert "- Tabela de Páginas atualizada: Página Lógica 2 ---> Moldura Física 88." in exec_res

# Verifica integridade pós-substituição
assert p_nav.pages[2].present is True
assert p_nav.pages[2].frame_id == 88
assert f88.owner_name == "App_Navegador"
assert f88.logical_page == 2
print("  -> Execução, Page Fault, Evicção LRU e carregamento em moldura: OK!")

# ---------------------------------------------------------
# ETAPA 5: GERENCIAMENTO DE PROCESSOS E CONCORRÊNCIA
# ---------------------------------------------------------
fs5 = FileSystem()
fs5.init_stage5_sample_environment()

# ---------------------------------------------------------
# TESTE 19: Criação de Processos com Perfil de I/O (Syscalls Embutidas - Exemplo 5.1)
# ---------------------------------------------------------
print("\n[TESTE 19] Criação de Processos com Perfil de I/O (Syscalls Agendadas):")
p1_out = fs5.create_process("App_Web", burst_ms=8, priority=1, syscall_spec="read_disk at 3ms (duration: 4ms)")
assert "[CRIAÇÃO DE PROCESSO] PID: 101 | Nome: App_Web | Prioridade: 1 (Alta)" in p1_out
assert "Alocação     : Memória Virtual Paginada (Tabela de Páginas criada)" in p1_out
assert "Syscall/I/O  : Agendada para t=3ms (Duração do Bloqueio: 4ms)" in p1_out
assert "Estado Inicial: PRONTO" in p1_out

p2_out = fs5.create_process("App_Render", burst_ms=5, priority=2, syscall_spec="random")
assert "[CRIAÇÃO DE PROCESSO] PID: 102 | Nome: App_Render | Prioridade: 2 (Baixa)" in p2_out
assert "Syscall/I/O  : Evento Aleatório Habilitado" in p2_out
assert "Estado Inicial: PRONTO" in p2_out

proc101 = fs5.memory_manager.processes["App_Web"]
assert proc101.pid == 101
assert proc101.priority == 1
assert proc101.burst_ms == 8
assert proc101.syscall_at_ms == 3
assert proc101.syscall_duration_ms == 4
assert proc101.state == 'PRONTO'

proc102 = fs5.memory_manager.processes["App_Render"]
assert proc102.pid == 102
assert proc102.priority == 2
assert proc102.burst_ms == 5
assert proc102.syscall_at_ms == 'random'
assert proc102.state == 'PRONTO'
print("  -> Criação com perfil de I/O, prioridade e tabela de páginas: OK!")

# ---------------------------------------------------------
# TESTE 20: Simulação de Referências a Páginas e Resumo da RAM (Exemplo 5.2)
# ---------------------------------------------------------
print("\n[TESTE 20] Simulação de Referências a Páginas e Atualização da RAM:")
sim_out = fs5.run_simulation("App_Web", 3)
assert "--- STEP 1 (t=1ms) | Executando PID 101 ---" in sim_out
assert "CPU acessa: Página Lógica 02 -> [RAM: Moldura 05 - HIT] | Histórico LRU: Pág 02 atualizada (t=1ms)" in sim_out
assert "--- STEP 2 (t=2ms) | Executando PID 101 ---" in sim_out
assert "CPU acessa: Página Lógica 07 -> [RAM: Moldura 12 - HIT] | Histórico LRU: Pág 07 atualizada (t=2ms)" in sim_out
assert "--- STEP 3 (t=3ms) | Executando PID 101 ---" in sim_out
assert "CPU acessa: Página Lógica 04 -> [PAGE FAULT!]" in sim_out
assert "Substituição LRU: Página Lógica 01 do PID 102 (não usada há 30ms) removida para o Swap." in sim_out
assert "Página Lógica 04 alocada na Moldura 08." in sim_out
assert "[RESUMO DA GERÊNCIA DE MEMÓRIA (RAM DINÂMICA)]" in sim_out
assert "Moldura 05" in sim_out and "PID 101 / P2" in sim_out and "HIT" in sim_out
assert "Moldura 12" in sim_out and "PID 101 / P7" in sim_out and "HIT" in sim_out
assert "Moldura 08" in sim_out and "PID 101 / P4" in sim_out and "PAGE FAULT (NEW)" in sim_out
print("  -> Acessos a páginas, identificação de Page Fault e tabela LRU da RAM: OK!")

# ---------------------------------------------------------
# TESTE 21: Bloqueio por Syscall Embutida e Mutex Concorrente (Exemplo 5.3)
# ---------------------------------------------------------
print("\n[TESTE 21] Bloqueio por Syscall Embutida e Mutex Concorrente:")
conc_out = fs5.simulate_concurrency()
assert "[SYSCALL DETECTADA]: PID 101 atingiu a instrução de leitura de disco agendada para t=3ms!" in conc_out
assert "Mudança de Estado: EXECUTANDO -> BLOQUEADO (E/S de Disco)." in conc_out
assert "Tempo de Retorno Previsto do Bloqueio: 4ms (Desbloqueio em t=7ms)." in conc_out
assert "[CONCORRÊNCIA DE THREADS EM PID 102]" in conc_out
assert "Thread T1 (PID 102) tenta acessar Região Crítica ('Buffer_Video')." in conc_out
assert "Mutex [LIVRE] -> T1 adquire o Mutex [BLOQUEADO]." in conc_out
assert "Thread T2 (PID 102) tenta acessar Região Crítica ('Buffer_Video')." in conc_out
assert "Mutex [BLOQUEADO por T1]!" in conc_out
assert "Mudança de Estado de T2: EXECUTANDO -> BLOQUEADO (Aguardando Mutex)." in conc_out

assert proc101.state == 'BLOQUEADO'
assert proc101.blocked_reason == 'E/S de Disco'
assert "Buffer_Video" in fs5.memory_manager.mutexes
mutex_bv = fs5.memory_manager.mutexes["Buffer_Video"]
assert mutex_bv.locked is True
assert mutex_bv.owner_thread.name == 'T1'
print("  -> Transições para BLOQUEADO por Syscall e Exclusão Mútua com Mutex: OK!")

# ---------------------------------------------------------
# TESTE 22: Escalonamento Combinado (Prioridades + Round-Robin - Exemplo 5.4)
# ---------------------------------------------------------
print("\n[TESTE 22] Escalonamento Combinado (Prioridade + Round-Robin):")
sched_out = fs5.schedule("Priority_RR", 2)
assert "Fila de Pronto Inicial:" in sched_out
assert "- Prioridade 1 (Alta) : [PID 101 (Burst 8ms), PID 103 (Burst 4ms)]" in sched_out
assert "- Prioridade 2 (Baixa): [PID 102 (Burst 5ms)]" in sched_out
assert "--- LINHA DO TEMPO DA CPU ---" in sched_out
assert "[0ms - 2ms] Executando PID 101 | Quantum 2ms expirou -> Volta p/ Fila P1" in sched_out
assert "[2ms - 4ms] Executando PID 103 | Quantum 2ms expirou -> Volta p/ Fila P1" in sched_out
assert "[4ms - 7ms] Executando PID 101 | Dispara Syscall -> Estado BLOQUEADO (até t=8ms)" in sched_out
assert "[7ms - 9ms] Executando PID 103 | PID 103 CONCLUÍDO!" in sched_out
assert "[8ms]       Evento E/S: PID 101 encerra leitura -> Estado BLOQUEADO -> PRONTO" in sched_out
assert "[9ms -11ms] Executando PID 101 | PID 101 CONCLUÍDO! (Fila P1 VAZIA)" in sched_out
assert "[11ms-13ms] Executando PID 102 | Quantum 2ms expirou -> Volta p/ Fila P2" in sched_out
assert "[13ms-16ms] Executando PID 102 | PID 102 CONCLUÍDO!" in sched_out
print("  -> Fila multinível por prioridade, preempção por quantum e desbloqueio E/S: OK!")

# ---------------------------------------------------------
# TESTE 23: Métricas do Sistema (WT, TAT, Trocas de Contexto, Utilização)
# ---------------------------------------------------------
print("\n[TESTE 23] Métricas Finais do Escalonador:")
assert "================ METRICAS FINAIS DO ESCALONADOR ================" in sched_out
assert "| PID 101  |     1      |      0 ms     |        3 ms       |        11 ms        |" in sched_out
assert "| PID 103  |     1      |      0 ms     |        5 ms       |         9 ms        |" in sched_out
assert "| PID 102  |     2      |      0 ms     |       11 ms       |        16 ms        |" in sched_out
assert "* Tempo Médio de Espera (AWT)  : 6.33 ms" in sched_out
assert "* Tempo Médio de Retorno (ATT) : 12.00 ms" in sched_out
assert "* Trocas de Contexto Totais    : 6 trocas" in sched_out
assert "* Utilização Global da CPU     : 100%" in sched_out
print("  -> Cálculo de WT, TAT, AWT (6.33ms), ATT (12.00ms) e Trocas de Contexto: OK!")

print("\n=== TODOS OS 23 TESTES PASSARAM COM 100% DE SUCESSO! ===")
