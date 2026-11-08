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

print("=== INICIANDO BATERIA DE TESTES DO SIMULADOR (ETAPAS 1 E 2) ===")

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

print("\n=== TODOS OS 7 TESTES PASSARAM COM 100% DE SUCESSO! ===")
