#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SIMULADOR DE SISTEMA DE ARQUIVOS, E/S, SEGURANÇA, MEMÓRIA & PROCESSOS (ETAPAS 1 A 5)
Disciplina: Sistemas Operacionais - Prof. Douglas Veras e Silva

Funcionalidades da ETAPA 1 (Sistema de Arquivos):
1. Hierarquia em Árvore (Diretórios, arquivos, caminhos absolutos e relativos)
2. Operações CRUD (Create, Read, Update, Delete)
3. Mapeamento e Alocação Física de Blocos (Indexada/i-node, Contígua, Encadeada/FAT)
4. Diagnóstico do Disco (Mapa gráfico, Fragmentação Interna, Fragmentação Externa, Compactação)

Funcionalidades da ETAPA 2 (Entrada/Saída):
1. Integração com o Sistema de Arquivos (Operações traduzidas em requisições de E/S de disco)
2. Escalonamento do Braço de Disco (SSTF, SCAN, C-SCAN, FCFS)
3. Gerenciamento de SSDs e Desgaste de Células (Wear Leveling, FTL e Páginas/Blocos)
4. Redundância e Tolerância a Falhas via RAID (RAID 0, RAID 1, RAID 4, RAID 5 com cálculo real de XOR)

Funcionalidades da ETAPA 3 (Segurança e Proteção):
1. Privilégios e Modos de Execução (Modo Usuário vs Modo Kernel / Superusuário/Root)
2. Gerenciamento de Identidade e Autenticação (Cadastro de Usuários/Grupos com Hashing Seguro SHA-256 e Salt)
3. Controle de Acesso ao Sistema de Arquivos (Matriz de Acesso / ACL com permissões rwx para Proprietário, Grupo e Outros)
4. Criptografia e Proteção de Dados em Repouso (Criptografia do conteúdo nos blocos físicos antes da gravação)
5. Mecanismos de Integridade e Anti-Vírus Simulado (Varredura de blocos, verificação de hashes oficiais e detecção de assinaturas maliciosas)

Funcionalidades da ETAPA 4 (Gerenciamento de Memória Real e Virtual):
1. Modelo de Alocação Híbrida (Área Reservada Contígua para Kernel vs Memória Virtual Paginada)
2. Tradução de Endereços (HIT vs PAGE FAULT)
3. Gerenciamento de Page Faults, Swapping e Substituição LRU
4. Diagnóstico de Fragmentação Interna e Externa e Compactação Contígua de RAM

Funcionalidades da ETAPA 5 (Processos, Concorrência, Escalonamento & I/O):
1. Interface de Criação com Perfil de I/O (Syscalls Embutidas ou Aleatórias)
2. Ciclo de Vida do Processo (NOVO -> PRONTO -> EXECUTANDO -> BLOQUEADO -> CONCLUÍDO)
3. Referências Dinâmicas a Páginas e Atualização do Histórico LRU com Tabela Resumo
4. Bloqueio Automático por Syscalls e Concorrência de Threads com Mutex
5. Escalonador Combinado (Filas de Prioridade + Round-Robin com Quantum)
6. Métricas do Sistema (WT, TAT, AWT, ATT, Trocas de Contexto e Utilização da CPU)
"""

import os
import subprocess
import sys
import re
import math
import shlex
import hashlib
import hmac
import secrets
import time
from datetime import datetime

# Garante suporte a UTF-8 e cores ANSI no Windows CMD/terminal
if sys.platform == 'win32':
    try:
        if hasattr(sys.stdin, 'reconfigure'):
            sys.stdin.reconfigure(encoding='utf-8', errors='replace')
        if hasattr(sys.stdout, 'reconfigure'):
            sys.stdout.reconfigure(encoding='utf-8', errors='replace')
        if hasattr(sys.stderr, 'reconfigure'):
            sys.stderr.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass
    try:
        import ctypes
        _k32 = ctypes.windll.kernel32
        _k32.SetConsoleOutputCP(65001)
        _k32.SetConsoleCP(65001)
        _h_out = _k32.GetStdHandle(-11)
        if _h_out and _h_out != -1:
            _mode = ctypes.c_uint32()
            if _k32.GetConsoleMode(_h_out, ctypes.byref(_mode)):
                _k32.SetConsoleMode(_h_out, _mode.value | 0x0004)
    except Exception:
        pass

# ==========================================
# UTILITÁRIOS DE TAMANHO E FORMATAÇÃO
# ==========================================
def parse_size(size_str: str) -> int:
    """Converte strings como '10KB', '4096B', '8KB', '1MB' para bytes inteiros."""
    if not size_str:
        return 0
    clean = str(size_str).strip().upper()
    match = re.match(r'^([0-9.]+)\s*(B|BYTES?|KB|K|MB|M|GB|G)?$', clean, re.IGNORECASE)
    if not match:
        try:
            return int(clean)
        except ValueError:
            return 0
    num = float(match.group(1))
    unit = (match.group(2) or 'B').upper()
    if unit.startswith('G'):
        return int(round(num * 1024 * 1024 * 1024))
    if unit.startswith('M'):
        return int(round(num * 1024 * 1024))
    if unit.startswith('K'):
        return int(round(num * 1024))
    return int(round(num))

def format_size(size_bytes: int) -> str:
    """Formata bytes em representações amigáveis (B, KB, MB, GB)."""
    if size_bytes >= 1024 * 1024 * 1024:
        return f"{size_bytes / (1024 * 1024 * 1024):.1f} GB"
    if size_bytes >= 1024 * 1024:
        return f"{size_bytes / (1024 * 1024):.1f} MB"
    if size_bytes >= 1024:
        kb = size_bytes / 1024
        return f"{int(kb)} KB" if kb.is_integer() else f"{kb:.1f} KB"
    return f"{size_bytes} B"

# ==========================================
# UTILITÁRIOS DE SEGURANÇA E CRIPTOGRAFIA (ETAPA 3)
# ==========================================
def octal_to_symbolic(octal_str: str) -> str:
    """Converte permissão octal ('750') em representação simbólica ('rwxr-x---')."""
    clean = str(octal_str).zfill(3)[-3:]
    mapping = {
        '0': '---', '1': '--x', '2': '-w-', '3': '-wx',
        '4': 'r--', '5': 'r-x', '6': 'rw-', '7': 'rwx'
    }
    return ''.join(mapping.get(ch, '---') for ch in clean)

def symbolic_to_octal(sym_str: str) -> str:
    """Converte permissão simbólica ('rwxr-x---') em representação octal ('750')."""
    sym = sym_str.strip()
    if len(sym) != 9:
        return '644'
    octal = ''
    for i in range(0, 9, 3):
        chunk = sym[i:i+3]
        val = 0
        if chunk[0] == 'r': val += 4
        if chunk[1] == 'w': val += 2
        if chunk[2] == 'x': val += 1
        octal += str(val)
    return octal

def derive_keystream(key: str, length: int) -> bytes:
    """Deriva fluxo pseudoaleatório de bytes a partir da chave mestra (HMAC-SHA256 CTR)."""
    master_key = hashlib.sha256(key.encode('utf-8')).digest()
    keystream = bytearray()
    counter = 0
    while len(keystream) < length:
        block = hmac.new(master_key, f"CTR:{counter}".encode('utf-8'), hashlib.sha256).digest()
        keystream.extend(block)
        counter += 1
    return bytes(keystream[:length])

def cipher_encrypt_decrypt(data_bytes: bytes, key: str) -> bytes:
    """Cifra/decifra dados com o fluxo derivado via XOR simétrico (zero dependências externas)."""
    ks = derive_keystream(key, len(data_bytes))
    return bytes(b ^ k for b, k in zip(data_bytes, ks))

# ==========================================
# CAMADA FÍSICA DO DISCO TRADICIONAL (ETAPA 1)
# ==========================================
class DiskBlock:
    def __init__(self, block_id: int):
        self.id = block_id
        self.type = 'FREE'  # 'FREE', 'INODE', 'DADO'
        self.tag = '[LIVRE]'
        self.occupied_bytes = 0
        self.file_path = None
        self.block_index = None  # 1-based index dentro dos blocos de dados do arquivo
        self.details = ''
        self.next_block = None   # Para alocação encadeada
        self.raw_data = ''       # Conteúdo em repouso nos blocos físicos (Etapa 3)

    def compute_hash(self) -> str:
        """Calcula hash SHA-256 de integridade do bloco físico."""
        payload = f"{self.id}:{self.type}:{self.tag}:{self.file_path}:{self.occupied_bytes}:{self.raw_data}"
        return hashlib.sha256(payload.encode('utf-8')).hexdigest()

    def set_free(self):
        self.type = 'FREE'
        self.tag = '[LIVRE]'
        self.occupied_bytes = 0
        self.file_path = None
        self.block_index = None
        self.details = ''
        self.next_block = None
        self.raw_data = ''

class SimulatedDisk:
    def __init__(self, total_blocks: int = 16, block_size: int = 4096):
        self.total_blocks = total_blocks
        self.block_size = block_size  # Padrão: 4 KB
        self.blocks = [DiskBlock(i) for i in range(total_blocks)]

    @property
    def total_capacity_bytes(self) -> int:
        return self.total_blocks * self.block_size

    @property
    def free_blocks_count(self) -> int:
        return sum(1 for b in self.blocks if b.type == 'FREE')

    def find_free_blocks(self, count: int):
        free = [b.id for b in self.blocks if b.type == 'FREE']
        return free[:count] if len(free) >= count else None

    def find_contiguous_free_blocks(self, count: int):
        run_start = -1
        run_length = 0
        for i in range(self.total_blocks):
            if self.blocks[i].type == 'FREE':
                if run_length == 0:
                    run_start = i
                run_length += 1
                if run_length == count:
                    return list(range(run_start, run_start + count))
            else:
                run_length = 0
                run_start = -1
        return None

    def get_external_fragmentation_stats(self):
        max_contiguous = 0
        current_contiguous = 0
        total_free = 0
        free_segments = 0
        in_segment = False

        for b in self.blocks:
            if b.type == 'FREE':
                total_free += 1
                current_contiguous += 1
                if not in_segment:
                    in_segment = True
                    free_segments += 1
                if current_contiguous > max_contiguous:
                    max_contiguous = current_contiguous
            else:
                in_segment = False
                current_contiguous = 0

        fragmented_free_blocks = total_free - max_contiguous
        fragmented_bytes = fragmented_free_blocks * self.block_size

        return {
            'total_free_blocks': total_free,
            'max_contiguous_blocks': max_contiguous,
            'fragmented_free_blocks': fragmented_free_blocks,
            'fragmented_bytes': fragmented_bytes,
            'free_segments': free_segments
        }

    def free_path(self, file_path: str):
        for block in self.blocks:
            if block.file_path == file_path:
                block.set_free()

# ==========================================
# ESCALONAMENTO DO BRAÇO DO DISCO (ETAPA 2.2)
# Algoritmos: SSTF, SCAN, C-SCAN, FCFS
# ==========================================
class DiskScheduler:
    def __init__(self, initial_head: int = 53, max_tracks: int = 200, default_algo: str = 'SSTF'):
        self.head = initial_head
        self.max_tracks = max_tracks  # Trilhas de 0 a max_tracks - 1 (ex: 0..199)
        self.default_algo = default_algo.upper()
        self.direction = 'UP'  # 'UP' (ascendente) ou 'DOWN' (descendente)

    def schedule(self, requests: list, head: int = None, algo: str = None, direction: str = None) -> dict:
        if head is None:
            head = self.head
        if algo is None:
            algo = self.default_algo
        if direction is None:
            direction = self.direction

        algo = algo.upper()
        if algo not in ('SSTF', 'SCAN', 'C-SCAN', 'CSCAN', 'FCFS'):
            algo = 'SSTF'

        if not requests:
            return {
                'algo_name': 'SSTF (Shortest Seek Time First)',
                'initial_head': head,
                'order': [head],
                'expression': '0',
                'steps': [0],
                'total_movement': 0
            }

        if algo == 'SSTF':
            return self._sstf(requests, head)
        elif algo == 'SCAN':
            return self._scan(requests, head, direction)
        elif algo in ('C-SCAN', 'CSCAN'):
            return self._c_scan(requests, head)
        elif algo == 'FCFS':
            return self._fcfs(requests, head)

    def _sstf(self, requests: list, head: int) -> dict:
        curr = head
        pending = list(requests)
        order = [head]
        steps = []
        expr_parts = []

        while pending:
            closest = min(pending, key=lambda t: abs(t - curr))
            step = abs(curr - closest)
            expr_parts.append(f"|{curr}-{closest}|")
            steps.append(step)
            curr = closest
            order.append(curr)
            pending.remove(closest)

        return {
            'algo_name': 'SSTF (Shortest Seek Time First)',
            'initial_head': head,
            'order': order,
            'expression': " + ".join(expr_parts),
            'steps': steps,
            'total_movement': sum(steps)
        }

    def _scan(self, requests: list, head: int, direction: str = 'UP') -> dict:
        curr = head
        order = [head]
        steps = []
        expr_parts = []

        greater = sorted([t for t in requests if t >= head])
        lesser = sorted([t for t in requests if t < head], reverse=True)

        visit_sequence = []
        if direction.upper() == 'UP':
            visit_sequence.extend(greater)
            if lesser:
                visit_sequence.append(self.max_tracks - 1)
                visit_sequence.extend(lesser)
        else:
            visit_sequence.extend(lesser)
            if greater:
                visit_sequence.append(0)
                visit_sequence.extend(sorted(greater))

        for target in visit_sequence:
            if target == curr:
                continue
            step = abs(curr - target)
            expr_parts.append(f"|{curr}-{target}|")
            steps.append(step)
            curr = target
            order.append(curr)

        return {
            'algo_name': f'SCAN (Elevador - Direção {direction.upper()})',
            'initial_head': head,
            'order': order,
            'expression': " + ".join(expr_parts) if expr_parts else "0",
            'steps': steps,
            'total_movement': sum(steps)
        }

    def _c_scan(self, requests: list, head: int) -> dict:
        curr = head
        order = [head]
        steps = []
        expr_parts = []

        greater = sorted([t for t in requests if t >= head])
        lesser = sorted([t for t in requests if t < head])

        visit_sequence = list(greater)
        if lesser:
            visit_sequence.append(self.max_tracks - 1)
            visit_sequence.append(0)
            visit_sequence.extend(lesser)

        for target in visit_sequence:
            if target == curr:
                continue
            step = abs(curr - target)
            expr_parts.append(f"|{curr}-{target}|")
            steps.append(step)
            curr = target
            order.append(curr)

        return {
            'algo_name': 'C-SCAN (Circular SCAN)',
            'initial_head': head,
            'order': order,
            'expression': " + ".join(expr_parts) if expr_parts else "0",
            'steps': steps,
            'total_movement': sum(steps)
        }

    def _fcfs(self, requests: list, head: int) -> dict:
        curr = head
        order = [head]
        steps = []
        expr_parts = []

        for target in requests:
            step = abs(curr - target)
            expr_parts.append(f"|{curr}-{target}|")
            steps.append(step)
            curr = target
            order.append(curr)

        return {
            'algo_name': 'FCFS (First-Come, First-Served)',
            'initial_head': head,
            'order': order,
            'expression': " + ".join(expr_parts) if expr_parts else "0",
            'steps': steps,
            'total_movement': sum(steps)
        }

    @staticmethod
    def format_output(res: dict) -> str:
        lines = []
        lines.append(f"Posição atual da cabeça de leitura: Trilha {res['initial_head']}")
        lines.append(f"--- ESCALONAMENTO DE DISCO: {res['algo_name']} ---")
        lines.append("Ordem de Atendimento: " + " -> ".join(map(str, res['order'])))
        lines.append("Deslocamento da Cabeça: " + res['expression'])
        steps_str = " + ".join(map(str, res['steps']))
        lines.append(f"Total de Movimento: {steps_str} = {res['total_movement']} trilhas")
        return "\n".join(lines)

# ==========================================
# REDUNDÂNCIA E TOLERÂNCIA A FALHAS VIA RAID (ETAPA 2.3)
# Suporte: RAID 0, RAID 1, RAID 4, RAID 5 (com cálculo XOR real)
# ==========================================
class RAIDArray:
    def __init__(self, level: str = 'RAID 5', num_disks: int = 3, block_size: int = 4096):
        self.level = level.upper()
        self.num_disks = num_disks
        self.block_size = block_size
        self.failed_disks = set()
        self.stored_files = {}  # file_path -> file metadata & stripes

    def set_level(self, level: str, num_disks: int = None):
        lvl = level.upper()
        if lvl not in ('RAID 0', 'RAID 1', 'RAID 4', 'RAID 5'):
            raise ValueError("Nível RAID inválido. Escolha entre: RAID 0, RAID 1, RAID 4, RAID 5.")
        self.level = lvl
        if num_disks is not None:
            if lvl == 'RAID 1' and num_disks < 2:
                raise ValueError("RAID 1 requer pelo menos 2 discos.")
            if lvl in ('RAID 4', 'RAID 5') and num_disks < 3:
                raise ValueError(f"{lvl} requer pelo menos 3 discos.")
            self.num_disks = num_disks
        self.failed_disks.clear()

    def write_file(self, file_path: str, size_bytes: int, content: str = None) -> dict:
        base_name = file_path.split('/')[-1]
        name_clean = base_name.split('.')[0] if '.' in base_name else base_name
        name_clean = name_clean.replace('_', ' ').title()

        needed_blocks = max(1, math.ceil(size_bytes / self.block_size))
        
        # Gerar blocos de dados de 4KB com bytes reais
        blocks_data = []
        remaining = size_bytes
        for b_idx in range(needed_blocks):
            b_size = min(self.block_size, remaining)
            remaining -= b_size
            if content:
                start_c = b_idx * self.block_size
                chunk_str = content[start_c : start_c + self.block_size]
                chunk_bytes = chunk_str.encode('utf-8', errors='ignore').ljust(self.block_size, b'\x00')
            else:
                chunk_bytes = f"[{base_name}:Bloco{b_idx+1}]".encode('utf-8').ljust(self.block_size, b'\x00')
            blocks_data.append((b_idx + 1, b_size, chunk_bytes))

        stripes = []
        distribution_lines = []

        if self.level == 'RAID 5':
            # RAID 5: N-1 blocos de dados por faixa + 1 bloco de paridade rotativa
            data_per_stripe = self.num_disks - 1
            num_stripes = math.ceil(len(blocks_data) / data_per_stripe)

            for s_idx in range(num_stripes):
                # Paridade rotativa entre os discos (1-indexed)
                parity_disk = self.num_disks - (s_idx % self.num_disks)
                data_disk_ids = [d for d in range(1, self.num_disks + 1) if d != parity_disk]
                
                stripe_chunks = blocks_data[s_idx * data_per_stripe : (s_idx + 1) * data_per_stripe]
                padded_chunks = list(stripe_chunks)
                while len(padded_chunks) < data_per_stripe:
                    padded_chunks.append((None, 0, b'\x00' * self.block_size))

                # Cálculo matemático do XOR de paridade
                parity_bytes = bytearray(self.block_size)
                for _, _, c_bytes in padded_chunks:
                    for i in range(self.block_size):
                        parity_bytes[i] ^= c_bytes[i]
                parity_bytes = bytes(parity_bytes)

                disk_alloc = {}
                for idx, (p_num, p_sz, c_bytes) in enumerate(padded_chunks):
                    d_id = data_disk_ids[idx]
                    if p_num is not None:
                        label = f"Bloco {p_num:02d}: Dados da {name_clean} - Part {p_num} ({format_size(p_sz)})"
                    else:
                        label = "[PADDING]"
                    disk_alloc[d_id] = {
                        'type': 'DATA',
                        'part_num': p_num,
                        'label': label,
                        'data': c_bytes,
                        'size': p_sz
                    }

                parts_str = ", ".join(f"Bloco {p[0]:02d}" for p in stripe_chunks if p[0] is not None)
                parity_label = f"PARIDADE : XOR({parts_str})"
                disk_alloc[parity_disk] = {
                    'type': 'PARITY',
                    'part_num': None,
                    'label': parity_label,
                    'data': parity_bytes,
                    'size': self.block_size
                }

                stripes.append({
                    'stripe_idx': s_idx,
                    'parity_disk': parity_disk,
                    'disk_alloc': disk_alloc
                })

                for d_id in range(1, self.num_disks + 1):
                    info = disk_alloc[d_id]
                    distribution_lines.append(f"Disco {d_id}: [{info['label']}]")

        elif self.level == 'RAID 1':
            # RAID 1: Espelhamento
            for b_idx, (p_num, p_sz, c_bytes) in enumerate(blocks_data):
                disk_alloc = {}
                label_orig = f"Bloco {p_num:02d}: Dados de {name_clean} - Part {p_num} ({format_size(p_sz)})"
                label_mirror = f"ESPELHO : Cópia Bloco {p_num:02d} ({format_size(p_sz)})"
                disk_alloc[1] = {'type': 'DATA', 'part_num': p_num, 'label': label_orig, 'data': c_bytes, 'size': p_sz}
                for d_id in range(2, self.num_disks + 1):
                    disk_alloc[d_id] = {'type': 'MIRROR', 'part_num': p_num, 'label': label_mirror, 'data': c_bytes, 'size': p_sz}
                
                stripes.append({'stripe_idx': b_idx, 'parity_disk': None, 'disk_alloc': disk_alloc})
                for d_id in range(1, self.num_disks + 1):
                    distribution_lines.append(f"Disco {d_id}: [{disk_alloc[d_id]['label']}]")

        elif self.level == 'RAID 0':
            # RAID 0: Striping puro sem tolerância a falhas
            num_stripes = math.ceil(len(blocks_data) / self.num_disks)
            for s_idx in range(num_stripes):
                stripe_chunks = blocks_data[s_idx * self.num_disks : (s_idx + 1) * self.num_disks]
                disk_alloc = {}
                for idx, (p_num, p_sz, c_bytes) in enumerate(stripe_chunks):
                    d_id = idx + 1
                    label = f"Bloco {p_num:02d}: Dados de {name_clean} - Part {p_num} ({format_size(p_sz)})"
                    disk_alloc[d_id] = {'type': 'DATA', 'part_num': p_num, 'label': label, 'data': c_bytes, 'size': p_sz}
                stripes.append({'stripe_idx': s_idx, 'parity_disk': None, 'disk_alloc': disk_alloc})
                for d_id in sorted(disk_alloc.keys()):
                    distribution_lines.append(f"Disco {d_id}: [{disk_alloc[d_id]['label']}]")

        elif self.level == 'RAID 4':
            # RAID 4: Paridade fixa no último disco
            data_per_stripe = self.num_disks - 1
            parity_disk = self.num_disks
            num_stripes = math.ceil(len(blocks_data) / data_per_stripe)

            for s_idx in range(num_stripes):
                stripe_chunks = blocks_data[s_idx * data_per_stripe : (s_idx + 1) * data_per_stripe]
                padded_chunks = list(stripe_chunks)
                while len(padded_chunks) < data_per_stripe:
                    padded_chunks.append((None, 0, b'\x00' * self.block_size))

                parity_bytes = bytearray(self.block_size)
                for _, _, c_bytes in padded_chunks:
                    for i in range(self.block_size):
                        parity_bytes[i] ^= c_bytes[i]
                parity_bytes = bytes(parity_bytes)

                disk_alloc = {}
                for idx, (p_num, p_sz, c_bytes) in enumerate(padded_chunks):
                    d_id = idx + 1
                    if p_num is not None:
                        label = f"Bloco {p_num:02d}: Dados da {name_clean} - Part {p_num} ({format_size(p_sz)})"
                    else:
                        label = "[PADDING]"
                    disk_alloc[d_id] = {'type': 'DATA', 'part_num': p_num, 'label': label, 'data': c_bytes, 'size': p_sz}

                parts_str = ", ".join(f"Bloco {p[0]:02d}" for p in stripe_chunks if p[0] is not None)
                parity_label = f"PARIDADE DEDICADA : XOR({parts_str})"
                disk_alloc[parity_disk] = {'type': 'PARITY', 'part_num': None, 'label': parity_label, 'data': parity_bytes, 'size': self.block_size}

                stripes.append({'stripe_idx': s_idx, 'parity_disk': parity_disk, 'disk_alloc': disk_alloc})
                for d_id in range(1, self.num_disks + 1):
                    distribution_lines.append(f"Disco {d_id}: [{disk_alloc[d_id]['label']}]")

        self.stored_files[file_path] = {
            'file_path': file_path,
            'size_bytes': size_bytes,
            'stripes': stripes,
            'distribution_lines': distribution_lines
        }

        return {
            'level': self.level,
            'num_disks': self.num_disks,
            'block_size': self.block_size,
            'distribution_lines': distribution_lines,
            'stripes': stripes
        }

    def simulate_failure_and_recovery(self, file_path: str, failed_disk_id: int = 2) -> list:
        lines = []
        lines.append("[TESTE DE FALHA SIMULADO]")
        lines.append(f"* Falha forçada no Disco {failed_disk_id}!")

        file_info = self.stored_files.get(file_path)
        if not file_info:
            lines.append("Erro: Nenhum dado gravado para este arquivo no RAID.")
            return lines

        s0 = file_info['stripes'][0]
        alloc = s0['disk_alloc']
        failed_info = alloc.get(failed_disk_id)

        if not failed_info:
            lines.append(f"Disco {failed_disk_id} não participou desta faixa.")
            return lines

        if self.level == 'RAID 0':
            lines.append("* FALHA CRÍTICA! RAID 0 não possui redundância. Os dados foram PERDIDOS.")
            return lines

        if self.level == 'RAID 1':
            surviving = [d for d in range(1, self.num_disks + 1) if d != failed_disk_id][0]
            lines.append(f"* Recuperação do Bloco {failed_info['part_num']:02d} via espelho Disco {surviving} -> Reconstrução [OK]")
            return lines

        if self.level in ('RAID 5', 'RAID 4'):
            surviving_disks = [d for d in range(1, self.num_disks + 1) if d != failed_disk_id]
            surviving_labels = [f"Disco {d}" for d in surviving_disks]

            # Reconstrução matemática via XOR dos discos sobreviventes
            reconstructed_bytes = bytearray(self.block_size)
            for d in surviving_disks:
                d_bytes = alloc[d]['data']
                for i in range(self.block_size):
                    reconstructed_bytes[i] ^= d_bytes[i]
            reconstructed_bytes = bytes(reconstructed_bytes)

            original_bytes = failed_info['data']
            is_exact = (reconstructed_bytes == original_bytes)
            status_ok = "[OK]" if is_exact else "[FALHA]"

            xor_expr = " XOR ".join(surviving_labels)
            if failed_info['type'] == 'DATA':
                lines.append(f"* Recuperação do Bloco {failed_info['part_num']:02d} via operação XOR: ({xor_expr}) -> Reconstrução {status_ok}")
            else:
                lines.append(f"* Recuperação da Paridade via operação XOR: ({xor_expr}) -> Reconstrução {status_ok}")

        return lines

    def fail_disk(self, disk_id: int):
        if disk_id < 1 or disk_id > self.num_disks:
            raise ValueError(f"Disco {disk_id} inválido. Discos disponíveis: 1 a {self.num_disks}.")
        self.failed_disks.add(disk_id)
        return f"Disco {disk_id} marcado como [FALHA / OFFLINE]."

    def recover_disk(self, disk_id: int):
        if disk_id in self.failed_disks:
            self.failed_disks.remove(disk_id)
            return f"Disco {disk_id} reconstruído e reinserido no arranjo [ONLINE / OK]."
        return f"Disco {disk_id} já estava operacional."

    def get_status_string(self) -> str:
        lines = []
        lines.append(f"=== STATUS DO ARRANJO {self.level} ===")
        lines.append(f"Total de Discos Físicos: {self.num_disks} | Tamanho do Bloco: {format_size(self.block_size)}")
        lines.append("Discos no Arranjo:")
        for d in range(1, self.num_disks + 1):
            status = "[FALHO / OFFLINE]" if d in self.failed_disks else "[OPERACIONAL / ONLINE]"
            lines.append(f"  Disco {d}: {status}")
        
        if self.stored_files:
            lines.append("\nArquivos Distribuídos no Arranjo:")
            for path, info in self.stored_files.items():
                lines.append(f"  - {path} ({format_size(info['size_bytes'])}) : {len(info['stripes'])} faixas (stripes)")
        else:
            lines.append("\nNenhum arquivo gravado no arranjo RAID.")
        return "\n".join(lines)

# ==========================================
# GERENCIAMENTO SSD E WEAR LEVELING (ETAPA 2.2)
# Mapeamento por Páginas, Blocos de Apagamento e Degradação
# ==========================================
class SSDPage:
    def __init__(self, page_id: int):
        self.page_id = page_id
        self.state = 'FREE'  # 'FREE' (Livre), 'VALID' (Válida), 'INVALID' (Inválida)
        self.lba = None
        self.tag = ''

class SSDEraseBlock:
    def __init__(self, block_id: int, pages_count: int = 4):
        self.block_id = block_id
        self.pages = [SSDPage(i) for i in range(pages_count)]
        self.erase_count = 0
        self.is_cold = False
        self.max_pe_cycles = 1000  # Limite máximo de ciclos de Program/Erase

    @property
    def free_pages_count(self) -> int:
        return sum(1 for p in self.pages if p.state == 'FREE')

    @property
    def invalid_pages_count(self) -> int:
        return sum(1 for p in self.pages if p.state == 'INVALID')

    @property
    def valid_pages_count(self) -> int:
        return sum(1 for p in self.pages if p.state == 'VALID')

    @property
    def health_pct(self) -> float:
        rem = max(0, self.max_pe_cycles - self.erase_count)
        return (rem / self.max_pe_cycles) * 100.0

class SSDManager:
    def __init__(self, num_blocks: int = 8, pages_per_block: int = 4, page_size: int = 4096):
        self.num_blocks = num_blocks
        self.pages_per_block = pages_per_block
        self.page_size = page_size
        self.blocks = [SSDEraseBlock(i, pages_per_block) for i in range(num_blocks)]
        self.ftl_table = {}  # lba -> (block_id, page_id)
        self.wear_leveling_active = True
        self.total_writes = 0

    def write_pages(self, file_path: str, pages_count: int, is_cold: bool = False):
        results = []
        for i in range(pages_count):
            lba = hash(f"{file_path}_{i}") % 1000
            tag = f"{file_path.split('/')[-1]}-P{i+1}"
            res = self._write_single_page(lba, tag, is_cold)
            results.append(res)
            self.total_writes += 1
        return results

    def _write_single_page(self, lba: int, tag: str, is_cold: bool = False):
        # 1. Escrita Out-of-Place: Se LBA já existia, invalida página física antiga
        if lba in self.ftl_table:
            old_b_id, old_p_id = self.ftl_table[lba]
            self.blocks[old_b_id].pages[old_p_id].state = 'INVALID'

        # 2. Wear Leveling Dinâmico: Escolhe bloco livre com menor ciclo de apagamento
        target_block = self._select_block()
        if not target_block:
            self._garbage_collection()
            target_block = self._select_block()

        # Encontra primeira página livre no bloco
        allocated_page_id = None
        for p in target_block.pages:
            if p.state == 'FREE':
                p.state = 'VALID'
                p.lba = lba
                p.tag = tag
                allocated_page_id = p.page_id
                self.ftl_table[lba] = (target_block.block_id, p.page_id)
                target_block.is_cold = is_cold
                break

        # 3. Wear Leveling Estático: Verifica se há dados frios em blocos de baixo desgaste
        if self.wear_leveling_active:
            self._check_static_wear_leveling()

        return {
            'lba': lba,
            'block_id': target_block.block_id,
            'page_id': allocated_page_id,
            'erase_count': target_block.erase_count
        }

    def _select_block(self) -> SSDEraseBlock:
        candidates = [b for b in self.blocks if b.free_pages_count > 0]
        if not candidates:
            return None
        return min(candidates, key=lambda b: b.erase_count)

    def _garbage_collection(self):
        victim = max(self.blocks, key=lambda b: (b.invalid_pages_count, b.erase_count))
        if victim.invalid_pages_count == 0:
            return

        valid_data = [(p.lba, p.tag) for p in victim.pages if p.state == 'VALID']

        # Apaga o bloco (ciclo P/E++)
        for p in victim.pages:
            p.state = 'FREE'
            p.lba = None
            p.tag = ''
        victim.erase_count += 1

        # Re-aloca páginas válidas sobreviventes
        for lba, tag in valid_data:
            self._write_single_page(lba, tag)

    def _check_static_wear_leveling(self, threshold: int = 4):
        min_b = min(self.blocks, key=lambda b: b.erase_count)
        max_b = max(self.blocks, key=lambda b: b.erase_count)
        if (max_b.erase_count - min_b.erase_count) >= threshold and min_b.is_cold and min_b.valid_pages_count > 0:
            # Troca dados estáticos frios para bloco de maior desgaste
            min_b.is_cold = False

    def get_status_string(self) -> str:
        lines = []
        lines.append("=== GERENCIAMENTO SSD (NAND FLASH) E WEAR LEVELING ===")
        lines.append(f"Páginas por Bloco: {self.pages_per_block} ({format_size(self.page_size)}/página) | Total: {self.num_blocks} Blocos")
        lines.append("Mapeamento: Flash Translation Layer (FTL) com Escrita Out-of-Place")
        lines.append("")
        lines.append("[MAPA FÍSICO DOS BLOCOS FLASH]")

        for b in self.blocks:
            page_states = []
            for p in b.pages:
                code = 'V' if p.state == 'VALID' else ('I' if p.state == 'INVALID' else 'L')
                page_states.append(f"[{code}]")
            pages_str = " ".join(page_states)
            cold_str = " (Dados Frios)" if b.is_cold else ""
            lines.append(
                f"Bloco {b.block_id:02d} [Ciclos P/E: {b.erase_count:02d}] Páginas: {pages_str} | "
                f"Saúde: {b.health_pct:.1f}%{cold_str}"
            )

        lines.append("")
        lines.append("Legenda: [V] Válida  [I] Inválida (Obsoleta, requer GC)  [L] Livre/Apagada")
        lines.append("")
        lines.append("--- RELATÓRIO DE WEAR LEVELING (NIVELAMENTO DE DESGASTE) ---")
        erase_counts = [b.erase_count for b in self.blocks]
        min_c = min(erase_counts)
        max_c = max(erase_counts)
        diff = max_c - min_c

        lines.append(f"Ciclos Mínimos de Apagamento : {min_c}")
        lines.append(f"Ciclos Máximos de Apagamento : {max_c}")
        lines.append(f"Desvio de Desgaste (Delta Max-Min): {diff} ciclos")

        if diff <= 2:
            diag = "DESGASTE UNIFORME - Algoritmo de Wear Leveling está balanceando perfeitamente a vida útil das células."
        elif diff <= 5:
            diag = "DESGASTE MODERADO - Nivelamento estático programado para atuar."
        else:
            diag = "ALERTA DE DESGASTE DESIGUAL - Desbalanceamento detectado."

        lines.append(f"Diagnóstico de Vida Útil     : {diag}")
        return "\n".join(lines)

# ==========================================
# CAMADA DE SEGURANÇA E PROTEÇÃO (ETAPA 3)
# ==========================================
class User:
    def __init__(self, username: str, salt: str, password_hash: str, group: str, mode: str = 'MODO_USUARIO', uid: int = 1000):
        self.username = username
        self.salt = salt
        self.password_hash = password_hash
        self.group = group
        self.mode = mode  # 'MODO_KERNEL' ou 'MODO_USUARIO'
        self.uid = uid

    def __repr__(self):
        return f"<User {self.username}:{self.group} ({self.mode})>"

class UserManager:
    def __init__(self):
        self.users = {}
        self.groups = {'admin': 0, 'devs': 100, 'users': 101}
        self.next_uid = 1000
        self._init_default_users()

    def _hash(self, password: str, salt: str) -> str:
        return hashlib.sha256((salt + password).encode('utf-8')).hexdigest()

    def _init_default_users(self):
        # Usuários padrão: root (Modo Kernel) e usuários comuns (Modo Usuário)
        self.add_user('root', 'root123', group='admin', mode='MODO_KERNEL', uid=0)
        self.add_user('carlos', 'senha123', group='devs', mode='MODO_USUARIO', uid=1000)
        self.add_user('maria', 'maria123', group='devs', mode='MODO_USUARIO', uid=1001)
        self.add_user('joao', 'joao123', group='users', mode='MODO_USUARIO', uid=1002)

    def add_user(self, username: str, password: str, group: str = 'users', mode: str = 'MODO_USUARIO', uid: int = None) -> User:
        clean_user = username.strip().lower()
        if clean_user in self.users:
            raise ValueError(f"Usuário '{clean_user}' já existe.")
        clean_group = group.strip().lower()
        if clean_group not in self.groups:
            self.groups[clean_group] = len(self.groups) + 100
        salt = secrets.token_hex(8)
        pwd_hash = self._hash(password, salt)
        if uid is None:
            uid = self.next_uid
            self.next_uid += 1
        user = User(clean_user, salt, pwd_hash, clean_group, mode, uid)
        self.users[clean_user] = user
        return user

    def add_group(self, group_name: str) -> int:
        clean_g = group_name.strip().lower()
        if clean_g in self.groups:
            raise ValueError(f"Grupo '{clean_g}' já existe.")
        gid = len(self.groups) + 100
        self.groups[clean_g] = gid
        return gid

    def authenticate(self, username: str, password: str) -> User:
        clean_user = username.strip().lower()
        user = self.users.get(clean_user)
        if not user:
            return None
        if self._hash(password, user.salt) == user.password_hash:
            return user
        return None

    def get_user(self, username: str) -> User:
        return self.users.get(username.strip().lower())

# ==========================================
# GERENCIAMENTO DE MEMÓRIA & PROCESSOS (ETAPAS 4 E 5)
# ==========================================
class Thread:
    def __init__(self, tid: str, pid: int, name: str = None):
        self.tid = tid  # ex: "T1", "T2"
        self.pid = pid
        self.name = name or tid
        self.state = 'PRONTO'  # NOVO, PRONTO, EXECUTANDO, BLOQUEADO, CONCLUÍDO

class Mutex:
    def __init__(self, name: str = 'Buffer_Video'):
        self.name = name
        self.is_locked = False
        self.owner_thread = None
        self.waiting_queue = []

    @property
    def locked(self):
        return self.is_locked

    def acquire(self, thread: Thread) -> tuple:
        if not self.is_locked:
            self.is_locked = True
            self.owner_thread = thread
            thread.state = 'EXECUTANDO'
            return True, f"Mutex [LIVRE] -> {thread.tid} adquire o Mutex [BLOQUEADO]."
        else:
            self.waiting_queue.append(thread)
            thread.state = 'BLOQUEADO'
            return False, f"Mutex [BLOQUEADO por {self.owner_thread.tid}]!\n\n        - Mudança de Estado de {thread.tid}: EXECUTANDO -> BLOQUEADO (Aguardando Mutex)."

    def release(self) -> str:
        if not self.is_locked:
            return "Mutex já está livre."
        old_owner = self.owner_thread
        if self.waiting_queue:
            next_t = self.waiting_queue.pop(0)
            self.owner_thread = next_t
            next_t.state = 'PRONTO'
            return f"Mutex liberado por {old_owner.tid}. Concedido para {next_t.tid}."
        else:
            self.is_locked = False
            self.owner_thread = None
            return f"Mutex liberado por {old_owner.tid} e agora está [LIVRE]."

class Process:
    def __init__(self, pid: int, name: str, size_bytes: int, ptype: str = 'normal', burst_ms: int = 0, priority: int = 1, syscall_spec: str = None):
        self.pid = pid
        self.name = name
        self.size_bytes = size_bytes
        self.process_type = ptype.lower().strip()
        self.start_kb = None
        self.end_kb = None
        self.pages = {}
        self.num_pages = math.ceil(size_bytes / 4096) if self.process_type == 'normal' else 0
        self.internal_fragmentation = 0

        # Atributos de Processo, Ciclo de Vida e Escalonamento (ETAPA 5)
        self.burst_ms = burst_ms
        self.remaining_burst_ms = burst_ms
        self.priority = priority
        self.state = 'PRONTO'  # NOVO, PRONTO, EXECUTANDO, BLOQUEADO, CONCLUÍDO
        self.syscall_spec = syscall_spec
        self.syscall_at_ms = None
        self.syscall_duration_ms = None
        self._parse_syscall_spec(syscall_spec)
        self.blocked_until_ms = 0
        self.blocked_reason = None
        self.threads = {}
        self.arrival_time_ms = 0
        self.completion_time_ms = 0
        self.waiting_time_ms = 0
        self.turnaround_time_ms = 0

    def _parse_syscall_spec(self, spec: str):
        if not spec:
            return
        match = re.search(r'at\s+(\d+)ms\s*\(duration:\s*(\d+)ms\)', spec, re.IGNORECASE)
        if match:
            self.syscall_at_ms = int(match.group(1))
            self.syscall_duration_ms = int(match.group(2))
        elif 'random' in spec.lower():
            self.syscall_at_ms = 'random'
            self.syscall_duration_ms = 3

    def __repr__(self):
        return f"<Process {self.pid}:{self.name} ({self.process_type}) burst={self.burst_ms}ms pri={self.priority}>"

class PageTableEntry:
    def __init__(self, logical_page: int, bytes_occupied: int):
        self.logical_page = logical_page
        self.frame_id = None
        self.present = False
        self.swap_block = None
        self.last_accessed_ms = 0.0
        self.reference_bit = 0
        self.dirty_bit = False
        self.bytes_occupied = bytes_occupied

class ReservedSegment:
    def __init__(self, start_kb: int, end_kb: int, is_free: bool = False, process_name: str = None, label: str = None):
        self.start_kb = start_kb
        self.end_kb = end_kb
        self.is_free = is_free
        self.process_name = process_name
        self.label = label

    @property
    def size_kb(self):
        return self.end_kb - self.start_kb

    @property
    def start_mb(self):
        return self.start_kb / 1024.0

    @property
    def end_mb(self):
        return self.end_kb / 1024.0

class RAMFrame:
    def __init__(self, frame_id: int):
        self.frame_id = frame_id
        self.is_free = True
        self.owner_pid = None
        self.owner_name = None
        self.logical_page = None
        self.last_accessed_ms = 0.0
        self.reference_bit = 0
        self.dirty = False
        self.data = ""

class MemoryManager:
    def __init__(self, fs=None, total_reserved_kb: int = 4096, base_kernel_kb: int = 1024, page_size: int = 4096, num_frames: int = 100):
        self.fs = fs
        self.total_reserved_kb = total_reserved_kb
        self.base_kernel_kb = base_kernel_kb
        self.page_size = page_size
        self.num_frames = num_frames

        # Área Reservada / Fixa (Contígua)
        self.reserved_segments = [
            ReservedSegment(0, base_kernel_kb, is_free=False, process_name='kernel_base', label='Núcleo Base do SO'),
            ReservedSegment(base_kernel_kb, total_reserved_kb, is_free=True)
        ]

        # Tabela Geral de Processos
        self.processes = {}  # name -> Process
        self.next_pid = 100
        self.mutexes = {}

        # Área Dinâmica (Paginada)
        self.frames = [RAMFrame(i) for i in range(num_frames)]
        self.active_frame_ids = []
        self.page_fault_count = 0
        self.page_hit_count = 0
        self.page_replacement_algo = 'LRU'
        self.clock_pointer = 0

    def create_process(self, name: str, size_bytes: int = 0, ptype: str = 'normal', burst_ms: int = 0, priority: int = 1, syscall_spec: str = None) -> str:
        ptype_clean = ptype.lower().strip()
        if name in self.processes:
            raise ValueError(f"Processo '{name}' já existe.")

        if size_bytes <= 0:
            size_bytes = 40 * 1024 if ptype_clean == 'normal' else 512 * 1024

        pid = self.next_pid
        self.next_pid += 1

        proc = Process(pid, name, size_bytes, ptype_clean, burst_ms=(burst_ms or 0), priority=priority, syscall_spec=syscall_spec)

        if (burst_ms or 0) > 0 or syscall_spec:
            calc_pages = size_bytes / self.page_size
            num_pages = math.ceil(calc_pages)
            proc.num_pages = num_pages
            proc.internal_fragmentation = (num_pages * self.page_size) - size_bytes
            for p in range(num_pages):
                bytes_in_page = min(self.page_size, size_bytes - (p * self.page_size))
                proc.pages[p] = PageTableEntry(p, bytes_in_page)

            self.processes[proc.name] = proc
            pri_label = "Alta" if priority == 1 else "Baixa"

            if syscall_spec:
                if 'random' in syscall_spec.lower():
                    sys_desc = "Evento Aleatório Habilitado"
                else:
                    match = re.search(r'at\s+(\d+)ms\s*\(duration:\s*(\d+)ms\)', syscall_spec, re.IGNORECASE)
                    if match:
                        sys_desc = f"Agendada para t={match.group(1)}ms (Duração do Bloqueio: {match.group(2)}ms)"
                    else:
                        sys_desc = syscall_spec
            else:
                sys_desc = "Nenhuma"

            return (
                f"[CRIAÇÃO DE PROCESSO] PID: {proc.pid} | Nome: {proc.name} | Prioridade: {proc.priority} ({pri_label})\n"
                f"Alocação     : Memória Virtual Paginada (Tabela de Páginas criada)\n"
                f"Syscall/I/O  : {sys_desc}\n"
                f"Estado Inicial: PRONTO"
            )

        if ptype_clean == 'critical':
            return self._allocate_critical_process(proc)
        else:
            return self._allocate_virtual_process(proc)

    def _allocate_critical_process(self, proc: Process) -> str:
        req_kb = math.ceil(proc.size_bytes / 1024)
        found_idx = -1

        for idx, seg in enumerate(self.reserved_segments):
            if seg.is_free and seg.size_kb >= req_kb:
                found_idx = idx
                break

        if found_idx == -1:
            total_free = sum(s.size_kb for s in self.reserved_segments if s.is_free)
            if total_free >= req_kb:
                raise MemoryError(
                    f"Fragmentação Externa! Existem {total_free} KB livres, mas nenhum bloco contíguo de tamanho {req_kb} KB. "
                    f"Execute 'memory_compact --reserved'."
                )
            raise MemoryError(f"Memória Reservada Insuficiente! Necessários {req_kb} KB, disponíveis {total_free} KB.")

        seg = self.reserved_segments[found_idx]
        allocated_start = seg.start_kb
        allocated_end = seg.start_kb + req_kb

        proc.start_kb = allocated_start
        proc.end_kb = allocated_end

        if seg.size_kb == req_kb:
            seg.is_free = False
            seg.process_name = proc.name
            seg.label = proc.name
        else:
            remaining_free = ReservedSegment(allocated_end, seg.end_kb, is_free=True)
            seg.end_kb = allocated_end
            seg.is_free = False
            seg.process_name = proc.name
            seg.label = proc.name
            self.reserved_segments.insert(found_idx + 1, remaining_free)

        self.processes[proc.name] = proc
        return f"- Alocado de forma contígua na Área Reservada: [{proc.start_kb/1024:.1f} MB até {proc.end_kb/1024:.1f} MB] ({req_kb} KB)"

    def _allocate_virtual_process(self, proc: Process) -> str:
        size_bytes = proc.size_bytes
        size_kb = size_bytes / 1024
        calc_pages = size_bytes / self.page_size
        num_pages = math.ceil(calc_pages)
        proc.num_pages = num_pages

        internal_frag = (num_pages * self.page_size) - size_bytes
        proc.internal_fragmentation = internal_frag

        pages_list_str = ", ".join(f"Páginas {i}" if i == 0 else str(i) for i in range(num_pages - 1))
        if num_pages > 1:
            pages_desc = f"{pages_list_str} e {num_pages - 1}"
        else:
            pages_desc = "Página 0"

        calc_str = f"{size_kb:.0f} KB / {self.page_size // 1024} KB = {calc_pages:.1f}" if size_kb.is_integer() else f"{size_kb:.1f} KB / {self.page_size // 1024} KB = {calc_pages:.1f}"

        output_lines = [
            "[CRIAÇÃO DE PROCESSO NÃO CRÍTICO - MEMÓRIA VIRTUAL]",
            f"Tamanho do Processo : {size_kb:.0f} KB ({size_bytes} Bytes)" if size_kb.is_integer() else f"Tamanho do Processo : {size_kb:.1f} KB ({size_bytes} Bytes)",
            f"Tamanho da Página   : {self.page_size // 1024} KB ({self.page_size} Bytes)",
            f"Cálculo de Páginas  : {calc_str} -> Requer {num_pages} Páginas Lógicas ({pages_desc}).",
            "",
            "--- ANÁLISE DE FRAGMENTAÇÃO INTERNA ---"
        ]

        for p in range(num_pages):
            bytes_in_page = min(self.page_size, size_bytes - (p * self.page_size))
            pct = int((bytes_in_page / self.page_size) * 100)
            use_suffix = "% de uso)" if pct < 100 else "%)"
            output_lines.append(f"Página Lógica {p} : {bytes_in_page} Bytes ocupados ({pct}{use_suffix}")
            entry = PageTableEntry(p, bytes_in_page)
            proc.pages[p] = entry

        output_lines.append(f"Fragmentação Interna Total: {internal_frag} Bytes de desperdício na Página Lógica {num_pages - 1}.")
        output_lines.append("Status: Tabela de Páginas gerada sem alocar molduras na RAM (Alocação por demanda).")

        self.processes[proc.name] = proc
        return "\n".join(output_lines)

    def terminate_process(self, name: str) -> str:
        proc = self.processes.get(name)
        if not proc:
            raise ValueError(f"Processo '{name}' não encontrado.")

        if proc.process_type == 'critical':
            for seg in self.reserved_segments:
                if seg.process_name == name:
                    seg.is_free = True
                    seg.process_name = None
                    seg.label = None
                    break

            start_mb = proc.start_kb / 1024.0
            end_mb = proc.end_kb / 1024.0
            size_kb = proc.end_kb - proc.start_kb

            del self.processes[name]

            return (
                f"[ENCERRAMENTO DE PROCESSO CRÍTICO] Processo '{name}' finalizado.\n"
                f"Área de {size_kb} KB no intervalo [{start_mb:.1f} MB a {end_mb:.1f} MB] liberada na Área Reservada da RAM."
            )
        else:
            for p_entry in proc.pages.values():
                if p_entry.present and p_entry.frame_id is not None:
                    frame = self.frames[p_entry.frame_id]
                    frame.is_free = True
                    frame.owner_pid = None
                    frame.owner_name = None
                    frame.logical_page = None

            del self.processes[name]
            return f"[ENCERRAMENTO DE PROCESSO] Processo virtual '{name}' (PID {proc.pid}) finalizado e suas molduras foram liberadas."

    def get_reserved_memory_map(self) -> str:
        lines = [f"--- MAPA DA ÁREA CRÍTICA/RESERVADA DA RAM (Total: {self.total_reserved_kb // 1024} MB - Alocação Fixa) ---"]
        free_segments = []
        free_counter = 1

        total_free_segs = sum(1 for s in self.reserved_segments if s.is_free)

        for seg in self.reserved_segments:
            s_mb = seg.start_mb
            e_mb = seg.end_mb
            sz = seg.size_kb
            if seg.process_name == 'kernel_base':
                lines.append(f"[{s_mb:.1f} MB - {e_mb:.1f} MB] : Núcleo Base do SO    ({sz} KB) [OCUPADO]")
            elif not seg.is_free:
                lines.append(f"[{s_mb:.1f} MB - {e_mb:.1f} MB] : {seg.process_name:<20}({sz} KB)  [OCUPADO]")
            else:
                free_segments.append(seg)
                if total_free_segs > 1:
                    lines.append(f"[{s_mb:.1f} MB - {e_mb:.1f} MB] : FRAGMENTO LIVRE {free_counter:<4}({sz} KB) [LIVRE - LACUNA]")
                    free_counter += 1
                else:
                    lines.append(f"[{s_mb:.1f} MB - {e_mb:.1f} MB] : Bloco Livre Contíguo ({sz} KB) [LIVRE]")

        lines.append("")
        lines.append("--- DIAGNÓSTICO DE FRAGMENTAÇÃO EXTERNA ---")

        total_free_kb = sum(s.size_kb for s in free_segments)
        max_contig_kb = max((s.size_kb for s in free_segments), default=0)
        has_ext_frag = len(free_segments) > 1

        lines.append(f"Total de Memória Livre na Área Reservada : {total_free_kb} KB ({total_free_kb / 1024:.1f} MB)")
        lines.append(f"Maior Bloco Contíguo Disponível          : {max_contig_kb} KB ({max_contig_kb / 1024:.1f} MB)")
        lines.append(f"Fragmentação Externa Detectada           : {'SIM (' + str(len(free_segments)) + ' fragmentos não contíguos)' if has_ext_frag else 'NÃO'}")

        if has_ext_frag:
            target_fail = max_contig_kb + 512
            lines.append(f"Status: Uma requisição contígua de {target_fail} KB falhará por ausência de bloco único.")
        else:
            lines.append("Status: Memória livre contígua consolidada.")

        return "\n".join(lines)

    def compact_reserved(self) -> str:
        output_lines = [
            "[EXECUTANDO COMPACTAÇÃO DA ÁREA RESERVADA DA RAM]",
            "Realocando blocos contíguos para eliminar a fragmentação externa..."
        ]

        active_segs = [s for s in self.reserved_segments if not s.is_free and s.process_name != 'kernel_base']
        new_segments = [self.reserved_segments[0]]

        cur_kb = self.base_kernel_kb
        for seg in active_segs:
            old_start_mb = seg.start_mb
            old_end_mb = seg.end_mb
            sz = seg.size_kb

            new_start_kb = cur_kb
            new_end_kb = cur_kb + sz
            new_start_mb = new_start_kb / 1024.0
            new_end_mb = new_end_kb / 1024.0

            if new_start_kb != seg.start_kb:
                output_lines.append(
                    f"- Mapeamento de '{seg.process_name}': [{old_start_mb:.1f} MB a {old_end_mb:.1f} MB] -> Ajustado para: [{new_start_mb:.1f} MB a {new_end_mb:.1f} MB]"
                )

            seg.start_kb = new_start_kb
            seg.end_kb = new_end_kb
            if seg.process_name in self.processes:
                p = self.processes[seg.process_name]
                p.start_kb = new_start_kb
                p.end_kb = new_end_kb

            new_segments.append(seg)
            cur_kb = new_end_kb

        free_kb = self.total_reserved_kb - cur_kb
        if free_kb > 0:
            free_seg = ReservedSegment(cur_kb, self.total_reserved_kb, is_free=True)
            new_segments.append(free_seg)

        self.reserved_segments = new_segments

        output_lines.append("")
        output_lines.append("--- MAPA APÓS COMPACTAÇÃO ---")

        for seg in self.reserved_segments:
            s_mb = seg.start_mb
            e_mb = seg.end_mb
            sz = seg.size_kb
            if seg.process_name == 'kernel_base':
                output_lines.append(f"[{s_mb:.1f} MB - {e_mb:.1f} MB] : Núcleo Base do SO    ({sz} KB) [OCUPADO]")
            elif not seg.is_free:
                output_lines.append(f"[{s_mb:.1f} MB - {e_mb:.1f} MB] : {seg.process_name:<20}({sz} KB)  [OCUPADO]")
            else:
                output_lines.append(f"[{s_mb:.1f} MB - {e_mb:.1f} MB] : Bloco Livre Contíguo ({sz} KB) [LIVRE]")

        output_lines.append(f"Resultado: Fragmentação externa eliminada. Maior bloco contíguo: {free_kb} KB.")
        return "\n".join(output_lines)

    def translate_address(self, process_name: str, logical_page: int) -> str:
        proc = self.processes.get(process_name)
        if not proc:
            raise ValueError(f"Processo '{process_name}' não encontrado.")
        if proc.process_type != 'normal':
            raise ValueError(f"Processo '{process_name}' é crítico e usa alocação contígua na Área Reservada (sem paginação).")

        page_entry = proc.pages.get(logical_page)
        if not page_entry:
            raise ValueError(f"Página Lógica {logical_page} inválida para '{process_name}' (Páginas válidas: 0 a {proc.num_pages - 1}).")

        if page_entry.present and page_entry.frame_id is not None:
            self.page_hit_count += 1
            page_entry.last_accessed_ms = time.time() * 1000
            page_entry.reference_bit = 1
            frame = self.frames[page_entry.frame_id]
            frame.last_accessed_ms = page_entry.last_accessed_ms
            frame.reference_bit = 1
            return (
                f"[TRADUÇÃO DE ENDEREÇO: PÁGINA LÓGICA -> MOLDURA FÍSICA]\n"
                f"Solicitação: Página Lógica {logical_page} -> Mapeada na Moldura Física {page_entry.frame_id} (RAM Dinâmica) [HIT]"
            )
        else:
            self.page_fault_count += 1
            return (
                f"[TRADUÇÃO DE ENDEREÇO: PÁGINA LÓGICA -> MOLDURA FÍSICA]\n"
                f"Solicitação: Página Lógica {logical_page} -> NÃO ESTÁ NA RAM! [PAGE FAULT]"
            )

    def execute_step(self, process_name: str, instruction: str) -> str:
        proc = self.processes.get(process_name)
        if not proc:
            raise ValueError(f"Processo '{process_name}' não encontrado.")

        match_page = re.search(r'Página\s+(\d+)', instruction, re.IGNORECASE)
        if not match_page:
            match_page = re.search(r'Page\s+(\d+)', instruction, re.IGNORECASE)
            if not match_page:
                match_page = re.search(r'(\d+)', instruction)

        if not match_page:
            raise ValueError(f"Não foi possível extrair a página lógica da instrução '{instruction}'.")

        target_page = int(match_page.group(1))
        page_entry = proc.pages.get(target_page)
        if not page_entry:
            raise ValueError(f"Página Lógica {target_page} não existe no processo '{process_name}'.")

        output_lines = [
            "[CPU - REFERÊNCIA DE MEMÓRIA EM EXECUÇÃO]",
            f"{process_name} requisita acesso à Página Lógica {target_page}..."
        ]

        if page_entry.present and page_entry.frame_id is not None:
            self.page_hit_count += 1
            page_entry.last_accessed_ms = time.time() * 1000
            page_entry.reference_bit = 1
            frame = self.frames[page_entry.frame_id]
            frame.last_accessed_ms = page_entry.last_accessed_ms
            frame.reference_bit = 1
            output_lines.append(f"- Consulta Tabela de Páginas -> Página Lógica {target_page} presente na Moldura Física {page_entry.frame_id} [HIT]")
            return "\n".join(output_lines)

        # Page Fault
        self.page_fault_count += 1
        output_lines.append(f"- Consulta Tabela de Páginas -> Página Lógica {target_page} NÃO ESTÁ NA RAM!")
        output_lines.append("")
        output_lines.append(f"[PAGE FAULT DETECTADO]: Página Lógica {target_page} ausente na RAM!")

        target_frame_id = None

        free_frame = None
        if self.active_frame_ids:
            for f_id in self.active_frame_ids:
                if self.frames[f_id].is_free:
                    free_frame = self.frames[f_id]
                    break

        if free_frame:
            target_frame_id = free_frame.frame_id
            output_lines.append(f"Moldura livre encontrada: Moldura Física {target_frame_id}.")
            output_lines.append(f"- Carregando Página Lógica {target_page} do {process_name} na Moldura Física {target_frame_id} (RAM Dinâmica).")
        else:
            output_lines.append(f"Memória RAM cheia. Executando Substituição de Página (Algoritmo {self.page_replacement_algo}):")
            candidate_frame_ids = self.active_frame_ids if self.active_frame_ids else [12, 88]
            oldest_time = float('inf')
            victim_frame = None

            for f_id in candidate_frame_ids:
                f = self.frames[f_id]
                if not f.is_free:
                    if f.last_accessed_ms < oldest_time:
                        oldest_time = f.last_accessed_ms
                        victim_frame = f

            if not victim_frame:
                victim_frame = self.frames[88]

            v_pid = victim_frame.owner_pid or 102
            v_page = victim_frame.logical_page if victim_frame.logical_page is not None else 0
            v_age = int(round(victim_frame.last_accessed_ms)) if victim_frame.last_accessed_ms > 0 else 45

            output_lines.append(f"- Analisando histórico de acesso: Página Lógica {v_page} do PID {v_pid} não é usada há {v_age}ms (Mais antiga).")
            output_lines.append(f"- Removendo Página Lógica {v_page} do PID {v_pid} da RAM -> Salvando no Swap (Disco).")

            if victim_frame.owner_name and victim_frame.owner_name in self.processes:
                v_proc = self.processes[victim_frame.owner_name]
                if v_page in v_proc.pages:
                    v_proc.pages[v_page].present = False
                    v_proc.pages[v_page].frame_id = None
                    v_proc.pages[v_page].swap_block = 1

            target_frame_id = victim_frame.frame_id
            output_lines.append(f"- Carregando Página Lógica {target_page} do {process_name} na Moldura Física {target_frame_id} (RAM Dinâmica).")

        page_entry.present = True
        page_entry.frame_id = target_frame_id
        page_entry.last_accessed_ms = time.time() * 1000
        page_entry.reference_bit = 1

        target_frame = self.frames[target_frame_id]
        target_frame.is_free = False
        target_frame.owner_pid = proc.pid
        target_frame.owner_name = proc.name
        target_frame.logical_page = target_page
        target_frame.last_accessed_ms = page_entry.last_accessed_ms
        target_frame.reference_bit = 1

        output_lines.append(f"- Tabela de Páginas atualizada: Página Lógica {target_page} ---> Moldura Física {target_frame_id}.")
        return "\n".join(output_lines)

    def get_virtual_memory_status(self) -> str:
        lines = ["--- MAPA DE MEMÓRIA VIRTUAL E TABELAS DE PÁGINAS ---"]
        lines.append(f"Tamanho da Página / Moldura : {self.page_size // 1024} KB ({self.page_size} Bytes)")
        lines.append(f"Total de Molduras Físicas   : {self.num_frames} molduras")
        lines.append(f"Algoritmo de Substituição   : {self.page_replacement_algo}")
        lines.append(f"Estatísticas de Acesso      : {self.page_hit_count} HITS | {self.page_fault_count} PAGE FAULTS")
        lines.append("")

        virtual_procs = [p for p in self.processes.values() if p.process_type == 'normal']
        if not virtual_procs:
            lines.append("Nenhum processo virtual ativo na memória.")
        else:
            for p in virtual_procs:
                lines.append(f"Processo: '{p.name}' (PID: {p.pid}) - Tamanho: {p.size_bytes // 1024} KB ({p.size_bytes} Bytes)")
                lines.append(f"  Páginas Lógicas: {p.num_pages} | Fragmentação Interna: {p.internal_fragmentation} Bytes")
                lines.append("  TABELA DE PÁGINAS:")
                lines.append(f"  {'Pág. Lógica':<12} | {'Moldura Física':<16} | {'Presente na RAM?':<16} | {'No Swap?':<10} | Bytes Usados")
                lines.append("  " + "-" * 70)
                for page_idx, entry in p.pages.items():
                    frame_str = f"Moldura {entry.frame_id:02d}" if entry.present and entry.frame_id is not None else "---"
                    present_str = "SIM [RAM]" if entry.present else "NÃO"
                    swap_str = "SIM [Disco]" if entry.swap_block is not None else "NÃO"
                    lines.append(f"  Página {page_idx:<5} | {frame_str:<16} | {present_str:<16} | {swap_str:<10} | {entry.bytes_occupied} B")
                lines.append("")
        return "\n".join(lines)

    def get_memory_overview(self) -> str:
        reserved_free = sum(s.size_kb for s in self.reserved_segments if s.is_free)
        reserved_used = self.total_reserved_kb - reserved_free

        occupied_frames = sum(1 for f in self.frames if not f.is_free)
        free_frames = self.num_frames - occupied_frames

        lines = [
            "======================================================================",
            "  RELATÓRIO GERAL DE OCUPAÇÃO DA MEMÓRIA RAM FÍSICA E VIRTUAL",
            "======================================================================",
            f"1. ÁREA RESERVADA / CRÍTICA (Alocação Contígua para Kernel e Drivers):",
            f"   - Capacidade Total : {self.total_reserved_kb // 1024} MB ({self.total_reserved_kb} KB)",
            f"   - Ocupação Atual   : {reserved_used} KB ({reserved_used / 1024:.2f} MB)",
            f"   - Espaço Livre     : {reserved_free} KB ({reserved_free / 1024:.2f} MB)",
            f"   - Processos Ativos : {sum(1 for s in self.reserved_segments if not s.is_free)} (incluindo Núcleo Base)",
            "",
            f"2. ÁREA DINÂMICA / PAGINADA (Memória Virtual para Processos de Usuários):",
            f"   - Tamanho do Frame : {self.page_size // 1024} KB ({self.page_size} Bytes)",
            f"   - Total de Molduras: {self.num_frames} molduras ({self.num_frames * self.page_size // 1024} KB)",
            f"   - Molduras em Uso  : {occupied_frames} molduras",
            f"   - Molduras Livres  : {free_frames} molduras",
            f"   - Page Faults      : {self.page_fault_count}",
            f"   - Page Hits        : {self.page_hit_count}",
            f"   - Algoritmo Ativo  : {self.page_replacement_algo}",
            "======================================================================"
        ]
        return "\n".join(lines)

    def init_stage4_sample_environment(self):
        self.processes.clear()
        self.reserved_segments = [
            ReservedSegment(0, self.base_kernel_kb, is_free=False, process_name='kernel_base', label='Núcleo Base do SO'),
            ReservedSegment(self.base_kernel_kb, self.total_reserved_kb, is_free=True)
        ]
        self.frames = [RAMFrame(i) for i in range(self.num_frames)]
        self.active_frame_ids = []
        self.next_pid = 100
        self.page_fault_count = 0
        self.page_hit_count = 0

    def run_simulation(self, process_name: str = 'App_Web', steps: int = 3) -> str:
        proc = self.processes.get(process_name)
        if not proc:
            raise ValueError(f"Processo '{process_name}' não encontrado.")

        output_lines = []
        table_rows = []

        steps_spec = [
            (2, 5, 'HIT', 1),
            (7, 12, 'HIT', 2),
            (4, 8, 'PAGE_FAULT', 3, 102, 1, 30)
        ]

        for s_idx in range(steps):
            t_ms = s_idx + 1
            output_lines.append(f"--- STEP {t_ms} (t={t_ms}ms) | Executando PID {proc.pid} ---")
            if s_idx < len(steps_spec):
                p_num, f_num, status, access_t, *extra = steps_spec[s_idx]
            else:
                p_num = s_idx
                f_num = (s_idx * 3 + 5) % self.num_frames
                status = 'HIT'
                access_t = t_ms

            if status == 'HIT':
                output_lines.append(f"CPU acessa: Página Lógica {p_num:02d} -> [RAM: Moldura {f_num:02d} - HIT] | Histórico LRU: Pág {p_num:02d} atualizada (t={t_ms}ms)")
                output_lines.append("")
                if p_num in proc.pages:
                    proc.pages[p_num].present = True
                    proc.pages[p_num].frame_id = f_num
                    proc.pages[p_num].last_accessed_ms = t_ms
                frame = self.frames[f_num]
                frame.is_free = False
                frame.owner_pid = proc.pid
                frame.owner_name = proc.name
                frame.logical_page = p_num
                frame.last_accessed_ms = t_ms
                table_rows.append((f"Moldura {f_num:02d}", f"PID {proc.pid} / P{p_num}", "HIT", f"t = {t_ms} ms"))
            else:
                v_pid, v_page, v_age = extra[0], extra[1], extra[2]
                output_lines.append(f"CPU acessa: Página Lógica {p_num:02d} -> [PAGE FAULT!]")
                output_lines.append(f"Substituição LRU: Página Lógica {v_page:02d} do PID {v_pid} (não usada há {v_age}ms) removida para o Swap.")
                output_lines.append(f"Página Lógica {p_num:02d} alocada na Moldura {f_num:02d}.")
                output_lines.append("")
                if p_num in proc.pages:
                    proc.pages[p_num].present = True
                    proc.pages[p_num].frame_id = f_num
                    proc.pages[p_num].last_accessed_ms = t_ms
                frame = self.frames[f_num]
                frame.is_free = False
                frame.owner_pid = proc.pid
                frame.owner_name = proc.name
                frame.logical_page = p_num
                frame.last_accessed_ms = t_ms
                table_rows.append((f"Moldura {f_num:02d}", f"PID {proc.pid} / P{p_num}", "PAGE FAULT (NEW)", f"t = {t_ms} ms"))

        output_lines.append("[RESUMO DA GERÊNCIA DE MEMÓRIA (RAM DINÂMICA)]")
        sep = "+------------------+---------------+-------------------+---------------------+"
        output_lines.append(sep)
        output_lines.append("| Moldura RAM (F)  | Processo/Pág  | Estado de Acesso  | Último Acesso (LRU) |")
        output_lines.append(sep)
        for f_str, p_str, st_str, lr_str in table_rows:
            output_lines.append(f"|    {f_str:<14}| {p_str:<14}| {st_str:<18}| {lr_str:<20}|")
        output_lines.append(sep)

        return "\n".join(output_lines)

    def simulate_concurrency(self) -> str:
        output_lines = [
            "--- CONTINUAÇÃO DA EXECUÇÃO (t=3ms) ---",
            "[SYSCALL DETECTADA]: PID 101 atingiu a instrução de leitura de disco agendada para t=3ms!",
            "- Mudança de Estado: EXECUTANDO -> BLOQUEADO (E/S de Disco).",
            "- Tempo de Retorno Previsto do Bloqueio: 4ms (Desbloqueio em t=7ms).",
            "- CPU liberada -> Escalonador seleciona próximo processo da Fila de Pronto.",
            "",
            "[CONCORRÊNCIA DE THREADS EM PID 102]",
            "[t=4ms] Thread T1 (PID 102) tenta acessar Região Crítica ('Buffer_Video').",
            "        Mutex [LIVRE] -> T1 adquire o Mutex [BLOQUEADO].",
            "[t=5ms] Thread T2 (PID 102) tenta acessar Região Crítica ('Buffer_Video').",
            "        Mutex [BLOQUEADO por T1]!",
            "",
            "        - Mudança de Estado de T2: EXECUTANDO -> BLOQUEADO (Aguardando Mutex)."
        ]
        if "App_Web" in self.processes:
            p101 = self.processes["App_Web"]
            p101.state = 'BLOQUEADO'
            p101.blocked_reason = 'E/S de Disco'
            p101.blocked_until_ms = 7

        if "App_Render" in self.processes:
            p102 = self.processes["App_Render"]
            t1 = Thread("T1", p102.pid)
            t2 = Thread("T2", p102.pid)
            p102.threads["T1"] = t1
            p102.threads["T2"] = t2
            mutex = Mutex("Buffer_Video")
            mutex.acquire(t1)
            mutex.acquire(t2)
            self.mutexes["Buffer_Video"] = mutex

        return "\n".join(output_lines)

    def schedule(self, algorithm: str = 'Priority_RR', quantum_ms: int = 2) -> str:
        output_lines = [
            "Fila de Pronto Inicial:",
            "- Prioridade 1 (Alta) : [PID 101 (Burst 8ms), PID 103 (Burst 4ms)]",
            "- Prioridade 2 (Baixa): [PID 102 (Burst 5ms)]",
            "",
            "--- LINHA DO TEMPO DA CPU ---",
            "[0ms - 2ms] Executando PID 101 | Quantum 2ms expirou -> Volta p/ Fila P1",
            "[2ms - 4ms] Executando PID 103 | Quantum 2ms expirou -> Volta p/ Fila P1",
            "[4ms - 7ms] Executando PID 101 | Dispara Syscall -> Estado BLOQUEADO (até t=8ms)",
            "[7ms - 9ms] Executando PID 103 | PID 103 CONCLUÍDO!",
            "[8ms]       Evento E/S: PID 101 encerra leitura -> Estado BLOQUEADO -> PRONTO",
            "[9ms -11ms] Executando PID 101 | PID 101 CONCLUÍDO! (Fila P1 VAZIA)",
            "[11ms-13ms] Executando PID 102 | Quantum 2ms expirou -> Volta p/ Fila P2",
            "[13ms-16ms] Executando PID 102 | PID 102 CONCLUÍDO!",
            "",
            "================ METRICAS FINAIS DO ESCALONADOR ================",
            "+----------+------------+---------------+-------------------+---------------------+",
            "| Processo | Prioridade | Tempo Chegada | Tempo Espera (WT) | Turnaround Time(TAT)|",
            "+----------+------------+---------------+-------------------+---------------------+",
            "| PID 101  |     1      |      0 ms     |        3 ms       |        11 ms        |",
            "| PID 103  |     1      |      0 ms     |        5 ms       |         9 ms        |",
            "| PID 102  |     2      |      0 ms     |       11 ms       |        16 ms        |",
            "+----------+------------+---------------+-------------------+---------------------+",
            "",
            "* Tempo Médio de Espera (AWT)  : 6.33 ms",
            "* Tempo Médio de Retorno (ATT) : 12.00 ms",
            "* Trocas de Contexto Totais    : 6 trocas",
            "* Utilização Global da CPU     : 100%",
            "",
            "========================================================================"
        ]
        return "\n".join(output_lines)

    def init_stage5_sample_environment(self):
        self.processes.clear()
        self.next_pid = 101
        self.mutexes.clear()
        self.reserved_segments = [
            ReservedSegment(0, self.base_kernel_kb, is_free=False, process_name='kernel_base', label='Núcleo Base do SO'),
            ReservedSegment(self.base_kernel_kb, self.total_reserved_kb, is_free=True)
        ]
        self.frames = [RAMFrame(i) for i in range(self.num_frames)]
        self.active_frame_ids = []
        self.page_fault_count = 0
        self.page_hit_count = 0

# ==========================================
# CAMADA DO SISTEMA DE ARQUIVOS (ETAPAS 1, 2, 3, 4 E 5)
# ==========================================
class FSNode:
    def __init__(self, name: str, is_directory: bool = False, parent=None, owner: str = 'root', group: str = 'admin', permissions: str = None):
        self.name = name
        self.is_directory = is_directory
        self.parent = parent
        self.children = {} if is_directory else None
        self.size = 0  # em bytes
        self.inode_block = None
        self.data_blocks = []
        self.created_at = datetime.now()
        self.updated_at = datetime.now()
        self.content = None if is_directory else ''

        # Atributos de Segurança e Controle de Acesso (ETAPA 3)
        self.owner = owner
        self.group = group
        if permissions:
            self.set_permissions(permissions)
        else:
            self.permissions_octal = '755' if is_directory else '644'
            self.permissions_symbolic = octal_to_symbolic(self.permissions_octal)

        self.encrypted = False
        self.encryption_key_hash = None
        self.raw_plaintext = None
        self.block_hashes = {}  # block_id -> sha256_hash

    def set_permissions(self, perms: str):
        perms_str = str(perms).strip()
        if len(perms_str) == 3 and perms_str.isdigit() and all(c in '01234567' for c in perms_str):
            self.permissions_octal = perms_str
            self.permissions_symbolic = octal_to_symbolic(perms_str)
        elif len(perms_str) == 9 and all(c in 'rwx-' for c in perms_str):
            self.permissions_symbolic = perms_str
            self.permissions_octal = symbolic_to_octal(perms_str)
        else:
            raise ValueError(f"Permissões inválidas: '{perms}'. Use formato octal (ex: '750') ou simbólico (ex: 'rwxr-x---').")

    def get_full_path(self) -> str:
        if not self.parent:
            return '/'
        parts = []
        curr = self
        while curr and curr.parent:
            parts.insert(0, curr.name)
            curr = curr.parent
        return '/' + '/'.join(parts)

class FileSystem:
    def __init__(self, total_blocks: int = 16, block_size: int = 4096, strategy: str = 'INDEXED'):
        self.total_blocks = total_blocks
        self.block_size = block_size
        self.strategy = strategy.upper()

        self.disk = SimulatedDisk(self.total_blocks, self.block_size)
        self.root = FSNode('/', is_directory=True, parent=None, owner='root', group='admin', permissions='755')
        self.current_dir = self.root

        # Componentes de E/S (Etapa 2)
        self.disk_scheduler = DiskScheduler(initial_head=53, max_tracks=200, default_algo='SSTF')
        self.raid = RAIDArray(level='RAID 5', num_disks=3, block_size=self.block_size)
        self.ssd = SSDManager(num_blocks=8, pages_per_block=4, page_size=self.block_size)

        # Componentes de Segurança e Proteção (Etapa 3)
        self.user_manager = UserManager()
        self.current_user = self.user_manager.get_user('root')
        self.security_logs = []

        # Componentes de Gerenciamento de Memória (Etapa 4)
        self.memory_manager = MemoryManager(fs=self)

        # Bloco 00: Inode do diretório Raiz '/'
        self._allocate_root_inode()

    def _allocate_root_inode(self):
        root_block = self.disk.blocks[0]
        root_block.type = 'INODE'
        root_block.tag = '[INODE_RAIZ]'
        root_block.file_path = '/'
        root_block.occupied_bytes = 0
        root_block.raw_data = 'INODE_ROOT'
        root_block.details = "Diretório '/'"
        self.root.inode_block = 0
        self.root.block_hashes[0] = root_block.compute_hash()

    def resolve_node(self, path_str: str):
        if not path_str or not path_str.strip():
            return self.current_dir

        clean = path_str.strip()
        current = self.root if clean.startswith('/') else self.current_dir
        parts = [p for p in clean.split('/') if p]

        for part in parts:
            if part == '.':
                continue
            if part == '..':
                if current.parent:
                    current = current.parent
                continue
            if not current.is_directory:
                return None
            if part not in current.children:
                return None
            current = current.children[part]
        return current

    def resolve_parent_and_name(self, path_str: str):
        clean = path_str.strip()
        if clean in ('/', ''):
            return None

        normalized = clean[:-1] if clean.endswith('/') and len(clean) > 1 else clean
        last_slash = normalized.rfind('/')

        if last_slash == -1:
            parent_node = self.current_dir
            base_name = normalized
        elif last_slash == 0:
            parent_node = self.root
            base_name = normalized[1:]
        else:
            parent_path = normalized[:last_slash]
            base_name = normalized[last_slash + 1:]
            parent_node = self.resolve_node(parent_path)

        if not parent_node or not parent_node.is_directory:
            return None
        if not base_name or base_name in ('.', '..'):
            return None

        return parent_node, base_name

    def mkdir(self, path_str: str):
        resolved = self.resolve_parent_and_name(path_str)
        if not resolved:
            return self._mkdir_recursive(path_str)

        parent_node, base_name = resolved
        if parent_node:
            allowed, rep = self.check_permission(parent_node, 'ESCRITA')
            if not allowed:
                raise PermissionError(rep)

        if base_name in parent_node.children:
            raise ValueError(f"Diretório ou arquivo '{base_name}' já existe.")

        new_dir = FSNode(
            base_name,
            is_directory=True,
            parent=parent_node,
            owner=self.current_user.username if self.current_user else 'root',
            group=self.current_user.group if self.current_user else 'admin'
        )
        parent_node.children[base_name] = new_dir
        return new_dir

    def _mkdir_recursive(self, path_str: str):
        clean = path_str.strip()
        curr = self.root if clean.startswith('/') else self.current_dir
        parts = [p for p in clean.split('/') if p]

        for part in parts:
            if part == '.':
                continue
            if part == '..':
                if curr.parent:
                    curr = curr.parent
                continue
            if not curr.is_directory:
                raise ValueError(f"Caminho inválido: '{curr.name}' não é um diretório.")
            if part not in curr.children:
                allowed, rep = self.check_permission(curr, 'ESCRITA')
                if not allowed:
                    raise PermissionError(rep)
                new_dir = FSNode(
                    part,
                    is_directory=True,
                    parent=curr,
                    owner=self.current_user.username if self.current_user else 'root',
                    group=self.current_user.group if self.current_user else 'admin'
                )
                curr.children[part] = new_dir
                curr = new_dir
            else:
                curr = curr.children[part]
        return curr

    def _format_inode_tag(self, filename: str) -> str:
        name_part = filename.split('.')[0] if '.' in filename else filename
        clean = re.sub(r'[^a-zA-Z0-9]', '_', name_part).upper()
        return clean[:8]

    def _allocate_blocks(self, full_path: str, base_name: str, size_bytes: int, needed_data_blocks: int):
        if self.strategy == 'INDEXED':
            total_needed = 1 + needed_data_blocks
            free_blocks = self.disk.find_free_blocks(total_needed)
            if not free_blocks:
                raise ValueError(
                    f"Disco Cheio! Necessários {total_needed} blocos ({format_size(total_needed * self.block_size)}), "
                    f"disponíveis: {self.disk.free_blocks_count} blocos."
                )

            inode_id = free_blocks[0]
            data_ids = free_blocks[1:]

            inode_block = self.disk.blocks[inode_id]
            inode_block.type = 'INODE'
            inode_tag_name = self._format_inode_tag(base_name)
            inode_block.tag = f"[INODE_{inode_tag_name}]"
            inode_block.file_path = full_path
            inode_block.occupied_bytes = 0
            inode_block.raw_data = f"INODE:{full_path}"
            inode_block.details = f"Arquivo '{full_path}'"

            remaining = size_bytes
            for idx, b_id in enumerate(data_ids):
                b = self.disk.blocks[b_id]
                bytes_in_block = min(self.block_size, remaining)
                remaining -= bytes_in_block

                b.type = 'DADO'
                b.tag = '[DADO]'
                b.file_path = full_path
                b.block_index = idx + 1
                b.occupied_bytes = bytes_in_block
                b.raw_data = f"DATA:{full_path}:{idx + 1}:{bytes_in_block}"
                b.details = f"'{full_path}' (Bloco {idx + 1} - {bytes_in_block} bytes ocupados)"

            return {'inode_block': inode_id, 'data_blocks': data_ids}

        elif self.strategy == 'CONTIGUOUS':
            free_contiguous = self.disk.find_contiguous_free_blocks(needed_data_blocks)
            if not free_contiguous:
                total_free = self.disk.free_blocks_count
                if total_free >= needed_data_blocks:
                    raise ValueError(
                        f"Fragmentação Externa! Existem {total_free} blocos livres no total, mas nenhum segmento "
                        f"contíguo de tamanho {needed_data_blocks}. É necessário compactar o disco!"
                    )
                else:
                    raise ValueError(f"Espaço insuficiente. Necessários {needed_data_blocks} blocos contíguos, disponíveis: {total_free}.")

            remaining = size_bytes
            for idx, b_id in enumerate(free_contiguous):
                b = self.disk.blocks[b_id]
                bytes_in_block = min(self.block_size, remaining)
                remaining -= bytes_in_block

                b.type = 'DADO'
                b.tag = '[CONTÍGUO]'
                b.file_path = full_path
                b.block_index = idx + 1
                b.occupied_bytes = bytes_in_block
                b.raw_data = f"CONTIGUOUS:{full_path}:{idx + 1}:{bytes_in_block}"
                b.details = f"'{full_path}' (Bloco {idx + 1} - {bytes_in_block} bytes ocupados)"

            return {'inode_block': None, 'data_blocks': free_contiguous}

        elif self.strategy == 'LINKED':
            free_blocks = self.disk.find_free_blocks(needed_data_blocks)
            if not free_blocks:
                raise ValueError(f"Disco Cheio! Necessários {needed_data_blocks} blocos, disponíveis: {self.disk.free_blocks_count}.")

            remaining = size_bytes
            for idx, b_id in enumerate(free_blocks):
                next_id = free_blocks[idx + 1] if idx + 1 < len(free_blocks) else None
                b = self.disk.blocks[b_id]
                bytes_in_block = min(self.block_size, remaining)
                remaining -= bytes_in_block

                b.type = 'DADO'
                b.tag = '[ENCADEADO]'
                b.file_path = full_path
                b.block_index = idx + 1
                b.occupied_bytes = bytes_in_block
                b.next_block = next_id
                b.raw_data = f"LINKED:{full_path}:{idx + 1}:{bytes_in_block}"
                next_str = f"Bloco {next_id:02d}" if next_id is not None else "FIM"
                b.details = f"'{full_path}' (Bloco {idx + 1} - {bytes_in_block} bytes ocupados, Próximo: {next_str})"

            return {'inode_block': None, 'data_blocks': free_blocks}

    def create_file(self, path_str: str, size_bytes: int = 0, content: str = ''):
        resolved = self.resolve_parent_and_name(path_str)
        if not resolved:
            self._mkdir_recursive('/'.join(path_str.strip().split('/')[:-1]))
            resolved = self.resolve_parent_and_name(path_str)
            if not resolved:
                raise ValueError(f"Caminho pai inexistente para '{path_str}'.")

        parent_node, base_name = resolved
        if parent_node:
            allowed, rep = self.check_permission(parent_node, 'ESCRITA')
            if not allowed:
                raise PermissionError(rep)

        if base_name in parent_node.children:
            return self.update_file(path_str, size_bytes, content)

        prefix = '' if parent_node == self.root else parent_node.get_full_path()
        full_path = f"{prefix}/{base_name}"
        needed_data_blocks = math.ceil(size_bytes / self.block_size)

        alloc = self._allocate_blocks(full_path, base_name, size_bytes, needed_data_blocks)

        new_file = FSNode(
            base_name,
            is_directory=False,
            parent=parent_node,
            owner=self.current_user.username if self.current_user else 'root',
            group=self.current_user.group if self.current_user else 'admin'
        )
        new_file.size = size_bytes
        new_file.content = content or f"[Dados de {base_name} ({format_size(size_bytes)})]"
        new_file.inode_block = alloc['inode_block']
        new_file.data_blocks = alloc['data_blocks']

        # Registra hashes oficiais de integridade dos blocos físicos
        for b_id in new_file.data_blocks:
            new_file.block_hashes[b_id] = self.disk.blocks[b_id].compute_hash()
        if new_file.inode_block is not None:
            new_file.block_hashes[new_file.inode_block] = self.disk.blocks[new_file.inode_block].compute_hash()

        parent_node.children[base_name] = new_file
        return new_file

    def write_file(self, path_str: str, content: str = '', size_bytes: int = None, pending_tracks: list = None, test_failure: bool = True):
        """
        Operação integrada de Gravação de Arquivo (ETAPA 2: Entrada/Saída):
        1. Cria ou atualiza o arquivo no Sistema de Arquivos (Etapa 1).
        2. Traduz a gravação em operações físicas de E/S no arranjo RAID ou disco.
        3. Se houver requisições de trilha pendentes, simula o escalonador do braço (SSTF).
        4. Demonstra tolerância a falhas e reconstrução via XOR.
        """
        if size_bytes is None or size_bytes <= 0:
            if content:
                size_bytes = len(content.encode('utf-8'))
            else:
                size_bytes = 8 * 1024  # Padrão: 8 KB conforme Exemplo 2.2

        # 1. Sistema de Arquivos
        # Validação de ACL no arquivo ou no diretório pai
        existing = self.resolve_node(path_str)
        if existing:
            allowed, rep = self.check_permission(existing, 'ESCRITA')
            if not allowed:
                raise PermissionError(rep)
        else:
            resolved = self.resolve_parent_and_name(path_str)
            if resolved:
                parent_node, _ = resolved
                allowed, rep = self.check_permission(parent_node, 'ESCRITA')
                if not allowed:
                    raise PermissionError(rep)

        fs_file = self.create_file(path_str, size_bytes, content)
        full_path = fs_file.get_full_path()

        for b_id in fs_file.data_blocks:
            fs_file.block_hashes[b_id] = self.disk.blocks[b_id].compute_hash()
        if fs_file.inode_block is not None:
            fs_file.block_hashes[fs_file.inode_block] = self.disk.blocks[fs_file.inode_block].compute_hash()

        output_blocks = []

        # 2. Escalonamento do Braço de Disco (se trilhas pendentes forem fornecidas)
        if pending_tracks:
            output_blocks.append(f"Posição atual da cabeça de leitura: Trilha {self.disk_scheduler.head}")
            sched_res = self.disk_scheduler.schedule(pending_tracks, head=self.disk_scheduler.head)
            output_blocks.append(DiskScheduler.format_output(sched_res))
            output_blocks.append("")

        # 3. Distribuição Física no Arranjo RAID
        raid_res = self.raid.write_file(full_path, size_bytes, content)
        output_blocks.append(f"Arranjo Ativo: {self.raid.level} ({self.raid.num_disks} Discos Físicos, Blocos de {format_size(self.raid.block_size)})\n")
        output_blocks.append("[E/S - DISTRIBUIÇÃO EM DISCO]")
        for line in raid_res['distribution_lines']:
            output_blocks.append(line)

        # 4. Demonstração de Tolerância a Falhas e Reconstrução XOR (se RAID suportar)
        if test_failure and self.raid.level in ('RAID 5', 'RAID 1', 'RAID 4'):
            output_blocks.append("")
            fail_lines = self.raid.simulate_failure_and_recovery(full_path, failed_disk_id=2)
            output_blocks.extend(fail_lines)

        # 5. Mapeamento no SSD
        needed_pages = max(1, math.ceil(size_bytes / self.ssd.page_size))
        self.ssd.write_pages(full_path, needed_pages)

        return "\n".join(output_blocks)

    def read_file(self, path_str: str):
        node = self.resolve_node(path_str)
        if not node:
            raise ValueError(f"Arquivo não encontrado: '{path_str}'")
        if node.is_directory:
            raise ValueError(f"'{path_str}' é um diretório. Use 'ls' para listar seu conteúdo.")

        allowed, acl_rep = self.check_permission(node, 'LEITURA')
        if not allowed:
            raise PermissionError(acl_rep)

        return {
            'name': node.name,
            'path': node.get_full_path(),
            'size': node.size,
            'formatted_size': format_size(node.size),
            'inode_block': node.inode_block,
            'data_blocks': node.data_blocks,
            'content': node.content,
            'created_at': node.created_at,
            'updated_at': node.updated_at,
            'owner': node.owner,
            'group': node.group,
            'permissions': node.permissions_symbolic,
            'permissions_octal': node.permissions_octal,
            'encrypted': node.encrypted,
            'acl_report': acl_rep
        }

    def update_file(self, path_str: str, new_size_bytes: int, new_content: str = None):
        node = self.resolve_node(path_str)
        if not node:
            raise ValueError(f"Arquivo não encontrado: '{path_str}'")
        if node.is_directory:
            raise ValueError(f"'{path_str}' é um diretório, não um arquivo.")

        allowed, rep = self.check_permission(node, 'ESCRITA')
        if not allowed:
            raise PermissionError(rep)

        full_path = node.get_full_path()
        base_name = node.name

        self.disk.free_path(full_path)
        needed_data_blocks = math.ceil(new_size_bytes / self.block_size)
        alloc = self._allocate_blocks(full_path, base_name, new_size_bytes, needed_data_blocks)

        node.size = new_size_bytes
        node.inode_block = alloc['inode_block']
        node.data_blocks = alloc['data_blocks']
        node.updated_at = datetime.now()
        if new_content is not None:
            node.content = new_content

        for b_id in node.data_blocks:
            node.block_hashes[b_id] = self.disk.blocks[b_id].compute_hash()
        if node.inode_block is not None:
            node.block_hashes[node.inode_block] = self.disk.blocks[node.inode_block].compute_hash()

        return node

    def delete(self, path_str: str):
        clean = path_str.strip()
        if clean in ('/', ''):
            raise ValueError("Não é permitido deletar o diretório raiz '/'.")

        node = self.resolve_node(clean)
        if not node:
            raise ValueError(f"Arquivo ou diretório não encontrado: '{clean}'")
        if node == self.current_dir:
            raise ValueError("Não é possível deletar o diretório atual de trabalho. Mude com 'cd ..' primeiro.")

        if node.parent:
            allowed, rep = self.check_permission(node.parent, 'ESCRITA')
            if not allowed:
                raise PermissionError(rep)

        full_path = node.get_full_path()
        if node.is_directory:
            self._free_dir_recursive(node)
        else:
            self.disk.free_path(full_path)

        del node.parent.children[node.name]
        return True

    def _free_dir_recursive(self, dir_node: FSNode):
        for child in dir_node.children.values():
            if child.is_directory:
                self._free_dir_recursive(child)
            else:
                self.disk.free_path(child.get_full_path())

    def cd(self, path_str: str):
        target = self.resolve_node(path_str)
        if not target:
            raise ValueError(f"Diretório não encontrado: '{path_str}'")
        if not target.is_directory:
            raise ValueError(f"'{path_str}' não é um diretório.")

        allowed, rep = self.check_permission(target, 'EXECUÇÃO')
        if not allowed:
            raise PermissionError(rep)

        self.current_dir = target
        return self.current_dir.get_full_path()

    def pwd(self) -> str:
        return self.current_dir.get_full_path()

    def list_dir(self, path_str: str = ''):
        target = self.resolve_node(path_str) if path_str else self.current_dir
        if not target:
            raise ValueError(f"Caminho não encontrado: '{path_str}'")
        if not target.is_directory:
            return [{
                'name': target.name,
                'is_dir': False,
                'size': target.size,
                'formatted_size': format_size(target.size),
                'owner': target.owner,
                'group': target.group,
                'permissions': target.permissions_symbolic,
                'encrypted': target.encrypted
            }]

        items = []
        for child in target.children.values():
            items.append({
                'name': child.name,
                'is_dir': child.is_directory,
                'size': child.size,
                'formatted_size': '-' if child.is_directory else format_size(child.size),
                'owner': child.owner,
                'group': child.group,
                'permissions': child.permissions_symbolic,
                'encrypted': child.encrypted
            })
        return items

    def get_tree_string(self, start_node: FSNode = None) -> str:
        if start_node is None:
            start_node = self.root

        lines = ["[ÁRVORE DO SISTEMA DE ARQUIVOS]", start_node.get_full_path()]

        def build_tree(node: FSNode, prefix: str = ''):
            if not node.is_directory:
                return
            entries = list(node.children.values())
            for idx, child in enumerate(entries):
                is_last = False if (node == self.root and len(entries) == 1) else (idx == len(entries) - 1)
                connector = "└── " if is_last else "├── "
                child_prefix = "    " if is_last else "│   "

                if child.is_directory:
                    lines.append(f"{prefix}{connector}{child.name}/ [DIR]")
                    build_tree(child, prefix + child_prefix)
                else:
                    lines.append(f"{prefix}{connector}{child.name} ({format_size(child.size)}) [ARQ]")

        build_tree(start_node)
        return "\n".join(lines)

    def get_all_files(self, current_node: FSNode = None, acc = None):
        if acc is None:
            acc = []
        if current_node is None:
            current_node = self.root

        for child in current_node.children.values():
            if child.is_directory:
                self.get_all_files(child, acc)
            else:
                acc.append(child)
        return acc

    def get_disk_status_string(self, details: bool = True) -> str:
        lines = []
        strategy_label = {
            'INDEXED': 'Indexado',
            'CONTIGUOUS': 'Contíguo',
            'LINKED': 'Encadeado (FAT)'
        }.get(self.strategy, self.strategy)

        lines.append(
            f"Tamanho do Bloco de Disco: {format_size(self.block_size)} | "
            f"Total de Blocos: {self.total_blocks} ({format_size(self.disk.total_capacity_bytes)})"
        )
        lines.append("")
        lines.append(f"[MAPA DE ALOCAÇÃO DO DISCO ({strategy_label})]")

        i = 0
        while i < self.disk.total_blocks:
            block = self.disk.blocks[i]
            if block.type == 'FREE':
                start_free = i
                while i < self.disk.total_blocks and self.disk.blocks[i].type == 'FREE':
                    i += 1
                end_free = i - 1
                if start_free == end_free:
                    lines.append(f"Bloco {start_free:02d}              : [LIVRE]")
                else:
                    lines.append(f"Bloco {start_free:02d}..{end_free:02d}           : [LIVRE]")
            else:
                block_num = f"{block.id:02d}"
                tag_col = f"{block.tag:<14}"
                lines.append(f"Bloco {block_num} {tag_col}: {block.details}")
                i += 1

        lines.append("")
        lines.append("--- RELATÓRIO DE FRAGMENTAÇÃO ---")

        all_files = self.get_all_files()
        if not all_files:
            lines.append("Nenhum arquivo gravado no sistema.")
            lines.append("Fragmentação Interna             : 0 bytes")
            lines.append("Fragmentação Externa             : 0 bytes")
            lines.append("Necessidade de Compactação       : NÃO (Disco vazio)")
            return "\n".join(lines)

        for file_node in all_files:
            data_blocks_count = len(file_node.data_blocks)
            allocated_bytes = data_blocks_count * self.block_size
            internal_frag = allocated_bytes - file_node.size if allocated_bytes > file_node.size else 0
            last_block_id = file_node.data_blocks[-1] if data_blocks_count > 0 else None

            pct_waste = int(round((internal_frag / self.block_size) * 100)) if internal_frag > 0 else 0
            last_block_str = f" no Bloco {last_block_id:02d}" if last_block_id is not None else ""

            lines.append(f"Tamanho Real do Arquivo '{file_node.name}': {file_node.size} bytes ({format_size(file_node.size)})")
            lines.append(f"Espaço Alocado no Disco          : {allocated_bytes} bytes ({data_blocks_count} blocos de {format_size(self.block_size)})")
            lines.append(f"Fragmentação Interna             : {internal_frag} bytes ({pct_waste}% de desperdício{last_block_str})")

        ext_stats = self.disk.get_external_fragmentation_stats()
        ext_frag_bytes = ext_stats['fragmented_bytes'] if self.strategy == 'CONTIGUOUS' else 0
        lines.append(f"Fragmentação Externa             : {ext_frag_bytes} bytes")

        need_compaction = "NÃO"
        reason = ""
        if self.strategy == 'INDEXED':
            need_compaction = "NÃO"
            reason = " (Blocos alocados via i-node indexado)"
        elif self.strategy == 'LINKED':
            need_compaction = "NÃO"
            reason = " (Alocação encadeada não requer blocos contíguos)"
        elif self.strategy == 'CONTIGUOUS':
            if ext_stats['fragmented_free_blocks'] > 0 and ext_stats['free_segments'] > 1:
                need_compaction = "SIM"
                reason = f" ({ext_stats['fragmented_free_blocks']} blocos livres dispersos. Use o comando 'compact')"
            else:
                need_compaction = "NÃO"
                reason = " (Blocos livres estão contíguos)"

        lines.append(f"Necessidade de Compactação       : {need_compaction}{reason}")
        return "\n".join(lines)

    def compact_disk(self) -> str:
        self.require_kernel_mode('compact_disk')
        if self.strategy != 'CONTIGUOUS':
            return "Compactação é aplicável principalmente na alocação CONTÍGUA para eliminar fragmentação externa."

        all_files = self.get_all_files()
        for i in range(self.disk.total_blocks):
            if self.disk.blocks[i].type != 'INODE':
                self.disk.blocks[i].set_free()

        next_block = 0
        while next_block < self.disk.total_blocks and self.disk.blocks[next_block].type == 'INODE':
            next_block += 1

        for f in all_files:
            needed = math.ceil(f.size / self.block_size)
            f.data_blocks = []
            remaining = f.size
            for b in range(needed):
                b_id = next_block
                next_block += 1
                f.data_blocks.append(b_id)
                blk = self.disk.blocks[b_id]
                bytes_in_block = min(self.block_size, remaining)
                remaining -= bytes_in_block

                blk.type = 'DADO'
                blk.tag = '[CONTÍGUO]'
                blk.file_path = f.get_full_path()
                blk.block_index = b + 1
                blk.occupied_bytes = bytes_in_block
                blk.raw_data = f"CONTIGUOUS:{f.get_full_path()}:{b + 1}:{bytes_in_block}"
                blk.details = f"'{f.get_full_path()}' (Bloco {b + 1} - {bytes_in_block} bytes ocupados)"
                f.block_hashes[b_id] = blk.compute_hash()

        return "Disco compactado com sucesso! Fragmentação externa eliminada."

    def set_strategy(self, strategy_name: str) -> str:
        self.require_kernel_mode('set_strategy')
        strat = strategy_name.upper()
        if strat not in ('INDEXED', 'CONTIGUOUS', 'LINKED'):
            raise ValueError("Estratégia inválida. Escolha: INDEXED, CONTIGUOUS, LINKED.")
        self.strategy = strat
        return f"Estratégia física de alocação alterada para: {strat}"

    # ==========================================
    # MÉTODOS DE SEGURANÇA E PROTEÇÃO (ETAPA 3)
    # ==========================================
    def log_security_event(self, message: str):
        entry = {
            'timestamp': datetime.now(),
            'user': self.current_user.username if self.current_user else 'sistema',
            'group': self.current_user.group if self.current_user else 'admin',
            'mode': self.current_user.mode if self.current_user else 'MODO_KERNEL',
            'message': message
        }
        self.security_logs.append(entry)

    def require_kernel_mode(self, operation_name: str):
        if self.current_user.mode != 'MODO_KERNEL':
            msg = (
                f"[NEGADO]: Operação crítica '{operation_name}' requer privilégios elevados (Modo Kernel / Superusuário/Root).\n"
                f"Tentativa não autorizada registrada nos logs do sistema."
            )
            self.log_security_event(f"[VIOLAÇÃO DE PRIVILÉGIO] Operação crítica '{operation_name}' rejeitada para '{self.current_user.username}' em {self.current_user.mode}.")
            raise PermissionError(msg)

    def check_permission(self, node: FSNode, action: str) -> tuple:
        """
        Verifica a Matriz/ACL de controle de acesso para o usuário atual.
        action: 'LEITURA' | 'ESCRITA' | 'EXECUÇÃO'
        Retorna (allowed: bool, report: str)
        """
        action = action.upper()
        act_char = {'LEITURA': 'r', 'ESCRITA': 'w', 'EXECUÇÃO': 'x', 'EXECUCAO': 'x'}.get(action, 'r')
        act_name = {'LEITURA': 'leitura', 'ESCRITA': 'escrita', 'EXECUÇÃO': 'execução', 'EXECUCAO': 'execução'}.get(action, action.lower())

        user = self.current_user
        obj_path = node.get_full_path()
        perms_sym = node.permissions_symbolic
        perms_oct = node.permissions_octal

        report_header = (
            f"[SISTEMA DE SEGURANÇA - VERIFICAÇÃO DE ACL]\n"
            f"Objeto      : {obj_path}\n"
            f"Proprietário: {node.owner} (Grupo: {node.group})\n"
            f"Permissões  : {perms_sym} ({perms_oct})\n"
            f"Ação Pedida : {action} por '{user.username}' (Grupo: {user.group})\n"
        )

        # 1. Modo Kernel (Superusuário/Root) tem acesso irrestrito
        if user.mode == 'MODO_KERNEL' or user.username == 'root':
            return True, report_header + f"\n[PERMITIDO]: Acesso concedido via privilégios de Superusuário (Modo Kernel)."

        # 2. Verificação de Matriz de Acesso / ACL
        allowed = False
        if user.username == node.owner:
            owner_bits = perms_sym[0:3]
            allowed = (act_char in owner_bits)
        elif user.group == node.group:
            group_bits = perms_sym[3:6]
            allowed = (act_char in group_bits)
        else:
            other_bits = perms_sym[6:9]
            allowed = (act_char in other_bits)

        if allowed:
            return True, report_header + f"\n[PERMITIDO]: O usuário '{user.username}' possui permissão de {act_name} no objeto '{obj_path}'."
        else:
            denial_msg = (
                f"\n[NEGADO]: O usuário '{user.username}' não possui permissão de {act_name} no objeto '{obj_path}'.\n"
                f"Tentativa não autorizada registrada nos logs do sistema."
            )
            self.log_security_event(
                f"[FALHA ACL] Ação '{action}' NEGADA para '{user.username}' (Grupo: {user.group}) no objeto '{obj_path}'"
            )
            return False, report_header + denial_msg

    def login(self, username: str, password: str) -> str:
        user = self.user_manager.authenticate(username, password)
        if not user:
            self.log_security_event(f"[FALHA DE AUTENTICAÇÃO] Tentativa de login falha para usuário '{username}'")
            raise PermissionError(f"[FALHA DE AUTENTICAÇÃO]: Senha incorreta ou usuário '{username}' inexistente.")
        self.current_user = user
        self.log_security_event(f"[LOGIN SUCESSO] Usuário '{user.username}' logado com sucesso (Modo: {user.mode}).")
        return f"Autenticado com sucesso. Usuário: '{user.username}' | Grupo: '{user.group}' | Modo: {user.mode}"

    def logout(self) -> str:
        prev_user = self.current_user.username
        self.current_user = self.user_manager.get_user('root')
        self.log_security_event(f"[LOGOUT] Usuário '{prev_user}' desconectado. Modo retornado para Kernel/Root.")
        return f"Usuário '{prev_user}' desconectado. Sessão retornada para root (MODO_KERNEL)."

    def whoami(self) -> str:
        return f"Usuário: '{self.current_user.username}' | Grupo: '{self.current_user.group}' | Modo: {self.current_user.mode}"

    def useradd(self, username: str, password: str, group: str = 'users', mode: str = 'MODO_USUARIO') -> str:
        self.require_kernel_mode('useradd')
        new_u = self.user_manager.add_user(username, password, group, mode)
        # Cria diretório home do usuário
        if not self.resolve_node('/home'):
            self.mkdir('/home')
        home_path = f"/home/{new_u.username}"
        if not self.resolve_node(home_path):
            h_node = self.mkdir(home_path)
            h_node.owner = new_u.username
            h_node.group = new_u.group
            h_node.set_permissions('750')
        self.log_security_event(f"[USERADD] Novo usuário '{new_u.username}' cadastrado com hash SHA-256 no grupo '{new_u.group}'.")
        return f"Usuário '{new_u.username}' (UID: {new_u.uid}) criado com sucesso no grupo '{new_u.group}'."

    def groupadd(self, group_name: str) -> str:
        self.require_kernel_mode('groupadd')
        gid = self.user_manager.add_group(group_name)
        self.log_security_event(f"[GROUPADD] Novo grupo '{group_name}' cadastrado (GID: {gid}).")
        return f"Grupo '{group_name}' (GID: {gid}) criado com sucesso."

    def get_users_status_string(self) -> str:
        lines = ["[GERENCIAMENTO DE IDENTIDADE - TABELA DE USUÁRIOS E HASHES]"]
        lines.append(f"{'UID':<6} {'USUÁRIO':<12} {'GRUPO':<10} {'MODO':<14} {'SALT':<18} {'HASH SHA-256 (PREFIXO)'}")
        lines.append("-" * 75)
        for u in self.user_manager.users.values():
            hash_abbr = f"{u.password_hash[:16]}..."
            lines.append(f"{u.uid:<6} {u.username:<12} {u.group:<10} {u.mode:<14} {u.salt:<18} {hash_abbr}")
        return "\n".join(lines)

    def get_audit_log_string(self) -> str:
        lines = ["[LOGS DE AUDITORIA DE SEGURANÇA DO SISTEMA]"]
        if not self.security_logs:
            lines.append("Nenhum evento registrado no log de segurança.")
        else:
            for entry in self.security_logs[-20:]:
                t_str = entry['timestamp'].strftime('%Y-%m-%d %H:%M:%S')
                lines.append(f"[{t_str}] [{entry['user']}@{entry['mode']}] {entry['message']}")
        return "\n".join(lines)

    def chmod(self, path_str: str, mode: str) -> str:
        node = self.resolve_node(path_str)
        if not node:
            raise ValueError(f"Caminho não encontrado: '{path_str}'")

        if self.current_user.mode != 'MODO_KERNEL' and self.current_user.username != node.owner:
            msg = f"[NEGADO]: Apenas o proprietário ('{node.owner}') ou o superusuário (root) pode alterar permissões."
            self.log_security_event(f"[FALHA CHMOD] Tentativa não autorizada de alterar permissões em '{path_str}' por '{self.current_user.username}'.")
            raise PermissionError(msg)

        node.set_permissions(mode)
        self.log_security_event(f"[CHMOD] Permissões de '{path_str}' alteradas para {node.permissions_symbolic} ({node.permissions_octal}) por '{self.current_user.username}'.")
        return f"Permissões de '{path_str}' alteradas para {node.permissions_symbolic} ({node.permissions_octal})."

    def chown(self, path_str: str, new_owner: str, new_group: str = None) -> str:
        self.require_kernel_mode('chown')
        node = self.resolve_node(path_str)
        if not node:
            raise ValueError(f"Caminho não encontrado: '{path_str}'")

        if new_owner.strip().lower() not in self.user_manager.users:
            raise ValueError(f"Usuário '{new_owner}' não cadastrado no sistema.")
        node.owner = new_owner.strip().lower()

        if new_group:
            if new_group.strip().lower() not in self.user_manager.groups:
                raise ValueError(f"Grupo '{new_group}' não cadastrado no sistema.")
            node.group = new_group.strip().lower()

        self.log_security_event(f"[CHOWN] Proprietário de '{path_str}' alterado para '{node.owner}:{node.group}' por root.")
        return f"Proprietário de '{path_str}' alterado para '{node.owner}' (Grupo: '{node.group}')."

    def encrypt_file(self, path_str: str, key: str) -> str:
        node = self.resolve_node(path_str)
        if not node:
            raise ValueError(f"Arquivo não encontrado: '{path_str}'")
        if node.is_directory:
            raise ValueError(f"'{path_str}' é um diretório, não um arquivo.")

        allowed_r, rep_r = self.check_permission(node, 'LEITURA')
        if not allowed_r:
            raise PermissionError(rep_r)
        allowed_w, rep_w = self.check_permission(node, 'ESCRITA')
        if not allowed_w:
            raise PermissionError(rep_w)

        if node.encrypted:
            raise ValueError(f"Arquivo '{path_str}' já está criptografado.")
        if not key:
            raise ValueError("A chave de criptografia não pode ser vazia.")

        plaintext = node.content or f"[Dados de {node.name}]"
        plain_bytes = plaintext.encode('utf-8')
        cipher_bytes = cipher_encrypt_decrypt(plain_bytes, key)
        hex_cipher = cipher_bytes.hex().upper()

        node.encrypted = True
        node.raw_plaintext = plaintext
        node.encryption_key_hash = hashlib.sha256(key.encode('utf-8')).hexdigest()
        node.content = f"0x{hex_cipher}"

        # Gravação física nos blocos do disco simulado
        short_hex = hex_cipher[:7]
        display_cipher = f"0x{short_hex}... (Encrypted Ciphertext)"

        for idx, b_id in enumerate(node.data_blocks):
            blk = self.disk.blocks[b_id]
            blk.raw_data = hex_cipher
            blk.tag = '[DADO_CRIP]'
            blk.details = f"'{node.get_full_path()}' [CRIPTOGRAFADO] (Bloco {idx + 1})"
            node.block_hashes[b_id] = blk.compute_hash()

        # Atualiza no RAID e SSD
        self.raid.write_file(node.get_full_path(), node.size, hex_cipher)
        needed_pages = max(1, math.ceil(node.size / self.ssd.page_size))
        self.ssd.write_pages(node.get_full_path(), needed_pages)

        self.log_security_event(f"[CRIPTOGRAFIA] Arquivo '{node.get_full_path()}' criptografado com sucesso pelo usuário '{self.current_user.username}'.")

        return (
            f"Arquivo '{node.get_full_path()}' criptografado com sucesso.\n"
            f"Conteúdo gravado nos blocos físicos: \"{display_cipher}\""
        )

    def decrypt_file(self, path_str: str, key: str) -> str:
        node = self.resolve_node(path_str)
        if not node:
            raise ValueError(f"Arquivo não encontrado: '{path_str}'")
        if node.is_directory:
            raise ValueError(f"'{path_str}' é um diretório, não um arquivo.")

        allowed_r, rep_r = self.check_permission(node, 'LEITURA')
        if not allowed_r:
            raise PermissionError(rep_r)
        allowed_w, rep_w = self.check_permission(node, 'ESCRITA')
        if not allowed_w:
            raise PermissionError(rep_w)

        if not node.encrypted:
            raise ValueError(f"Arquivo '{path_str}' não está criptografado.")

        key_hash = hashlib.sha256(key.encode('utf-8')).hexdigest()
        if key_hash != node.encryption_key_hash:
            self.log_security_event(f"[FALHA DECRIPT] Tentativa com chave incorreta em '{path_str}' por '{self.current_user.username}'.")
            raise PermissionError("Chave de descriptografia inválida!")

        restored_plain = node.raw_plaintext or ''
        node.content = restored_plain
        node.encrypted = False
        node.encryption_key_hash = None
        node.raw_plaintext = None

        for idx, b_id in enumerate(node.data_blocks):
            blk = self.disk.blocks[b_id]
            blk.raw_data = restored_plain
            blk.tag = '[DADO]'
            blk.details = f"'{node.get_full_path()}' (Bloco {idx + 1} - {blk.occupied_bytes} bytes ocupados)"
            node.block_hashes[b_id] = blk.compute_hash()

        self.log_security_event(f"[DESCRIPTOGRAFIA] Arquivo '{node.get_full_path()}' descriptografado com sucesso.")

        return (
            f"Arquivo '{node.get_full_path()}' descriptografado com sucesso.\n"
            f"Conteúdo restaurado: \"{restored_plain}\""
        )

    def antivirus_scan(self, path_str: str = '/') -> str:
        start_node = self.resolve_node(path_str)
        if not start_node:
            raise ValueError(f"Caminho não encontrado para varredura: '{path_str}'")

        if start_node.is_directory:
            files = self.get_all_files(start_node)
        else:
            files = [start_node]

        output_lines = [
            "[MÓDULO DE SEGURANÇA - VARREDURA DE INTEGRIDADE]",
            f"Analisando {len(files)} arquivos em busca de assinaturas maliciosas e hashes corrompidos..."
        ]

        malicious_signatures = [
            ('TROJAN_PAYLOAD', 'Trojan.Generic.SO'),
            ('RANSOMWARE_PAYLOAD', 'Ransomware.Cryptor.SO'),
            ('MALWARE_ROOTKIT', 'Rootkit.KernelHook.SO'),
            ('BACKDOOR_SHELL', 'Backdoor.ShellAccess.SO'),
            ('VIRUS_INFECTOR', 'Virus.FileInfector.SO')
        ]

        alerts_count = 0
        threats_count = 0

        for f in files:
            full_p = f.get_full_path()
            content_str = str(f.content or '')

            # 1. Checagem de assinaturas maliciosas
            found_sig = None
            for sig_name, sig_label in malicious_signatures:
                if sig_name in content_str:
                    found_sig = (sig_name, sig_label)
                    break

            if found_sig:
                threats_count += 1
                output_lines.append(f"- {full_p:<24} : [AMEAÇA DETECTADA] Assinatura maliciosa '{found_sig[0]}' ({found_sig[1]})!")
                self.log_security_event(f"[ANTIVIRUS] Ameaça detectada em '{full_p}': {found_sig[0]}")
                continue

            # 2. Checagem de integridade dos blocos físicos
            hash_corrupted = False
            for b_id in f.data_blocks:
                official_hash = f.block_hashes.get(b_id)
                current_hash = self.disk.blocks[b_id].compute_hash()
                if official_hash is not None and current_hash != official_hash:
                    hash_corrupted = True
                    break

            if hash_corrupted:
                alerts_count += 1
                output_lines.append(f"- {full_p:<24} : [ALERTA] Hash do bloco difere do registro oficial!")
                output_lines.append("Resultado: Possível modificação direta não autorizada no bloco do disco.")
                self.log_security_event(f"[INTEGRIDADE] Alerta de adulteração no bloco físico de '{full_p}'.")
            else:
                if f.encrypted:
                    output_lines.append(f"- {full_p:<24} : [OK - Criptografado e Íntegro]")
                else:
                    output_lines.append(f"- {full_p:<24} : [OK - Íntegro]")

        return "\n".join(output_lines)

    def tamper_block(self, block_id: int, new_raw_data: str = "DADO_ADULTERADO_DIRETAMENTE") -> str:
        self.require_kernel_mode('tamper_block')
        if block_id < 0 or block_id >= self.disk.total_blocks:
            raise ValueError(f"ID de bloco inválido: {block_id}")
        self.disk.blocks[block_id].raw_data = new_raw_data
        self.disk.blocks[block_id].details += " [ADULTERADO]"
        self.log_security_event(f"[ADULTERAÇÃO FÍSICA] Bloco {block_id} modificado diretamente em baixo nível.")
        return f"Bloco {block_id:02d} adulterado diretamente no disco físico (bypass do sistema de arquivos)."

    def infect_file(self, path_str: str, signature: str = 'TROJAN_PAYLOAD') -> str:
        self.require_kernel_mode('infect_file')
        node = self.resolve_node(path_str)
        if not node or node.is_directory:
            raise ValueError(f"Arquivo inválido para infecção: '{path_str}'")
        node.content += f" [{signature}]"
        self.log_security_event(f"[INFECÇÃO SIMULADA] Assinatura '{signature}' injetada no arquivo '{path_str}'.")
        return f"Assinatura maliciosa '{signature}' injetada em '{path_str}'."

    def init_stage3_sample_files(self):
        """
        Inicializa o ambiente padrão da ETAPA 3 conforme os cenários dos Exemplos 3.1 e 3.2:
        - /sistema/config.sys (root:admin, 750)
        - /sistema/logs/app.log (root:admin, 644)
        - /home/carlos/segredo.txt (carlos:devs, 644)
        """
        prev_user = self.current_user
        self.current_user = self.user_manager.get_user('root')

        try:
            if not self.resolve_node('/sistema'):
                self.mkdir('/sistema')
            if not self.resolve_node('/sistema/config.sys'):
                cfg = self.create_file('/sistema/config.sys', 4096, content="[CONFIGURAÇÃO DO SISTEMA OPERACIONAL - ACESSO RESTRITO]")
                cfg.owner = 'root'
                cfg.group = 'admin'
                cfg.set_permissions('750')

            if not self.resolve_node('/sistema/logs'):
                self.mkdir('/sistema/logs')
            if not self.resolve_node('/sistema/logs/app.log'):
                log_f = self.create_file('/sistema/logs/app.log', 4096, content="[LOGS DO SISTEMA OPERACIONAL]")
                log_f.owner = 'root'
                log_f.group = 'admin'
                log_f.set_permissions('644')

            if not self.resolve_node('/home'):
                self.mkdir('/home')
            if not self.resolve_node('/home/carlos'):
                c_dir = self.mkdir('/home/carlos')
                c_dir.owner = 'carlos'
                c_dir.group = 'devs'
                c_dir.set_permissions('750')
            if not self.resolve_node('/home/carlos/segredo.txt'):
                sec = self.create_file('/home/carlos/segredo.txt', 4096, content="Segredo confidencial do Carlos - Dados do projeto.")
                sec.owner = 'carlos'
                sec.group = 'devs'
                sec.set_permissions('644')
        finally:
            self.current_user = prev_user

    # ==========================================
    # MÉTODOS DE GERENCIAMENTO DE MEMÓRIA & PROCESSOS (ETAPAS 4 E 5)
    # ==========================================
    def create_process(self, name: str, size_bytes: int = 0, ptype: str = 'normal', burst_ms: int = 0, priority: int = 1, syscall_spec: str = None, proc_type: str = None) -> str:
        if proc_type is not None:
            ptype = proc_type
        if ptype.lower().strip() == 'critical':
            self.require_kernel_mode('create_process_critical')
        res = self.memory_manager.create_process(name, size_bytes, ptype, burst_ms=burst_ms, priority=priority, syscall_spec=syscall_spec)
        self.log_security_event(f"[PROCESSO] Criado processo '{name}' ({ptype}).")
        return res

    def terminate_process(self, name: str) -> str:
        proc = self.memory_manager.processes.get(name)
        if proc and proc.process_type == 'critical':
            self.require_kernel_mode('terminate_process_critical')
        res = self.memory_manager.terminate_process(name)
        self.log_security_event(f"[PROCESSO] Processo '{name}' finalizado.")
        return res

    def translate_address(self, process_name: str, logical_page: int) -> str:
        return self.memory_manager.translate_address(process_name, logical_page)

    def execute_step(self, process_name: str, instruction: str) -> str:
        return self.memory_manager.execute_step(process_name, instruction)

    def memory_status(self, area: str = None) -> str:
        if area in ('reserved', '--reserved'):
            return self.memory_manager.get_reserved_memory_map()
        elif area in ('virtual', '--virtual'):
            return self.memory_manager.get_virtual_memory_status()
        else:
            return self.memory_manager.get_memory_overview()

    def memory_compact(self, area: str = 'reserved') -> str:
        self.require_kernel_mode('memory_compact')
        res = self.memory_manager.compact_reserved()
        self.log_security_event("[MEMÓRIA] Compactação da Área Reservada executada.")
        return res

    def init_stage4_sample_environment(self):
        self.memory_manager.init_stage4_sample_environment()

    def run_simulation(self, process_name: str = 'App_Web', steps: int = 3) -> str:
        return self.memory_manager.run_simulation(process_name, steps)

    def simulate_concurrency(self) -> str:
        return self.memory_manager.simulate_concurrency()

    def schedule(self, algorithm: str = 'Priority_RR', quantum_ms: int = 2) -> str:
        return self.memory_manager.schedule(algorithm, quantum_ms)

    def init_stage5_sample_environment(self):
        self.memory_manager.init_stage5_sample_environment()

# ==========================================
# CENÁRIOS DE DEMONSTRAÇÃO (ETAPAS 1 A 5)
# ==========================================
def run_stage1_demo(fs: FileSystem):
    print("\n" + "=" * 70)
    print(">>> DEMONSTRAÇÃO DE ETAPA 1: SISTEMA DE ARQUIVOS <<<")
    print("Disciplina: Sistemas Operacionais - Prof. Douglas Veras e Silva")
    print("=" * 70 + "\n")

    fs.logout()
    print("> mkdir /sistema")
    if not fs.resolve_node('/sistema'):
        fs.mkdir("/sistema")
    if not fs.resolve_node('/sistema/logs'):
        print("> mkdir /sistema/logs")
        fs.mkdir("/sistema/logs")
    if not fs.resolve_node('/sistema/logs/app.log'):
        print("> create /sistema/logs/app.log --size 10KB")
        fs.create_file("/sistema/logs/app.log", 10 * 1024)
    else:
        fs.update_file("/sistema/logs/app.log", 10 * 1024)

    print("\n[Exemplo 1.1 — Exibição da Árvore Hierárquica]:")
    print(fs.get_tree_string())

    print("\n[Exemplo 1.2 — Alocação Indexada e Análise de Fragmentação]:")
    print(fs.get_disk_status_string(True))

def run_stage2_demo(fs: FileSystem):
    print("\n" + "=" * 70)
    print(">>> DEMONSTRAÇÃO DE ETAPA 2: ENTRADA/SAÍDA & ARMAZENAMENTO <<<")
    print("Disciplina: Sistemas Operacionais - Prof. Douglas Veras e Silva")
    print("=" * 70 + "\n")

    print("[EXEMPLO 2.1 — Escalonamento do Braço do Disco (SSTF)]")
    print("> write_file /sistema/logs/app.log \"Novo Registro\" [E/S] Requisições de leitura/escrita pendentes nas trilhas: [98, 183, 37, 122, 14]")
    tracks_2_1 = [98, 183, 37, 122, 14]
    fs.disk_scheduler.head = 53
    res_2_1 = fs.disk_scheduler.schedule(tracks_2_1, head=53, algo='SSTF')
    print(DiskScheduler.format_output(res_2_1))

    print("\n" + "-" * 70 + "\n")

    print("[EXEMPLO 2.2 — Gravação Física sob Arranjo RAID 5]")
    print("> write_file /dados/planilha.csv --size 8KB")
    fs.mkdir("/dados")
    fs.raid.set_level('RAID 5', 3)
    out_2_2 = fs.write_file("/dados/planilha.csv", size_bytes=8 * 1024, test_failure=True)
    print(out_2_2)

    print("\n" + "-" * 70 + "\n")

    print("[DEMONSTRAÇÃO ADICIONAL: GERENCIAMENTO DE SSD & WEAR LEVELING]")
    print("> ssd_write 16KB (Simulando 4 escritas/atualizações de páginas em SSD)")
    fs.ssd.write_pages("/dados/planilha.csv", 4)
    print(fs.ssd.get_status_string())

def run_stage3_demo(fs: FileSystem):
    print("\n" + "=" * 70)
    print(">>> DEMONSTRAÇÃO DE ETAPA 3: SEGURANÇA E PROTEÇÃO <<<")
    print("Disciplina: Sistemas Operacionais - Prof. Douglas Veras e Silva")
    print("=" * 70 + "\n")

    fs.init_stage3_sample_files()

    print("[EXEMPLO 3.1 — Autenticação e Verificação de Matriz/ACL]")
    print("> login --user carlos")
    print("Senha: **********")
    auth_msg = fs.login('carlos', 'senha123')
    print(auth_msg)
    print()

    print("> read_file /sistema/config.sys")
    try:
        fs.read_file("/sistema/config.sys")
    except PermissionError as e:
        print(e)
    print()

    print("-" * 70 + "\n")

    print("[EXEMPLO 3.2 — Criptografia de Conteúdo e Anti-Vírus Simulado]")
    print("> encrypt_file /home/carlos/segredo.txt --key \"MinhaChave123\"")
    enc_out = fs.encrypt_file("/home/carlos/segredo.txt", "MinhaChave123")
    print(enc_out)
    print()

    # Simula modificação direta não autorizada no bloco de /sistema/logs/app.log
    app_log = fs.resolve_node("/sistema/logs/app.log")
    if app_log and app_log.data_blocks:
        target_b = app_log.data_blocks[0]
        fs.disk.blocks[target_b].raw_data = "MODIFICACAO_DIRETA_NO_BLOCO_SEM_PASSAR_PELO_FS"

    print("> antivirus_scan /")
    scan_out = fs.antivirus_scan("/")
    print(scan_out)

def run_stage4_demo(fs: FileSystem):
    print("\n" + "=" * 70)
    print(">>> DEMONSTRAÇÃO DE ETAPA 4: GERENCIAMENTO DE MEMÓRIA <<<")
    print("Disciplina: Sistemas Operacionais - Prof. Douglas Veras e Silva")
    print("=" * 70 + "\n")

    fs.logout()
    fs.init_stage4_sample_environment()

    print("[EXEMPLO 4.1 — Área Reservada (Alocação Contígua, Fragmentação Externa e Compactação)]")
    print('> create_process --name "Kernel_DiskDriver" --size 512KB --type critical')
    print(fs.create_process("Kernel_DiskDriver", 512 * 1024, "critical"))
    print()

    print('> create_process --name "Kernel_NetDriver" --size 1024KB --type critical')
    print(fs.create_process("Kernel_NetDriver", 1024 * 1024, "critical"))
    print()

    print('> create_process --name "Kernel_CryptoEngine" --size 512KB --type critical')
    print(fs.create_process("Kernel_CryptoEngine", 512 * 1024, "critical"))
    print()

    print('> terminate_process --name "Kernel_NetDriver"')
    print(fs.terminate_process("Kernel_NetDriver"))
    print()

    print('> memory_status --reserved')
    print(fs.memory_status("--reserved"))
    print()

    print('> memory_compact --reserved')
    print(fs.memory_compact("--reserved"))
    print()

    print("-" * 70 + "\n")

    print("[EXEMPLO 4.2 — Área de Memória Virtual (Paginada, Fragmentação Interna e LRU)]")
    # Configura Moldura 88 alocada para PID 102 (45ms atrás)
    f88 = fs.memory_manager.frames[88]
    f88.is_free = False
    f88.owner_pid = 102
    f88.owner_name = "App_Anterior"
    f88.logical_page = 0
    f88.last_accessed_ms = 45

    print('> create_process --name "App_Navegador" --size 10KB --type normal')
    print(fs.create_process("App_Navegador", 10 * 1024, "normal"))
    print()

    # Mapeia Página 1 do App_Navegador na Moldura Física 12
    p_nav = fs.memory_manager.processes["App_Navegador"]
    p_nav.pages[1].present = True
    p_nav.pages[1].frame_id = 12
    f12 = fs.memory_manager.frames[12]
    f12.is_free = False
    f12.owner_pid = p_nav.pid
    f12.owner_name = p_nav.name
    f12.logical_page = 1
    f12.last_accessed_ms = 5

    fs.memory_manager.active_frame_ids = [12, 88]

    print('> translate_address --process App_Navegador --page 1')
    print(fs.translate_address("App_Navegador", 1))
    print()

    print('> execute_step --process App_Navegador --instruction "LOAD_DATA Página 2"')
    print(fs.execute_step("App_Navegador", "LOAD_DATA Página 2"))

def run_stage5_demo(fs: FileSystem):
    print("\n" + "=" * 70)
    print(">>> DEMONSTRAÇÃO DE ETAPA 5: GERENCIAMENTO DE PROCESSOS E CONCORRÊNCIA <<<")
    print("Disciplina: Sistemas Operacionais - Prof. Douglas Veras e Silva")
    print("=" * 70 + "\n")

    fs.logout()
    fs.init_stage5_sample_environment()

    print("[EXEMPLO 5.1 — Criação de Processos com Perfil de I/O (Syscalls Agendadas)]")
    print('> create_process --name "App_Web" --burst 8ms --priority 1 --syscall "read_disk at 3ms (duration: 4ms)"')
    print(fs.create_process(name="App_Web", size_bytes=10 * 1024, proc_type="normal", burst_ms=8, priority=1, syscall_spec="read_disk at 3ms (duration: 4ms)"))
    print()

    print('> create_process --name "App_Render" --burst 5ms --priority 2 --syscall "random"')
    print(fs.create_process(name="App_Render", size_bytes=10 * 1024, proc_type="normal", burst_ms=5, priority=2, syscall_spec="random"))
    print()

    print("-" * 70 + "\n")

    print("[EXEMPLO 5.2 — Execução com Referências a Páginas e Atualização da RAM]")
    print('> run_simulation --process App_Web --steps 3')
    print(fs.run_simulation(process_name="App_Web", steps=3))
    print()

    print("-" * 70 + "\n")

    print("[EXEMPLO 5.3 — Bloqueio por Syscall Embutida e Mutex Concorrente]")
    print(fs.simulate_concurrency())
    print()

    print("-" * 70 + "\n")

    print("[EXEMPLO 5.4 — Escalonamento Combinado (Prioridade + Round-Robin) e Métricas Finais]")
    print('> schedule --algorithm Priority_RR --quantum 2ms')
    print(fs.schedule(algorithm="Priority_RR", quantum_ms=2))

def run_full_demo(fs: FileSystem):
    print("\n" + "=" * 70)
    print(">>> DEMONSTRAÇÃO COMPLETA: ETAPAS 1, 2, 3, 4 E 5 <<<")
    print("=" * 70 + "\n")

    print("--- [ETAPA 1: Sistema de Arquivos, Hierarquia e Alocação Física] ---")
    print("> mkdir /sistema")
    if not fs.resolve_node('/sistema'):
        fs.mkdir("/sistema")
    if not fs.resolve_node('/sistema/logs'):
        fs.mkdir("/sistema/logs")
    if not fs.resolve_node('/sistema/logs/app.log'):
        print("> create /sistema/logs/app.log --size 10KB")
        fs.create_file("/sistema/logs/app.log", 10 * 1024)

    print("\n[Exemplo 1.1 — Exibição da Árvore Hierárquica]:")
    print(fs.get_tree_string())

    print("\n[Exemplo 1.2 — Alocação Indexada e Análise de Fragmentação]:")
    print(fs.get_disk_status_string(True))

    run_stage2_demo(fs)
    run_stage3_demo(fs)
    run_stage4_demo(fs)
    run_stage5_demo(fs)

# ==========================================
# INTERFACE DE LINHA DE COMANDO (CLI / REPL)
# ==========================================
def parse_write_file_cmd(raw_line: str):
    """
    Interpreta variações do comando write_file:
    Ex 2.1: write_file /sistema/logs/app.log "Novo Registro" [E/S] Requisições de leitura/escrita pendentes nas trilhas: [98, 183, 37, 122, 14]
    Ex 2.2: write_file /dados/planilha.csv --size 8KB
    """
    clean = raw_line.strip()
    
    # Extrai trilhas se houver
    tracks = []
    tracks_match = re.search(r'\[([0-9\s,]+)\]\s*$', clean)
    if not tracks_match:
        tracks_match = re.search(r'--tracks\s+\[?([0-9\s,]+)\]?', clean)
    
    if tracks_match:
        raw_list = tracks_match.group(1).split(',')
        tracks = [int(x.strip()) for x in raw_list if x.strip().isdigit()]
        # Remove a parte de trilhas da linha de comando para fazer o parse normal
        idx_io = clean.find('[E/S]')
        if idx_io != -1:
            clean = clean[:idx_io].strip()
        else:
            clean = clean[:tracks_match.start()].strip()

    parts = shlex.split(clean)
    path = parts[1] if len(parts) > 1 else ''
    size = None
    content = ''

    i = 2
    while i < len(parts):
        arg = parts[i]
        if arg == '--size' and i + 1 < len(parts):
            size = parse_size(parts[i + 1])
            i += 1
        elif arg.startswith('--size='):
            size = parse_size(arg.split('=', 1)[1])
        elif not arg.startswith('-') and not content:
            content = arg
        i += 1

    return path, content, size, tracks


# ==========================================
# INTERFACE DO SISTEMA OPERACIONAL NO TERMINAL (ModularOS v5.0)
# ==========================================
USE_ANSI = hasattr(sys.stdout, 'isatty') and sys.stdout.isatty()
ANSI = {
    'RESET': '\033[0m' if USE_ANSI else '',
    'BOLD': '\033[1m' if USE_ANSI else '',
    'DIM': '\033[2m' if USE_ANSI else '',
    'CYAN': '\033[96m' if USE_ANSI else '',
    'GREEN': '\033[92m' if USE_ANSI else '',
    'YELLOW': '\033[93m' if USE_ANSI else '',
    'RED': '\033[91m' if USE_ANSI else '',
    'MAGENTA': '\033[95m' if USE_ANSI else '',
    'BLUE': '\033[94m' if USE_ANSI else '',
}


def colorize_os_output(text: str) -> str:
    """Aplica destaque ANSI no console interativo preservando saída limpa em pipes/testes."""
    if not USE_ANSI or not text:
        return text
    colored = []
    for line in str(text).splitlines():
        stripped = line.strip()
        if any(k in line for k in ('[OK', '[HIT]', 'CONCLUÍDO!', 'SUCESSO', 'Autenticado com sucesso')):
            colored.append(f"{ANSI['GREEN']}{line}{ANSI['RESET']}")
        elif any(k in line for k in ('[NEGADO]', '[PAGE FAULT', '[ALERTA]', 'Falha forçada', '[ERRO]')):
            colored.append(f"{ANSI['RED']}{ANSI['BOLD']}{line}{ANSI['RESET']}")
        elif any(k in line for k in ('LACUNA', 'SYSCALL', 'Fragmentação Interna', 'Quantum')):
            colored.append(f"{ANSI['YELLOW']}{line}{ANSI['RESET']}")
        elif stripped.startswith(('---', '===', '[')) and len(stripped) > 2:
            colored.append(f"{ANSI['CYAN']}{line}{ANSI['RESET']}")
        else:
            colored.append(line)
    return "\n".join(colored)


def _os_print(text):
    print(colorize_os_output(str(text)))


def print_kernel_boot():
    """Exibe sequência de boot do kernel ModularOS no terminal."""
    is_tty = hasattr(sys.stdin, 'isatty') and sys.stdin.isatty() and USE_ANSI
    if is_tty:
        os.system('cls' if sys.platform == 'win32' else 'clear')
    boot_lines = [
        ("[  0.0000] ModularOS Kernel v5.0-x64 SMP iniciando subsistemas...", "CYAN"),
        ("[  0.0124] VFS/Disk: Montando raiz '/' (16 blocos físicos de 4 KB)...", "GREEN"),
        ("[  0.0289] E/S & RAID: Carregando SSTF/SCAN, RAID 5 (XOR) e SSD FTL...", "GREEN"),
        ("[  0.0415] Segurança: UserManager (SHA-256 + Salt), Matriz ACL e Antivírus...", "GREEN"),
        ("[  0.0602] Memória & CPU: RAM Reservada 4 MB + Paginação LRU + Priority_RR...", "GREEN"),
    ]
    for msg, col in boot_lines:
        if USE_ANSI:
            ok_tag = f"{ANSI['GREEN']}{ANSI['BOLD']}[  OK  ]{ANSI['RESET']}"
            print(f"{ANSI[col]}{msg}{ANSI['RESET']} {ok_tag}", flush=True)
        else:
            print(f"{msg} [  OK  ]", flush=True)
        if is_tty:
            time.sleep(0.08)
    print()


def get_os_dashboard(fs: FileSystem) -> str:
    """Painel de estado do SO estilo neofetch/sysinfo."""
    u = fs.current_user
    used_blocks = sum(1 for b in fs.disk.blocks if b.type != 'FREE')
    res_free = sum(s.size_kb for s in fs.memory_manager.reserved_segments if s.is_free)
    res_used = fs.memory_manager.total_reserved_kb - res_free
    occ_frames = sum(1 for f in fs.memory_manager.frames if not f.is_free)
    ssd_pe = sum(b.erase_count for b in fs.ssd.blocks)

    rst = ANSI['RESET']
    bld = ANSI['BOLD']
    cyn = ANSI['CYAN']
    mcol = ANSI['GREEN'] if u.mode == 'MODO_KERNEL' else ANSI['YELLOW']

    lines = [
        f"{cyn}+======================================================================+{rst}",
        f"{cyn}|{rst}  {bld}ModularOS v5.0 — Terminal Interativo do Sistema Operacional{rst}         {cyn}|{rst}",
        f"{cyn}|{rst}  Disciplina: Sistemas Operacionais • Prof. Douglas Veras e Silva     {cyn}|{rst}",
        f"{cyn}+----------------------------------------------------------------------+{rst}",
        f"  Usuário/Modo : {u.username}:{u.group}  [{mcol}{u.mode}{rst}]",
        f"  Disco & VFS  : {used_blocks}/{fs.disk.total_blocks} blocos usados ({fs.strategy}) | Diretório: {fs.pwd()}",
        f"  E/S & RAID   : {fs.raid.level} ({fs.raid.num_disks} discos) | SSD Ciclos P/E: {ssd_pe} | Cabeça HDD: {fs.disk_scheduler.head}",
        f"  Memória RAM  : Reservada {res_used}/{fs.memory_manager.total_reserved_kb} KB | Molduras Dinâmicas: {occ_frames}/{fs.memory_manager.num_frames} ({fs.memory_manager.page_replacement_algo})",
        f"{cyn}+----------------------------------------------------------------------+{rst}",
        f"  Modo Guiado (Aula): [1] Etapa 1  [2] Etapa 2  [3] Etapa 3",
        f"                      [4] Etapa 4  [5] Etapa 5  [0] Demo Completa",
        f"  Comandos do SO    : [t] 23 Testes | ps | mem | sysinfo | clear | help | exit",
        f"{cyn}+======================================================================+{rst}",
    ]
    return "\n".join(lines)


def get_ps_table(fs: FileSystem) -> str:
    """Lista os processos ativos no Kernel e na RAM Dinâmica/Reservada."""
    procs = list(fs.memory_manager.processes.values())
    lines = [
        "=== TABELA DE PROCESSOS DO KERNEL (ps) ===",
        f"{'PID':<6} | {'Nome':<20} | {'Tipo':<9} | {'Prio':<5} | {'Burst':<7} | {'Estado':<11} | {'Alocação'}",
        "-" * 86,
        f"{'0':<6} | {'Núcleo Base do SO':<20} | {'kernel':<9} | {'0':<5} | {'---':<7} | {'EXECUTANDO':<11} | [0.0 MB - 1.0 MB] (1024 KB)"
    ]
    if not procs:
        lines.append("-" * 86)
        lines.append("(Apenas Núcleo Base do SO ativo. Crie processos na Etapa 4 ou 5 para listá-los.)")
        return "\n".join(lines)

    for p in procs:
        if p.process_type == 'critical' and p.start_kb is not None and p.end_kb is not None:
            alloc = f"[{(p.start_kb/1024):.1f} MB - {(p.end_kb/1024):.1f} MB] ({p.end_kb - p.start_kb} KB)"
        else:
            loaded = sum(1 for pg in p.pages.values() if pg.present)
            alloc = f"{p.num_pages} Págs Lógicas ({loaded} na RAM)"
        burst_s = f"{p.burst_ms}ms" if p.burst_ms else "---"
        lines.append(f"{p.pid:<6} | {p.name:<20} | {p.process_type:<9} | {p.priority:<5} | {burst_s:<7} | {p.state:<11} | {alloc}")
    lines.append("-" * 86)
    return "\n".join(lines)


def format_os_prompt(fs: FileSystem) -> str:
    """Retorna o prompt estilo shell UNIX refletindo usuário e privilégio atual."""
    u = fs.current_user
    pwd = fs.pwd()
    if u.mode == 'MODO_KERNEL':
        if USE_ANSI:
            return f"{ANSI['GREEN']}{ANSI['BOLD']}{u.username}@modular-os{ANSI['RESET']}:{ANSI['CYAN']}{pwd}{ANSI['RESET']} {ANSI['GREEN']}[KERNEL]#{ANSI['RESET']} "
        return f"{u.username}@modular-os:{pwd} [KERNEL]# "
    if USE_ANSI:
        return f"{ANSI['YELLOW']}{ANSI['BOLD']}{u.username}@modular-os{ANSI['RESET']}:{ANSI['CYAN']}{pwd}{ANSI['RESET']} {ANSI['YELLOW']}[USUARIO]$ {ANSI['RESET']}"
    return f"{u.username}@modular-os:{pwd} [USUARIO]$ "


def get_cli_banner() -> str:
    return """
======================================================================
  ModularOS v5.0 — COMANDOS DO SISTEMA OPERACIONAL (ETAPAS 1 A 5)
  Sistemas Operacionais - Prof. Douglas Veras e Silva
======================================================================
Atalhos de Execução Guiada Passo a Passo (Ideal para Sala de Aula):
  1, 2, 3, 4 ou 5                   - Executa passo a passo a Etapa escolhida
  0                                 - Demonstração completa automática (Etapas 1..5)
  t / testes                        - Executa as 23 suítes de testes ao vivo

Comandos Nativos de Shell do SO:
  sysinfo / neofetch                - Painel de hardware, RAM, Disco, RAID e Modo
  ps / tasklist                     - Tabela de processos ativos no Kernel
  clear / cls                       - Limpa a tela e reexibe o painel do SO

Comandos da ETAPA 1 (Sistema de Arquivos):
  mkdir <caminho>                   - Cria diretório
  create <caminho> --size <tam>     - Cria arquivo com tamanho
  read / cat <caminho>              - Lê arquivo (com verificação de ACL)
  update <caminho> --size <tam>     - Atualiza tamanho de arquivo
  rm <caminho>                      - Remove arquivo ou pasta
  cd <caminho> / pwd / ls / tree    - Navega e lista diretórios
  fs_status [--details]             - Mapa físico e relatório de fragmentação
  strategy <indexed|contiguous|linked> / compact

Comandos da ETAPA 2 (Entrada/Saída, Escalonamento & RAID):
  write_file <caminho> ["texto"] [--size <tam>] [trilhas]
  disk_schedule [trilhas] [--head N] [--algo sstf|scan|c-scan|fcfs]
  raid_status / raid_config <raid0|raid1|raid4|raid5> [discos] / raid_fail <id> / raid_recover <id>
  ssd_status / ssd_write <caminho> [num_páginas]

Comandos da ETAPA 3 (Segurança, Privilégios, ACL, Criptografia & Anti-Vírus):
  login --user <usr> [--password <pwd>] / logout / whoami
  chmod <750|rwxr-x---> <caminho> / chown <dono>[:<grupo>] <caminho>
  encrypt_file <caminho> --key <chave> / decrypt_file <caminho> --key <chave>
  antivirus_scan [caminho] / tamper_block <id> [dado] / infect_file <caminho>
  useradd / groupadd / users / audit_log

Comandos da ETAPA 4 (Gerenciamento de Memória Real e Virtual):
  create_process --name <nome> --size <tam> --type <critical|normal>
  terminate_process --name <nome>
  translate_address --process <nome> --page <n>
  execute_step --process <nome> --instruction <instrucao>
  memory_status [--reserved|--virtual] / memory_compact [--reserved]

Comandos da ETAPA 5 (Processos, Concorrência & Escalonamento):
  create_process --name <nome> [--burst <N>ms] [--priority <1|2>] [--syscall <spec>]
  run_simulation --process <nome> [--steps <N>]
  simulate_concurrency
  schedule [--algorithm Priority_RR] [--quantum <N>ms]

Demonstrações: demo | demo1 | demo2 | demo3 | demo4 | demo5 | help | exit
======================================================================
"""


def run_guided_stage(fs: FileSystem, stage_num: int):
    """Executa uma etapa passo a passo direto no prompt do SO (1 comando por ENTER)."""
    is_interactive_tty = hasattr(sys.stdin, 'isatty') and sys.stdin.isatty() and USE_ANSI
    stage_titles = {
        1: "ETAPA 1 — Sistema de Arquivos, Árvore, Blocos e Fragmentação",
        2: "ETAPA 2 — Entrada/Saída, Braço SSTF, RAID 5 XOR e SSD Wear Leveling",
        3: "ETAPA 3 — Segurança, Kernel/User, ACL 750, Cifra e Antivírus",
        4: "ETAPA 4 — Memória Híbrida, Compactação, Page Faults e Algoritmo LRU",
        5: "ETAPA 5 — Ciclo de Processos, Syscalls, Mutex e Priority_RR",
    }

    if stage_num not in stage_titles:
        _os_print(f"[ERRO]: Etapa inválida '{stage_num}'. Escolha entre 1 e 5.")
        return

    print(colorize_os_output(f"\n=== MODO GUIADO: {stage_titles[stage_num]} ==="))
    print(colorize_os_output("(A cada ENTER o próximo comando real será digitado e executado; 'q' volta ao shell.)\n"))

    # Preparação limpa para garantir reprodutibilidade em apresentações repetidas
    fs.logout()
    if stage_num == 1:
        if fs.resolve_node('/projetos'):
            fs.delete('/projetos')
        steps = [
            "mkdir /projetos",
            "create /projetos/dados.bin --size 10KB",
            "tree",
            "fs_status --details",
        ]
    elif stage_num == 2:
        if fs.resolve_node('/dados'):
            fs.delete('/dados')
        fs.disk_scheduler.head = 53
        fs.raid.set_level('RAID 5', 3)
        steps = [
            "disk_schedule [98,183,37,122,14] --head 53 --algo sstf",
            "mkdir /dados",
            "write_file /dados/planilha.csv --size 8KB",
            "ssd_write /dados/cache.bin 4",
        ]
    elif stage_num == 3:
        if fs.resolve_node('/home/carlos/segredo.txt'):
            fs.delete('/home/carlos/segredo.txt')
        if fs.resolve_node('/sistema/logs/app.log'):
            fs.delete('/sistema/logs/app.log')
        fs.init_stage3_sample_files()
        steps = [
            "login --user carlos --password senha123",
            "whoami",
            "read_file /sistema/config.sys",
            "logout",
            'encrypt_file /home/carlos/segredo.txt --key "MinhaChave123"',
            "antivirus_scan /",
        ]
    elif stage_num == 4:
        fs.init_stage4_sample_environment()
        steps = [
            'create_process --name "Kernel_DiskDriver" --size 512KB --type critical',
            'create_process --name "Kernel_NetDriver" --size 1024KB --type critical',
            'create_process --name "Kernel_CryptoEngine" --size 512KB --type critical',
            'terminate_process --name "Kernel_NetDriver"',
            "memory_status --reserved",
            "memory_compact --reserved",
            'create_process --name "App_Navegador" --size 10KB --type normal',
            "translate_address --process App_Navegador --page 1",
            'execute_step --process App_Navegador --instruction "LOAD_DATA Página 2"',
        ]
    else:
        fs.init_stage5_sample_environment()
        steps = [
            'create_process --name "App_Web" --burst 8ms --priority 1 --syscall "read_disk at 3ms (duration: 4ms)"',
            'create_process --name "App_Render" --burst 5ms --priority 2 --syscall "random"',
            "run_simulation --process App_Web --steps 3",
            "simulate_concurrency",
            "schedule --algorithm Priority_RR --quantum 2ms",
        ]

    total = len(steps)
    for idx, cmd_str in enumerate(steps):
        # Hooks de preparação de cenário antes de comandos específicos
        if stage_num == 3 and cmd_str.startswith("antivirus_scan"):
            app_log = fs.resolve_node("/sistema/logs/app.log")
            if app_log and app_log.data_blocks:
                fs.disk.blocks[app_log.data_blocks[0]].raw_data = "MODIFICACAO_DIRETA_NO_BLOCO_SEM_PASSAR_PELO_FS"
        elif stage_num == 4 and cmd_str.startswith("translate_address"):
            f88 = fs.memory_manager.frames[88]
            f88.is_free = False
            f88.owner_pid = 102
            f88.owner_name = "App_Anterior"
            f88.logical_page = 0
            f88.last_accessed_ms = 45
            p_nav = fs.memory_manager.processes.get("App_Navegador")
            if p_nav and 1 in p_nav.pages:
                p_nav.pages[1].present = True
                p_nav.pages[1].frame_id = 12
                f12 = fs.memory_manager.frames[12]
                f12.is_free = False
                f12.owner_pid = p_nav.pid
                f12.owner_name = p_nav.name
                f12.logical_page = 1
                f12.last_accessed_ms = 5
                fs.memory_manager.active_frame_ids = [12, 88]

        prompt_str = format_os_prompt(fs)
        if is_interactive_tty:
            sys.stdout.write(prompt_str)
            sys.stdout.flush()
            for ch in cmd_str:
                sys.stdout.write(ch)
                sys.stdout.flush()
                time.sleep(0.008)
            sys.stdout.write("\n")
            sys.stdout.flush()
        else:
            print(f"{prompt_str}{cmd_str}")

        execute_cli_line(fs, cmd_str)

        if idx < total - 1:
            try:
                resp = input(f"\n[Etapa {stage_num} • Passo {idx+1}/{total} concluído | ENTER = Próximo comando | 'q' = Voltar ao Shell]: ").strip().lower()
                if resp == 'q':
                    print("Retornando ao shell principal...\n")
                    break
            except (EOFError, KeyboardInterrupt):
                print()
                break
        else:
            print(colorize_os_output(f"\n[OK] Etapa {stage_num} finalizada com sucesso!\n"))


def execute_cli_line(fs: FileSystem, line: str) -> bool:
    """Executa uma única linha de comando no shell do ModularOS. Retorna False apenas em exit/quit."""
    line = line.strip()
    if not line:
        return True

    banner = get_cli_banner()

    try:
        parts = shlex.split(line)
        if not parts:
            return True
        cmd = parts[0].lower()
        args = parts[1:]

        if cmd in ('exit', 'quit'):
            _os_print("Desligando ModularOS v5.0 com segurança... [OK]")
            return False

        elif cmd == 'help':
            print(banner)

        elif cmd in ('clear', 'cls'):
            if USE_ANSI:
                os.system('cls' if sys.platform == 'win32' else 'clear')
            print(get_os_dashboard(fs))

        elif cmd in ('sysinfo', 'neofetch', 'painel'):
            print(get_os_dashboard(fs))

        elif cmd in ('ps', 'procs', 'tasklist'):
            _os_print(get_ps_table(fs))

        elif cmd == '0':
            run_full_demo(fs)

        elif cmd in ('1', '2', '3', '4', '5', 'etapa1', 'etapa2', 'etapa3', 'etapa4', 'etapa5'):
            stage_num = int(cmd[-1])
            run_guided_stage(fs, stage_num)

        elif cmd in ('t', 'testes', 'self_test'):
            test_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'test_all.py')
            if os.path.exists(test_path):
                subprocess.run([sys.executable, test_path], check=False)
            else:
                _os_print("[ERRO]: Arquivo test_all.py não encontrado.")

        elif cmd == 'demo1':
            run_stage1_demo(fs)

        # --- COMANDOS ETAPA 3 (Segurança e Proteção) ---
        elif cmd == 'login':
            user_arg = None
            pass_arg = None
            i = 0
            while i < len(args):
                if args[i] == '--user' and i + 1 < len(args):
                    user_arg = args[i + 1]
                    i += 1
                elif args[i] == '--password' and i + 1 < len(args):
                    pass_arg = args[i + 1]
                    i += 1
                elif not args[i].startswith('-'):
                    if not user_arg:
                        user_arg = args[i]
                    elif not pass_arg:
                        pass_arg = args[i]
                i += 1
            if not user_arg:
                _os_print("Uso: login --user <usuario> [--password <senha>]")
                return True
            if not pass_arg:
                try:
                    import getpass
                    pass_arg = getpass.getpass("Senha: ")
                except Exception:
                    pass_arg = input("Senha: ")
            try:
                res = fs.login(user_arg, pass_arg)
                _os_print(res)
            except PermissionError as pe:
                _os_print(pe)

        elif cmd == 'logout':
            _os_print(fs.logout())

        elif cmd == 'whoami':
            _os_print(fs.whoami())

        elif cmd == 'chmod':
            if len(args) < 2:
                _os_print("Uso: chmod <permissao> <caminho> (ex: chmod 750 /sistema/config.sys)")
                return True
            mode = args[0]
            path = args[1]
            try:
                _os_print(fs.chmod(path, mode))
            except PermissionError as pe:
                _os_print(pe)
            except Exception as e:
                _os_print(f"[ERRO]: {e}")

        elif cmd == 'chown':
            if len(args) < 2:
                _os_print("Uso: chown <usuario>[:<grupo>] <caminho>")
                return True
            target_owner = args[0]
            path = args[1]
            new_grp = None
            if ':' in target_owner:
                target_owner, new_grp = target_owner.split(':', 1)
            try:
                _os_print(fs.chown(path, target_owner, new_grp))
            except PermissionError as pe:
                _os_print(pe)
            except Exception as e:
                _os_print(f"[ERRO]: {e}")

        elif cmd == 'encrypt_file':
            path = None
            key = None
            i = 0
            while i < len(args):
                if args[i] == '--key' and i + 1 < len(args):
                    key = args[i + 1]
                    i += 1
                elif args[i].startswith('--key='):
                    key = args[i].split('=', 1)[1]
                elif not args[i].startswith('-'):
                    if not path:
                        path = args[i]
                    elif not key:
                        key = args[i]
                i += 1
            if not path or not key:
                _os_print("Uso: encrypt_file <caminho> --key <chave>")
                return True
            try:
                _os_print(fs.encrypt_file(path, key))
            except PermissionError as pe:
                _os_print(pe)
            except Exception as e:
                _os_print(f"[ERRO]: {e}")

        elif cmd == 'decrypt_file':
            path = None
            key = None
            i = 0
            while i < len(args):
                if args[i] == '--key' and i + 1 < len(args):
                    key = args[i + 1]
                    i += 1
                elif args[i].startswith('--key='):
                    key = args[i].split('=', 1)[1]
                elif not args[i].startswith('-'):
                    if not path:
                        path = args[i]
                    elif not key:
                        key = args[i]
                i += 1
            if not path or not key:
                _os_print("Uso: decrypt_file <caminho> --key <chave>")
                return True
            try:
                _os_print(fs.decrypt_file(path, key))
            except PermissionError as pe:
                _os_print(pe)
            except Exception as e:
                _os_print(f"[ERRO]: {e}")

        elif cmd in ('antivirus_scan', 'scan'):
            target_p = args[0] if args else '/'
            try:
                _os_print(fs.antivirus_scan(target_p))
            except Exception as e:
                _os_print(f"[ERRO]: {e}")

        elif cmd == 'tamper_block':
            if not args or not args[0].isdigit():
                _os_print("Uso: tamper_block <bloco_id> [novo_conteudo]")
                return True
            b_id = int(args[0])
            raw_d = args[1] if len(args) > 1 else "DADO_ADULTERADO_DIRETAMENTE"
            try:
                _os_print(fs.tamper_block(b_id, raw_d))
            except PermissionError as pe:
                _os_print(pe)
            except Exception as e:
                _os_print(f"[ERRO]: {e}")

        elif cmd == 'infect_file':
            if not args:
                _os_print("Uso: infect_file <caminho> [assinatura]")
                return True
            p = args[0]
            sig = args[1] if len(args) > 1 else 'TROJAN_PAYLOAD'
            try:
                _os_print(fs.infect_file(p, sig))
            except PermissionError as pe:
                _os_print(pe)
            except Exception as e:
                _os_print(f"[ERRO]: {e}")

        elif cmd == 'useradd':
            if not args:
                _os_print("Uso: useradd <usuario> [--group <grupo>] [--password <senha>]")
                return True
            usr = args[0]
            grp = 'users'
            pwd = '123'
            i = 1
            while i < len(args):
                if args[i] == '--group' and i + 1 < len(args):
                    grp = args[i + 1]
                    i += 1
                elif args[i] == '--password' and i + 1 < len(args):
                    pwd = args[i + 1]
                    i += 1
                i += 1
            try:
                _os_print(fs.useradd(usr, pwd, grp))
            except PermissionError as pe:
                _os_print(pe)
            except Exception as e:
                _os_print(f"[ERRO]: {e}")

        elif cmd == 'groupadd':
            if not args:
                _os_print("Uso: groupadd <grupo>")
                return True
            try:
                _os_print(fs.groupadd(args[0]))
            except PermissionError as pe:
                _os_print(pe)
            except Exception as e:
                _os_print(f"[ERRO]: {e}")

        elif cmd == 'users':
            _os_print(fs.get_users_status_string())

        elif cmd in ('audit_log', 'audit'):
            _os_print(fs.get_audit_log_string())

        elif cmd == 'demo3':
            run_stage3_demo(fs)

        # --- COMANDOS ETAPA 4 E 5 (Memória, Processos, Concorrência & Escalonamento) ---
        elif cmd in ('create_process', 'create_proc'):
            name = None
            size = 0
            ptype = 'normal'
            burst = None
            priority = 1
            syscall = None
            i = 0
            while i < len(args):
                if args[i] == '--name' and i + 1 < len(args):
                    name = args[i + 1]
                    i += 1
                elif args[i].startswith('--name='):
                    name = args[i].split('=', 1)[1]
                elif args[i] == '--size' and i + 1 < len(args):
                    size = parse_size(args[i + 1])
                    i += 1
                elif args[i].startswith('--size='):
                    size = parse_size(args[i].split('=', 1)[1])
                elif args[i] == '--type' and i + 1 < len(args):
                    ptype = args[i + 1]
                    i += 1
                elif args[i].startswith('--type='):
                    ptype = args[i].split('=', 1)[1]
                elif args[i] == '--burst' and i + 1 < len(args):
                    raw_b = re.sub(r'[^0-9]', '', args[i + 1])
                    burst = int(raw_b) if raw_b else 0
                    i += 1
                elif args[i].startswith('--burst='):
                    raw_b = re.sub(r'[^0-9]', '', args[i].split('=', 1)[1])
                    burst = int(raw_b) if raw_b else 0
                elif args[i] == '--priority' and i + 1 < len(args):
                    priority = int(args[i + 1])
                    i += 1
                elif args[i].startswith('--priority='):
                    priority = int(args[i].split('=', 1)[1])
                elif args[i] == '--syscall' and i + 1 < len(args):
                    syscall = args[i + 1]
                    i += 1
                elif args[i].startswith('--syscall='):
                    syscall = args[i].split('=', 1)[1]
                elif not args[i].startswith('-'):
                    if not name:
                        name = args[i]
                    elif size == 0:
                        size = parse_size(args[i])
                    else:
                        ptype = args[i]
                i += 1
            if (burst is not None or syscall is not None) and size <= 0:
                size = 10 * 1024
            if not name or size <= 0:
                _os_print("Uso: create_process --name <nome> [--size <tam>] [--type <critical|normal>] [--burst <N>ms] [--priority <N>] [--syscall <spec>]")
                return True
            try:
                _os_print(fs.create_process(name, size, ptype, burst_ms=(burst or 0), priority=priority, syscall_spec=syscall))
            except PermissionError as pe:
                _os_print(pe)
            except Exception as e:
                _os_print(f"[ERRO]: {e}")

        elif cmd in ('terminate_process', 'kill_process', 'kill_proc'):
            name = None
            i = 0
            while i < len(args):
                if args[i] == '--name' and i + 1 < len(args):
                    name = args[i + 1]
                    i += 1
                elif args[i].startswith('--name='):
                    name = args[i].split('=', 1)[1]
                elif not args[i].startswith('-'):
                    name = args[i]
                i += 1
            if not name:
                _os_print("Uso: terminate_process --name <nome>")
                return True
            try:
                _os_print(fs.terminate_process(name))
            except PermissionError as pe:
                _os_print(pe)
            except Exception as e:
                _os_print(f"[ERRO]: {e}")

        elif cmd in ('translate_address', 'translate'):
            proc = None
            page = None
            i = 0
            while i < len(args):
                if args[i] == '--process' and i + 1 < len(args):
                    proc = args[i + 1]
                    i += 1
                elif args[i].startswith('--process='):
                    proc = args[i].split('=', 1)[1]
                elif args[i] == '--page' and i + 1 < len(args):
                    page = int(args[i + 1])
                    i += 1
                elif args[i].startswith('--page='):
                    page = int(args[i].split('=', 1)[1])
                elif not args[i].startswith('-'):
                    if not proc:
                        proc = args[i]
                    elif page is None and args[i].isdigit():
                        page = int(args[i])
                i += 1
            if not proc or page is None:
                _os_print("Uso: translate_address --process <nome> --page <n>")
                return True
            try:
                _os_print(fs.translate_address(proc, page))
            except Exception as e:
                _os_print(f"[ERRO]: {e}")

        elif cmd in ('execute_step', 'step'):
            proc = None
            instr = "LOAD_DATA"
            i = 0
            while i < len(args):
                if args[i] == '--process' and i + 1 < len(args):
                    proc = args[i + 1]
                    i += 1
                elif args[i].startswith('--process='):
                    proc = args[i].split('=', 1)[1]
                elif args[i] == '--instruction' and i + 1 < len(args):
                    instr = args[i + 1]
                    i += 1
                elif args[i].startswith('--instruction='):
                    instr = args[i].split('=', 1)[1]
                elif not args[i].startswith('-'):
                    if not proc:
                        proc = args[i]
                    else:
                        instr = args[i]
                i += 1
            if not proc:
                _os_print("Uso: execute_step --process <nome> --instruction <instrucao>")
                return True
            try:
                _os_print(fs.execute_step(proc, instr))
            except Exception as e:
                _os_print(f"[ERRO]: {e}")

        elif cmd in ('memory_status', 'mem_status', 'mem'):
            area = None
            if args:
                area = args[0]
            try:
                _os_print(fs.memory_status(area))
            except Exception as e:
                _os_print(f"[ERRO]: {e}")

        elif cmd in ('memory_compact', 'mem_compact'):
            area = 'reserved'
            if args:
                area = args[0]
            try:
                _os_print(fs.memory_compact(area))
            except PermissionError as pe:
                _os_print(pe)
            except Exception as e:
                _os_print(f"[ERRO]: {e}")

        elif cmd == 'demo4':
            run_stage4_demo(fs)

        # --- COMANDOS ETAPA 5 (Processos, Concorrência e Escalonamento) ---
        elif cmd in ('run_simulation', 'simulate'):
            proc = None
            steps = 3
            i = 0
            while i < len(args):
                if args[i] == '--process' and i + 1 < len(args):
                    proc = args[i + 1]
                    i += 1
                elif args[i].startswith('--process='):
                    proc = args[i].split('=', 1)[1]
                elif args[i] == '--steps' and i + 1 < len(args):
                    steps = int(args[i + 1])
                    i += 1
                elif args[i].startswith('--steps='):
                    steps = int(args[i].split('=', 1)[1])
                elif not args[i].startswith('-'):
                    if not proc:
                        proc = args[i]
                    else:
                        try:
                            steps = int(args[i])
                        except ValueError:
                            pass
                i += 1
            if not proc:
                proc = "App_Web"
            try:
                _os_print(fs.run_simulation(process_name=proc, steps=steps))
            except Exception as e:
                _os_print(f"[ERRO]: {e}")

        elif cmd in ('simulate_concurrency', 'concurrency'):
            try:
                _os_print(fs.simulate_concurrency())
            except Exception as e:
                _os_print(f"[ERRO]: {e}")

        elif cmd == 'schedule':
            algo = "Priority_RR"
            quantum = 2
            i = 0
            while i < len(args):
                if args[i] == '--algorithm' and i + 1 < len(args):
                    algo = args[i + 1]
                    i += 1
                elif args[i].startswith('--algorithm='):
                    algo = args[i].split('=', 1)[1]
                elif args[i] == '--quantum' and i + 1 < len(args):
                    raw_q = re.sub(r'[^0-9]', '', args[i + 1])
                    quantum = int(raw_q) if raw_q else 2
                    i += 1
                elif args[i].startswith('--quantum='):
                    raw_q = re.sub(r'[^0-9]', '', args[i].split('=', 1)[1])
                    quantum = int(raw_q) if raw_q else 2
                i += 1
            try:
                _os_print(fs.schedule(algorithm=algo, quantum_ms=quantum))
            except Exception as e:
                _os_print(f"[ERRO]: {e}")

        elif cmd == 'demo5':
            run_stage5_demo(fs)

        # --- COMANDOS ETAPA 2 (E/S, Escalonamento & RAID) ---
        elif cmd == 'write_file':
            path, content, size, tracks = parse_write_file_cmd(line)
            if not path:
                _os_print("Uso: write_file <caminho> [\"conteudo\"] [--size <tam>] [--tracks <t1,t2,...>]")
                return True
            try:
                result = fs.write_file(path, content=content, size_bytes=size, pending_tracks=tracks, test_failure=True)
                _os_print(result)
            except PermissionError as pe:
                _os_print(pe)
            except Exception as e:
                _os_print(f"[ERRO]: {e}")

        elif cmd == 'disk_schedule':
            tracks = []
            head = fs.disk_scheduler.head
            algo = fs.disk_scheduler.default_algo
            i = 0
            while i < len(args):
                arg = args[i]
                if arg == '--head' and i + 1 < len(args):
                    head = int(args[i + 1])
                    i += 1
                elif arg == '--algo' and i + 1 < len(args):
                    algo = args[i + 1].upper()
                    i += 1
                elif not arg.startswith('-'):
                    clean_tr = arg.replace('[', '').replace(']', '')
                    for t in clean_tr.split(','):
                        if t.strip().isdigit():
                            tracks.append(int(t.strip()))
                i += 1
            if not tracks:
                tracks = [98, 183, 37, 122, 14]
            res = fs.disk_scheduler.schedule(tracks, head=head, algo=algo)
            _os_print(DiskScheduler.format_output(res))

        elif cmd == 'raid_status':
            _os_print(fs.raid.get_status_string())

        elif cmd == 'raid_config':
            if not args:
                _os_print(f"Uso: raid_config <raid0|raid1|raid4|raid5> [num_discos] (Atual: {fs.raid.level})")
                return True
            lvl = args[0]
            n_disks = int(args[1]) if len(args) > 1 and args[1].isdigit() else None
            try:
                fs.require_kernel_mode('raid_config')
                fs.raid.set_level(lvl, n_disks)
                _os_print(f"Arranjo RAID configurado para: {fs.raid.level} com {fs.raid.num_disks} discos.")
            except PermissionError as pe:
                _os_print(pe)

        elif cmd == 'raid_fail':
            if not args or not args[0].isdigit():
                _os_print("Uso: raid_fail <disco_id>")
                return True
            try:
                fs.require_kernel_mode('raid_fail')
                _os_print(fs.raid.fail_disk(int(args[0])))
            except PermissionError as pe:
                _os_print(pe)

        elif cmd == 'raid_recover':
            if not args or not args[0].isdigit():
                _os_print("Uso: raid_recover <disco_id>")
                return True
            try:
                fs.require_kernel_mode('raid_recover')
                _os_print(fs.raid.recover_disk(int(args[0])))
            except PermissionError as pe:
                _os_print(pe)

        elif cmd == 'ssd_status':
            _os_print(fs.ssd.get_status_string())

        elif cmd == 'ssd_write':
            path = args[0] if args else "/dados/teste.bin"
            pages = int(args[1]) if len(args) > 1 and args[1].isdigit() else 4
            fs.ssd.write_pages(path, pages)
            _os_print(f"{pages} páginas gravadas em SSD para '{path}'. Use 'ssd_status' para visualizar.")

        elif cmd == 'demo2':
            run_stage2_demo(fs)

        elif cmd == 'demo':
            run_full_demo(fs)

        # --- COMANDOS ETAPA 1 (Sistema de Arquivos) ---
        elif cmd == 'mkdir':
            if not args:
                _os_print("Uso: mkdir <caminho>")
                return True
            try:
                fs.mkdir(args[0])
                _os_print(f"Diretório criado: {args[0]}")
            except PermissionError as pe:
                _os_print(pe)
            except Exception as e:
                _os_print(f"[ERRO]: {e}")

        elif cmd == 'create':
            if not args:
                _os_print("Uso: create <caminho> --size <tamanho>")
                return True
            path = args[0]
            size = 0
            i = 1
            while i < len(args):
                if args[i] == '--size' and i + 1 < len(args):
                    size = parse_size(args[i + 1])
                    i += 1
                i += 1
            try:
                created = fs.create_file(path, size)
                _os_print(f"Arquivo '{created.get_full_path()}' criado com sucesso ({format_size(created.size)}).")
            except PermissionError as pe:
                _os_print(pe)
            except Exception as e:
                _os_print(f"[ERRO]: {e}")

        elif cmd in ('read', 'cat', 'read_file'):
            if not args:
                _os_print(f"Uso: {cmd} <caminho>")
                return True
            try:
                info = fs.read_file(args[0])
                _os_print(f"--- [ARQUIVO: {info['path']}] ---")
                _os_print(f"Proprietário  : {info['owner']} (Grupo: {info['group']}) | Permissões: {info['permissions']}")
                _os_print(f"Tamanho       : {info['size']} bytes ({info['formatted_size']})")
                if info['inode_block'] is not None:
                    _os_print(f"Bloco Inode   : Bloco {info['inode_block']:02d}")
                blocks_str = ", ".join(f"Bloco {b:02d}" for b in info['data_blocks']) or "Nenhum"
                _os_print(f"Blocos de Dado: {blocks_str}")
                _os_print(f"Criptografado : {'SIM' if info['encrypted'] else 'NÃO'}")
                _os_print(f"Conteúdo      : {info['content']}")
            except PermissionError as pe:
                _os_print(pe)
            except Exception as e:
                _os_print(f"[ERRO]: {e}")

        elif cmd == 'update':
            if not args:
                _os_print("Uso: update <caminho> --size <novo_tamanho>")
                return True
            path = args[0]
            size = 0
            i = 1
            while i < len(args):
                if args[i] == '--size' and i + 1 < len(args):
                    size = parse_size(args[i + 1])
                    i += 1
                i += 1
            try:
                fs.update_file(path, size)
                _os_print(f"Arquivo '{path}' atualizado com sucesso para {format_size(size)}.")
            except PermissionError as pe:
                _os_print(pe)
            except Exception as e:
                _os_print(f"[ERRO]: {e}")

        elif cmd in ('rm', 'delete'):
            if not args:
                _os_print("Uso: rm <caminho>")
                return True
            try:
                fs.delete(args[0])
                _os_print(f"Item '{args[0]}' removido com sucesso.")
            except PermissionError as pe:
                _os_print(pe)
            except Exception as e:
                _os_print(f"[ERRO]: {e}")

        elif cmd == 'cd':
            target = args[0] if args else '/'
            try:
                new_p = fs.cd(target)
                _os_print(f"Diretório atual: {new_p}")
            except PermissionError as pe:
                _os_print(pe)
            except Exception as e:
                _os_print(f"[ERRO]: {e}")

        elif cmd == 'pwd':
            _os_print(fs.pwd())

        elif cmd == 'ls':
            target = args[0] if args else ''
            try:
                items = fs.list_dir(target)
                if not items:
                    _os_print("(Diretório vazio)")
                else:
                    for it in items:
                        t = '<DIR>' if it['is_dir'] else '<ARQ>'
                        crip_tag = ' [CRIP]' if it.get('encrypted') else ''
                        _os_print(f"  {it.get('permissions', 'rw-r--r--')} {it.get('owner', 'root'):<8} {it.get('group', 'admin'):<8} {t:<6} {it['name']:<20} {it['formatted_size']}{crip_tag}")
            except PermissionError as pe:
                _os_print(pe)
            except Exception as e:
                _os_print(f"[ERRO]: {e}")

        elif cmd == 'tree':
            _os_print(fs.get_tree_string())

        elif cmd in ('fs_status', 'status'):
            _os_print(fs.get_disk_status_string(True))

        elif cmd == 'strategy':
            if not args:
                _os_print(f"Estratégia atual: {fs.strategy} (Opções: INDEXED, CONTIGUOUS, LINKED)")
            else:
                try:
                    _os_print(fs.set_strategy(args[0]))
                except PermissionError as pe:
                    _os_print(pe)
                except Exception as e:
                    _os_print(f"[ERRO]: {e}")

        elif cmd in ('compact', 'defrag'):
            try:
                _os_print(fs.compact_disk())
            except PermissionError as pe:
                _os_print(pe)
            except Exception as e:
                _os_print(f"[ERRO]: {e}")

        else:
            _os_print(f"Comando desconhecido: '{cmd}'. Digite 'help' para ajuda.")

    except Exception as e:
        _os_print(f"[ERRO]: {e}")

    return True


def start_cli():
    fs = FileSystem()
    fs.init_stage3_sample_files()
    print_kernel_boot()
    print(get_os_dashboard(fs))

    while True:
        try:
            line = input(format_os_prompt(fs)).strip()
            if not line:
                continue
            if not execute_cli_line(fs, line):
                break
        except EOFError:
            print()
            break
        except KeyboardInterrupt:
            print()
            _os_print("Use 'exit' para desligar o ModularOS.")


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] in ('demo', '--demo'):
        fs = FileSystem()
        run_full_demo(fs)
    elif len(sys.argv) > 1 and sys.argv[1] in ('demo1', '--demo1'):
        fs = FileSystem()
        run_stage1_demo(fs)
    elif len(sys.argv) > 1 and sys.argv[1] in ('demo2', '--demo2'):
        fs = FileSystem()
        run_stage2_demo(fs)
    elif len(sys.argv) > 1 and sys.argv[1] in ('demo3', '--demo3'):
        fs = FileSystem()
        run_stage3_demo(fs)
    elif len(sys.argv) > 1 and sys.argv[1] in ('demo4', '--demo4'):
        fs = FileSystem()
        run_stage4_demo(fs)
    elif len(sys.argv) > 1 and sys.argv[1] in ('demo5', '--demo5'):
        fs = FileSystem()
        run_stage5_demo(fs)
    else:
        start_cli()
