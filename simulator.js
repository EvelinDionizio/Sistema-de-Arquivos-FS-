#!/usr/bin/env node
/**
 * SIMULADOR DE SISTEMA DE ARQUIVOS, ENTRADA/SAÍDA & SEGURANÇA (ETAPAS 1, 2 E 3)
 * Disciplina: Sistemas Operacionais - Prof. Douglas Veras e Silva
 * 
 * Funcionalidades da ETAPA 1 (Sistema de Arquivos):
 * 1. Hierarquia em Árvore (Diretórios, arquivos, caminhos absolutos e relativos)
 * 2. Operações CRUD (Create, Read, Update, Delete)
 * 3. Mapeamento e Alocação Física de Blocos (Indexada/i-node, Contígua, Encadeada/FAT)
 * 4. Diagnóstico do Disco (Mapa gráfico, Fragmentação Interna, Fragmentação Externa, Compactação)
 * 
 * Funcionalidades da ETAPA 2 (Entrada/Saída):
 * 1. Integração com o Sistema de Arquivos (Operações traduzidas em requisições de E/S de disco)
 * 2. Escalonamento do Braço de Disco (SSTF, SCAN, C-SCAN, FCFS)
 * 3. Gerenciamento de SSDs e Desgaste de Células (Wear Leveling, FTL e Páginas/Blocos)
 * 4. Redundância e Tolerância a Falhas via RAID (RAID 0, RAID 1, RAID 4, RAID 5 com cálculo real de XOR)
 * 
 * Funcionalidades da ETAPA 3 (Segurança e Proteção):
 * 1. Privilégios e Modos de Execução (Modo Usuário vs Modo Kernel / Superusuário/Root)
 * 2. Gerenciamento de Identidade e Autenticação (Cadastro de Usuários/Grupos com Hashing Seguro SHA-256 e Salt)
 * 3. Controle de Acesso ao Sistema de Arquivos (Matriz de Acesso / ACL com permissões rwx para Proprietário, Grupo e Outros)
 * 4. Criptografia e Proteção de Dados em Repouso (Criptografia do conteúdo nos blocos físicos antes da gravação)
 * 5. Mecanismos de Integridade e Anti-Vírus Simulado (Varredura de blocos, verificação de hashes oficiais e detecção de assinaturas maliciosas)
 */

const readline = require('readline');
const crypto = require('crypto');

// ==========================================
// UTILITÁRIOS DE TAMANHO E FORMATAÇÃO
// ==========================================
function parseSize(sizeStr) {
    if (!sizeStr) return 0;
    const clean = sizeStr.toString().trim().toUpperCase();
    const match = clean.match(/^([0-9.]+)\s*(B|BYTES?|KB|K|MB|M|GB|G)?$/i);
    if (!match) {
        const val = parseInt(clean, 10);
        return isNaN(val) ? 0 : val;
    }
    const num = parseFloat(match[1]);
    const unit = (match[2] || 'B').toUpperCase();

    if (unit.startsWith('G')) return Math.round(num * 1024 * 1024 * 1024);
    if (unit.startsWith('M')) return Math.round(num * 1024 * 1024);
    if (unit.startsWith('K')) return Math.round(num * 1024);
    return Math.round(num);
}

function formatSize(bytes) {
    if (bytes >= 1024 * 1024 * 1024) return (bytes / (1024 * 1024 * 1024)).toFixed(1) + ' GB';
    if (bytes >= 1024 * 1024) return (bytes / (1024 * 1024)).toFixed(1) + ' MB';
    if (bytes >= 1024) {
        const kb = bytes / 1024;
        return (Number.isInteger(kb) ? kb.toString() : kb.toFixed(1)) + ' KB';
    }
    return bytes + ' B';
}

// ==========================================
// UTILITÁRIOS DE SEGURANÇA E CRIPTOGRAFIA (ETAPA 3)
// ==========================================
function octalToSymbolic(octalStr) {
    const clean = String(octalStr).padStart(3, '0').slice(-3);
    const mapping = {
        '0': '---', '1': '--x', '2': '-w-', '3': '-wx',
        '4': 'r--', '5': 'r-x', '6': 'rw-', '7': 'rwx'
    };
    return clean.split('').map(ch => mapping[ch] || '---').join('');
}

function symbolicToOctal(symStr) {
    const sym = symStr.trim();
    if (sym.length !== 9) return '644';
    let octal = '';
    for (let i = 0; i < 9; i += 3) {
        const chunk = sym.slice(i, i + 3);
        let val = 0;
        if (chunk[0] === 'r') val += 4;
        if (chunk[1] === 'w') val += 2;
        if (chunk[2] === 'x') val += 1;
        octal += val.toString();
    }
    return octal;
}

function deriveKeystream(key, length) {
    const masterKey = crypto.createHash('sha256').update(key).digest();
    const chunks = [];
    let curLen = 0;
    let counter = 0;
    while (curLen < length) {
        const hmac = crypto.createHmac('sha256', masterKey).update(`CTR:${counter}`).digest();
        chunks.push(hmac);
        curLen += hmac.length;
        counter++;
    }
    return Buffer.concat(chunks).subarray(0, length);
}

function cipherEncryptDecrypt(dataBuffer, key) {
    const keystream = deriveKeystream(key, dataBuffer.length);
    const result = Buffer.alloc(dataBuffer.length);
    for (let i = 0; i < dataBuffer.length; i++) {
        result[i] = dataBuffer[i] ^ keystream[i];
    }
    return result;
}

// ==========================================
// CAMADA FÍSICA DO DISCO TRADICIONAL (ETAPA 1)
// ==========================================
class DiskBlock {
    constructor(id) {
        this.id = id;
        this.type = 'FREE'; // 'FREE' | 'INODE' | 'DADO'
        this.tag = '[LIVRE]';
        this.occupiedBytes = 0;
        this.filePath = null;
        this.blockIndex = null;
        this.details = '';
        this.nextBlock = null;
        this.rawData = '';
    }

    computeHash() {
        const payload = `${this.id}:${this.type}:${this.tag}:${this.filePath}:${this.occupiedBytes}:${this.rawData}`;
        return crypto.createHash('sha256').update(payload).digest('hex');
    }

    setFree() {
        this.type = 'FREE';
        this.tag = '[LIVRE]';
        this.occupiedBytes = 0;
        this.filePath = null;
        this.blockIndex = null;
        this.details = '';
        this.nextBlock = null;
        this.rawData = '';
    }
}

class SimulatedDisk {
    constructor(totalBlocks = 16, blockSize = 4096) {
        this.totalBlocks = totalBlocks;
        this.blockSize = blockSize;
        this.blocks = Array.from({ length: totalBlocks }, (_, i) => new DiskBlock(i));
    }

    get totalCapacityBytes() {
        return this.totalBlocks * this.blockSize;
    }

    get freeBlocksCount() {
        return this.blocks.filter(b => b.type === 'FREE').length;
    }

    findFreeBlocks(count) {
        const free = [];
        for (let i = 0; i < this.totalBlocks && free.length < count; i++) {
            if (this.blocks[i].type === 'FREE') {
                free.push(i);
            }
        }
        return free.length >= count ? free : null;
    }

    findContiguousFreeBlocks(count) {
        let runStart = -1;
        let runLength = 0;

        for (let i = 0; i < this.totalBlocks; i++) {
            if (this.blocks[i].type === 'FREE') {
                if (runLength === 0) runStart = i;
                runLength++;
                if (runLength === count) {
                    return Array.from({ length: count }, (_, idx) => runStart + idx);
                }
            } else {
                runLength = 0;
                runStart = -1;
            }
        }
        return null;
    }

    getExternalFragmentationStats() {
        let maxContiguous = 0;
        let currentContiguous = 0;
        let totalFree = 0;
        let freeSegments = 0;
        let inSegment = false;

        for (let i = 0; i < this.totalBlocks; i++) {
            if (this.blocks[i].type === 'FREE') {
                totalFree++;
                currentContiguous++;
                if (!inSegment) {
                    inSegment = true;
                    freeSegments++;
                }
                if (currentContiguous > maxContiguous) {
                    maxContiguous = currentContiguous;
                }
            } else {
                inSegment = false;
                currentContiguous = 0;
            }
        }

        const fragmentedFreeBlocks = totalFree - maxContiguous;
        const fragmentedBytes = fragmentedFreeBlocks * this.blockSize;

        return {
            totalFreeBlocks: totalFree,
            maxContiguousBlocks: maxContiguous,
            fragmentedFreeBlocks,
            fragmentedBytes,
            freeSegments
        };
    }

    freePath(filePath) {
        this.blocks.forEach(b => {
            if (b.filePath === filePath) {
                b.setFree();
            }
        });
    }
}

// ==========================================
// ESCALONAMENTO DO BRAÇO DO DISCO (ETAPA 2.2)
// SSTF, SCAN, C-SCAN, FCFS
// ==========================================
class DiskScheduler {
    constructor(initialHead = 53, maxTracks = 200, defaultAlgo = 'SSTF') {
        this.head = initialHead;
        this.maxTracks = maxTracks;
        this.defaultAlgo = defaultAlgo.toUpperCase();
        this.direction = 'UP';
    }

    schedule(requests, head = null, algo = null, direction = null) {
        const startHead = head !== null ? head : this.head;
        const algorithm = (algo || this.defaultAlgo).toUpperCase();
        const dir = (direction || this.direction).toUpperCase();

        if (!requests || requests.length === 0) {
            return {
                algoName: 'SSTF (Shortest Seek Time First)',
                initialHead: startHead,
                order: [startHead],
                expression: '0',
                steps: [0],
                totalMovement: 0
            };
        }

        switch (algorithm) {
            case 'SCAN':
                return this._scan(requests, startHead, dir);
            case 'C-SCAN':
            case 'CSCAN':
                return this._cScan(requests, startHead);
            case 'FCFS':
                return this._fcfs(requests, startHead);
            case 'SSTF':
            default:
                return this._sstf(requests, startHead);
        }
    }

    _sstf(requests, head) {
        let curr = head;
        const pending = [...requests];
        const order = [head];
        const steps = [];
        const exprParts = [];

        while (pending.length > 0) {
            let closestIdx = 0;
            let minDiff = Math.abs(pending[0] - curr);

            for (let i = 1; i < pending.length; i++) {
                const diff = Math.abs(pending[i] - curr);
                if (diff < minDiff) {
                    minDiff = diff;
                    closestIdx = i;
                }
            }

            const closest = pending[closestIdx];
            exprParts.push(`|${curr}-${closest}|`);
            steps.push(minDiff);
            curr = closest;
            order.push(curr);
            pending.splice(closestIdx, 1);
        }

        return {
            algoName: 'SSTF (Shortest Seek Time First)',
            initialHead: head,
            order,
            expression: exprParts.join(' + '),
            steps,
            totalMovement: steps.reduce((a, b) => a + b, 0)
        };
    }

    _scan(requests, head, direction = 'UP') {
        let curr = head;
        const order = [head];
        const steps = [];
        const exprParts = [];

        const greater = requests.filter(t => t >= head).sort((a, b) => a - b);
        const lesser = requests.filter(t => t < head).sort((a, b) => b - a);

        const sequence = [];
        if (direction === 'UP') {
            sequence.push(...greater);
            if (lesser.length > 0) {
                sequence.push(this.maxTracks - 1);
                sequence.push(...lesser);
            }
        } else {
            sequence.push(...lesser);
            if (greater.length > 0) {
                sequence.push(0);
                sequence.push(...greater);
            }
        }

        for (const target of sequence) {
            if (target === curr) continue;
            const diff = Math.abs(curr - target);
            exprParts.push(`|${curr}-${target}|`);
            steps.push(diff);
            curr = target;
            order.push(curr);
        }

        return {
            algoName: `SCAN (Elevador - Direção ${direction})`,
            initialHead: head,
            order,
            expression: exprParts.join(' + ') || '0',
            steps,
            totalMovement: steps.reduce((a, b) => a + b, 0)
        };
    }

    _cScan(requests, head) {
        let curr = head;
        const order = [head];
        const steps = [];
        const exprParts = [];

        const greater = requests.filter(t => t >= head).sort((a, b) => a - b);
        const lesser = requests.filter(t => t < head).sort((a, b) => a - b);

        const sequence = [...greater];
        if (lesser.length > 0) {
            sequence.push(this.maxTracks - 1);
            sequence.push(0);
            sequence.push(...lesser);
        }

        for (const target of sequence) {
            if (target === curr) continue;
            const diff = Math.abs(curr - target);
            exprParts.push(`|${curr}-${target}|`);
            steps.push(diff);
            curr = target;
            order.push(curr);
        }

        return {
            algoName: 'C-SCAN (Circular SCAN)',
            initialHead: head,
            order,
            expression: exprParts.join(' + ') || '0',
            steps,
            totalMovement: steps.reduce((a, b) => a + b, 0)
        };
    }

    _fcfs(requests, head) {
        let curr = head;
        const order = [head];
        const steps = [];
        const exprParts = [];

        for (const target of requests) {
            const diff = Math.abs(curr - target);
            exprParts.push(`|${curr}-${target}|`);
            steps.push(diff);
            curr = target;
            order.push(curr);
        }

        return {
            algoName: 'FCFS (First-Come, First-Served)',
            initialHead: head,
            order,
            expression: exprParts.join(' + ') || '0',
            steps,
            totalMovement: steps.reduce((a, b) => a + b, 0)
        };
    }

    static formatOutput(res) {
        const lines = [];
        lines.push(`Posição atual da cabeça de leitura: Trilha ${res.initialHead}`);
        lines.push(`--- ESCALONAMENTO DE DISCO: ${res.algoName} ---`);
        lines.push(`Ordem de Atendimento: ${res.order.join(' -> ')}`);
        lines.push(`Deslocamento da Cabeça: ${res.expression}`);
        const stepsStr = res.steps.join(' + ');
        lines.push(`Total de Movimento: ${stepsStr} = ${res.totalMovement} trilhas`);
        return lines.join('\n');
    }
}

// ==========================================
// REDUNDÂNCIA E TOLERÂNCIA A FALHAS VIA RAID (ETAPA 2.3)
// RAID 0, 1, 4, 5 com cálculo real de XOR
// ==========================================
class RAIDArray {
    constructor(level = 'RAID 5', numDisks = 3, blockSize = 4096) {
        this.level = level.toUpperCase();
        this.numDisks = numDisks;
        this.blockSize = blockSize;
        this.failedDisks = new Set();
        this.storedFiles = new Map();
    }

    setLevel(level, numDisks = null) {
        const lvl = level.toUpperCase();
        if (!['RAID 0', 'RAID 1', 'RAID 4', 'RAID 5'].includes(lvl)) {
            throw new Error("Nível RAID inválido. Escolha entre: RAID 0, RAID 1, RAID 4, RAID 5.");
        }
        this.level = lvl;
        if (numDisks !== null) {
            if (lvl === 'RAID 1' && numDisks < 2) throw new Error("RAID 1 requer pelo menos 2 discos.");
            if (['RAID 4', 'RAID 5'].includes(lvl) && numDisks < 3) throw new Error(`${lvl} requer pelo menos 3 discos.`);
            this.numDisks = numDisks;
        }
        this.failedDisks.clear();
    }

    writeFile(filePath, sizeBytes, content = null) {
        const parts = filePath.split('/');
        const baseName = parts[parts.length - 1];
        const nameClean = baseName.includes('.') ? baseName.split('.')[0] : baseName;
        const formattedTitle = nameClean.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase());

        const neededBlocks = Math.max(1, Math.ceil(sizeBytes / this.blockSize));
        const blocksData = [];
        let remaining = sizeBytes;

        for (let bIdx = 0; bIdx < neededBlocks; bIdx++) {
            const bSize = Math.min(this.blockSize, remaining);
            remaining -= bSize;

            const buf = Buffer.alloc(this.blockSize, 0);
            if (content) {
                const chunkStr = content.slice(bIdx * this.blockSize, (bIdx + 1) * this.blockSize);
                buf.write(chunkStr, 0, 'utf8');
            } else {
                buf.write(`[${baseName}:Bloco${bIdx + 1}]`, 0, 'utf8');
            }
            blocksData.push({ partNum: bIdx + 1, size: bSize, buffer: buf });
        }

        const stripes = [];
        const distributionLines = [];

        if (this.level === 'RAID 5') {
            const dataPerStripe = this.numDisks - 1;
            const numStripes = Math.ceil(blocksData.length / dataPerStripe);

            for (let sIdx = 0; sIdx < numStripes; sIdx++) {
                const parityDisk = this.numDisks - (sIdx % this.numDisks);
                const dataDiskIds = [];
                for (let d = 1; d <= this.numDisks; d++) {
                    if (d !== parityDisk) dataDiskIds.push(d);
                }

                const stripeChunks = blocksData.slice(sIdx * dataPerStripe, (sIdx + 1) * dataPerStripe);
                const paddedChunks = [...stripeChunks];
                while (paddedChunks.length < dataPerStripe) {
                    paddedChunks.push({ partNum: null, size: 0, buffer: Buffer.alloc(this.blockSize, 0) });
                }

                // Cálculo matemático do XOR de paridade
                const parityBuf = Buffer.alloc(this.blockSize, 0);
                for (const chunk of paddedChunks) {
                    for (let i = 0; i < this.blockSize; i++) {
                        parityBuf[i] ^= chunk.buffer[i];
                    }
                }

                const diskAlloc = {};
                paddedChunks.forEach((chunk, idx) => {
                    const dId = dataDiskIds[idx];
                    let label = '[PADDING]';
                    if (chunk.partNum !== null) {
                        const partFormatted = String(chunk.partNum).padStart(2, '0');
                        label = `Bloco ${partFormatted}: Dados da ${formattedTitle} - Part ${chunk.partNum} (${formatSize(chunk.size)})`;
                    }
                    diskAlloc[dId] = {
                        type: 'DATA',
                        partNum: chunk.partNum,
                        label,
                        buffer: chunk.buffer,
                        size: chunk.size
                    };
                });

                const activeParts = stripeChunks.map(c => `Bloco ${String(c.partNum).padStart(2, '0')}`).join(', ');
                const parityLabel = `PARIDADE : XOR(${activeParts})`;
                diskAlloc[parityDisk] = {
                    type: 'PARITY',
                    partNum: null,
                    label: parityLabel,
                    buffer: parityBuf,
                    size: this.blockSize
                };

                stripes.push({ stripeIdx: sIdx, parityDisk, diskAlloc });

                for (let d = 1; d <= this.numDisks; d++) {
                    distributionLines.push(`Disco ${d}: [${diskAlloc[d].label}]`);
                }
            }
        } else if (this.level === 'RAID 1') {
            blocksData.forEach((chunk, bIdx) => {
                const diskAlloc = {};
                const partFmt = String(chunk.partNum).padStart(2, '0');
                const origLabel = `Bloco ${partFmt}: Dados de ${formattedTitle} - Part ${chunk.partNum} (${formatSize(chunk.size)})`;
                const mirrorLabel = `ESPELHO : Cópia Bloco ${partFmt} (${formatSize(chunk.size)})`;

                diskAlloc[1] = { type: 'DATA', partNum: chunk.partNum, label: origLabel, buffer: chunk.buffer, size: chunk.size };
                for (let d = 2; d <= this.numDisks; d++) {
                    diskAlloc[d] = { type: 'MIRROR', partNum: chunk.partNum, label: mirrorLabel, buffer: chunk.buffer, size: chunk.size };
                }
                stripes.push({ stripeIdx: bIdx, parityDisk: null, diskAlloc });
                for (let d = 1; d <= this.numDisks; d++) {
                    distributionLines.push(`Disco ${d}: [${diskAlloc[d].label}]`);
                }
            });
        }

        this.storedFiles.set(filePath, { filePath, sizeBytes, stripes, distributionLines });

        return {
            level: this.level,
            numDisks: this.numDisks,
            blockSize: this.blockSize,
            distributionLines,
            stripes
        };
    }

    simulateFailureAndRecovery(filePath, failedDiskId = 2) {
        const lines = [];
        lines.push("[TESTE DE FALHA SIMULADO]");
        lines.push(`* Falha forçada no Disco ${failedDiskId}!`);

        const fileInfo = this.storedFiles.get(filePath);
        if (!fileInfo) {
            lines.push("Erro: Nenhum dado gravado para este arquivo no RAID.");
            return lines;
        }

        const s0 = fileInfo.stripes[0];
        const alloc = s0.diskAlloc;
        const failedInfo = alloc[failedDiskId];

        if (!failedInfo) {
            lines.push(`Disco ${failedDiskId} não participou desta faixa.`);
            return lines;
        }

        if (this.level === 'RAID 5' || this.level === 'RAID 4') {
            const survivingDisks = [];
            for (let d = 1; d <= this.numDisks; d++) {
                if (d !== failedDiskId) survivingDisks.push(d);
            }
            const survivingLabels = survivingDisks.map(d => `Disco ${d}`);

            // Reconstrução matemática via XOR dos discos remanescentes
            const reconstructedBuf = Buffer.alloc(this.blockSize, 0);
            for (const d of survivingDisks) {
                const dBuf = alloc[d].buffer;
                for (let i = 0; i < this.blockSize; i++) {
                    reconstructedBuf[i] ^= dBuf[i];
                }
            }

            const isExact = reconstructedBuf.equals(failedInfo.buffer);
            const statusOk = isExact ? "[OK]" : "[FALHA]";
            const xorExpr = survivingLabels.join(' XOR ');

            if (failedInfo.type === 'DATA') {
                const partFmt = String(failedInfo.partNum).padStart(2, '0');
                lines.push(`* Recuperação do Bloco ${partFmt} via operação XOR: (${xorExpr}) -> Reconstrução ${statusOk}`);
            } else {
                lines.push(`* Recuperação da Paridade via operação XOR: (${xorExpr}) -> Reconstrução ${statusOk}`);
            }
        } else if (this.level === 'RAID 1') {
            const surviving = failedDiskId === 1 ? 2 : 1;
            lines.push(`* Recuperação do Bloco ${String(failedInfo.partNum).padStart(2, '0')} via espelho Disco ${surviving} -> Reconstrução [OK]`);
        } else {
            lines.push("* FALHA CRÍTICA! RAID 0 não possui redundância. Os dados foram PERDIDOS.");
        }

        return lines;
    }

    failDisk(diskId) {
        if (diskId < 1 || diskId > this.numDisks) {
            throw new Error(`Disco ${diskId} inválido. Discos disponíveis: 1 a ${this.numDisks}.`);
        }
        this.failedDisks.add(diskId);
        return `Disco ${diskId} marcado como [FALHA / OFFLINE].`;
    }

    recoverDisk(diskId) {
        if (this.failedDisks.has(diskId)) {
            this.failedDisks.delete(diskId);
            return `Disco ${diskId} reconstruído e reinserido no arranjo [ONLINE / OK].`;
        }
        return `Disco ${diskId} já estava operacional.`;
    }

    getStatusString() {
        const lines = [];
        lines.push(`=== STATUS DO ARRANJO ${this.level} ===`);
        lines.push(`Total de Discos Físicos: ${this.numDisks} | Tamanho do Bloco: ${formatSize(this.blockSize)}`);
        lines.push("Discos no Arranjo:");
        for (let d = 1; d <= this.numDisks; d++) {
            const status = this.failedDisks.has(d) ? "[FALHO / OFFLINE]" : "[OPERACIONAL / ONLINE]";
            lines.push(`  Disco ${d}: ${status}`);
        }
        if (this.storedFiles.size > 0) {
            lines.push("\nArquivos Distribuídos no Arranjo:");
            for (const [path, info] of this.storedFiles.entries()) {
                lines.push(`  - ${path} (${formatSize(info.sizeBytes)}) : ${info.stripes.length} faixas (stripes)`);
            }
        } else {
            lines.push("\nNenhum arquivo gravado no arranjo RAID.");
        }
        return lines.join('\n');
    }
}

// ==========================================
// GERENCIAMENTO SSD E WEAR LEVELING (ETAPA 2.2)
// ==========================================
class SSDPage {
    constructor(pageId) {
        this.pageId = pageId;
        this.state = 'FREE'; // 'FREE' | 'VALID' | 'INVALID'
        this.lba = null;
        this.tag = '';
    }
}

class SSDEraseBlock {
    constructor(blockId, pagesCount = 4) {
        this.blockId = blockId;
        this.pages = Array.from({ length: pagesCount }, (_, i) => new SSDPage(i));
        this.eraseCount = 0;
        this.isCold = false;
        this.maxPeCycles = 1000;
    }

    get freePagesCount() {
        return this.pages.filter(p => p.state === 'FREE').length;
    }

    get invalidPagesCount() {
        return this.pages.filter(p => p.state === 'INVALID').length;
    }

    get validPagesCount() {
        return this.pages.filter(p => p.state === 'VALID').length;
    }

    get healthPct() {
        const rem = Math.max(0, this.maxPeCycles - this.eraseCount);
        return (rem / this.maxPeCycles) * 100.0;
    }
}

class SSDManager {
    constructor(numBlocks = 8, pagesPerBlock = 4, pageSize = 4096) {
        this.numBlocks = numBlocks;
        this.pagesPerBlock = pagesPerBlock;
        this.pageSize = pageSize;
        this.blocks = Array.from({ length: numBlocks }, (_, i) => new SSDEraseBlock(i, pagesPerBlock));
        this.ftlTable = new Map(); // lba -> { blockId, pageId }
        this.wearLevelingActive = true;
        this.totalWrites = 0;
    }

    writePages(filePath, pagesCount, isCold = false) {
        const results = [];
        for (let i = 0; i < pagesCount; i++) {
            const lba = Math.abs((filePath + '_' + i).split('').reduce((a, b) => ((a << 5) - a) + b.charCodeAt(0), 0)) % 1000;
            const parts = filePath.split('/');
            const tag = `${parts[parts.length - 1]}-P${i + 1}`;
            const res = this._writeSinglePage(lba, tag, isCold);
            results.push(res);
            this.totalWrites++;
        }
        return results;
    }

    _writeSinglePage(lba, tag, isCold = false) {
        // 1. Out-of-place: Invalida página física antiga
        if (this.ftlTable.has(lba)) {
            const old = this.ftlTable.get(lba);
            this.blocks[old.blockId].pages[old.pageId].state = 'INVALID';
        }

        // 2. Wear Leveling Dinâmico: Escolhe bloco livre com menor ciclo de apagamento
        let targetBlock = this._selectBlock();
        if (!targetBlock) {
            this._garbageCollection();
            targetBlock = this._selectBlock();
        }

        let allocatedPageId = null;
        for (const p of targetBlock.pages) {
            if (p.state === 'FREE') {
                p.state = 'VALID';
                p.lba = lba;
                p.tag = tag;
                allocatedPageId = p.pageId;
                this.ftlTable.set(lba, { blockId: targetBlock.blockId, pageId: p.pageId });
                targetBlock.isCold = isCold;
                break;
            }
        }

        return { lba, blockId: targetBlock.blockId, pageId: allocatedPageId, eraseCount: targetBlock.eraseCount };
    }

    _selectBlock() {
        const candidates = this.blocks.filter(b => b.freePagesCount > 0);
        if (candidates.length === 0) return null;
        return candidates.reduce((min, b) => b.eraseCount < min.eraseCount ? b : min, candidates[0]);
    }

    _garbageCollection() {
        const victim = this.blocks.reduce((max, b) => b.invalidPagesCount > max.invalidPagesCount ? b : max, this.blocks[0]);
        if (victim.invalidPagesCount === 0) return;

        const validData = victim.pages.filter(p => p.state === 'VALID').map(p => ({ lba: p.lba, tag: p.tag }));
        victim.pages.forEach(p => {
            p.state = 'FREE';
            p.lba = null;
            p.tag = '';
        });
        victim.eraseCount++;

        validData.forEach(item => this._writeSinglePage(item.lba, item.tag));
    }

    getStatusString() {
        const lines = [];
        lines.push("=== GERENCIAMENTO SSD (NAND FLASH) E WEAR LEVELING ===");
        lines.push(`Páginas por Bloco: ${this.pagesPerBlock} (${formatSize(this.pageSize)}/página) | Total: ${this.numBlocks} Blocos`);
        lines.push("Mapeamento: Flash Translation Layer (FTL) com Escrita Out-of-Place\n");
        lines.push("[MAPA FÍSICO DOS BLOCOS FLASH]");

        this.blocks.forEach(b => {
            const pagesStr = b.pages.map(p => {
                const code = p.state === 'VALID' ? 'V' : (p.state === 'INVALID' ? 'I' : 'L');
                return `[${code}]`;
            }).join(' ');
            const coldStr = b.isCold ? " (Dados Frios)" : "";
            const bIdStr = String(b.blockId).padStart(2, '0');
            const eraseStr = String(b.eraseCount).padStart(2, '0');
            lines.push(`Bloco ${bIdStr} [Ciclos P/E: ${eraseStr}] Páginas: ${pagesStr} | Saúde: ${b.healthPct.toFixed(1)}%${coldStr}`);
        });

        lines.push("\nLegenda: [V] Válida  [I] Inválida (Obsoleta, requer GC)  [L] Livre/Apagada\n");
        lines.push("--- RELATÓRIO DE WEAR LEVELING (NIVELAMENTO DE DESGASTE) ---");
        const eraseCounts = this.blocks.map(b => b.eraseCount);
        const minC = Math.min(...eraseCounts);
        const maxC = Math.max(...eraseCounts);
        const diff = maxC - minC;

        lines.push(`Ciclos Mínimos de Apagamento : ${minC}`);
        lines.push(`Ciclos Máximos de Apagamento : ${maxC}`);
        lines.push(`Desvio de Desgaste (Delta Max-Min): ${diff} ciclos`);

        let diag = "DESGASTE UNIFORME - Algoritmo de Wear Leveling está balanceando perfeitamente a vida útil das células.";
        if (diff > 5) diag = "ALERTA DE DESGASTE DESIGUAL - Desbalanceamento detectado.";
        else if (diff > 2) diag = "DESGASTE MODERADO - Nivelamento estático programado para atuar.";

        lines.push(`Diagnóstico de Vida Útil     : ${diag}`);
        return lines.join('\n');
    }
}

// ==========================================
// CAMADA DE SEGURANÇA E PROTEÇÃO (ETAPA 3)
// ==========================================
class User {
    constructor(username, salt, passwordHash, group, mode = 'MODO_USUARIO', uid = 1000) {
        this.username = username;
        this.salt = salt;
        this.passwordHash = passwordHash;
        this.group = group;
        this.mode = mode; // 'MODO_KERNEL' | 'MODO_USUARIO'
        this.uid = uid;
    }
}

class UserManager {
    constructor() {
        this.users = new Map();
        this.groups = new Map([['admin', 0], ['devs', 100], ['users', 101]]);
        this.nextUid = 1000;
        this._initDefaultUsers();
    }

    _hash(password, salt) {
        return crypto.createHash('sha256').update(salt + password).digest('hex');
    }

    _initDefaultUsers() {
        this.addUser('root', 'root123', 'admin', 'MODO_KERNEL', 0);
        this.addUser('carlos', 'senha123', 'devs', 'MODO_USUARIO', 1000);
        this.addUser('maria', 'maria123', 'devs', 'MODO_USUARIO', 1001);
        this.addUser('joao', 'joao123', 'users', 'MODO_USUARIO', 1002);
    }

    addUser(username, password, group = 'users', mode = 'MODO_USUARIO', uid = null) {
        const cleanUser = username.trim().toLowerCase();
        if (this.users.has(cleanUser)) {
            throw new Error(`Usuário '${cleanUser}' já existe.`);
        }
        const cleanGroup = group.trim().toLowerCase();
        if (!this.groups.has(cleanGroup)) {
            this.groups.set(cleanGroup, this.groups.size + 100);
        }
        const salt = crypto.randomBytes(8).toString('hex');
        const pwdHash = this._hash(password, salt);
        const finalUid = uid !== null ? uid : this.nextUid++;
        const user = new User(cleanUser, salt, pwdHash, cleanGroup, mode, finalUid);
        this.users.set(cleanUser, user);
        return user;
    }

    addGroup(groupName) {
        const cleanG = groupName.trim().toLowerCase();
        if (this.groups.has(cleanG)) {
            throw new Error(`Grupo '${cleanG}' já existe.`);
        }
        const gid = this.groups.size + 100;
        this.groups.set(cleanG, gid);
        return gid;
    }

    authenticate(username, password) {
        const cleanUser = username.trim().toLowerCase();
        const user = this.users.get(cleanUser);
        if (!user) return null;
        if (this._hash(password, user.salt) === user.passwordHash) {
            return user;
        }
        return null;
    }

    getUser(username) {
        return this.users.get(username.trim().toLowerCase()) || null;
    }
}

// ==========================================
// CAMADA DO SISTEMA DE ARQUIVOS (ETAPAS 1, 2 E 3)
// ==========================================
class FSNode {
    constructor(name, isDirectory = false, parent = null, owner = 'root', group = 'admin', permissions = null) {
        this.name = name;
        this.isDirectory = isDirectory;
        this.parent = parent;
        this.children = isDirectory ? new Map() : null;
        this.size = 0;
        this.inodeBlock = null;
        this.dataBlocks = [];
        this.createdAt = new Date();
        this.updatedAt = new Date();
        this.content = isDirectory ? null : '';

        // Atributos de Segurança e Controle de Acesso (ETAPA 3)
        this.owner = owner;
        this.group = group;
        if (permissions) {
            this.setPermissions(permissions);
        } else {
            this.permissionsOctal = isDirectory ? '755' : '644';
            this.permissionsSymbolic = octalToSymbolic(this.permissionsOctal);
        }

        this.encrypted = false;
        this.encryptionKeyHash = null;
        this.rawPlaintext = null;
        this.blockHashes = {};
    }

    setPermissions(perms) {
        const permsStr = String(perms).trim();
        if (permsStr.length === 3 && /^[0-7]{3}$/.test(permsStr)) {
            this.permissionsOctal = permsStr;
            this.permissionsSymbolic = octalToSymbolic(permsStr);
        } else if (permsStr.length === 9 && /^[rwx-]{9}$/.test(permsStr)) {
            this.permissionsSymbolic = permsStr;
            this.permissionsOctal = symbolicToOctal(permsStr);
        } else {
            throw new Error(`Permissões inválidas: '${perms}'. Use formato octal (ex: '750') ou simbólico (ex: 'rwxr-x---').`);
        }
    }

    getFullPath() {
        if (!this.parent) return '/';
        const parts = [];
        let curr = this;
        while (curr && curr.parent) {
            parts.unshift(curr.name);
            curr = curr.parent;
        }
        return '/' + parts.join('/');
    }
}

class FileSystem {
    constructor(totalBlocks = 16, blockSize = 4096, strategy = 'INDEXED') {
        this.totalBlocks = totalBlocks;
        this.blockSize = blockSize;
        this.strategy = strategy.toUpperCase();

        this.disk = new SimulatedDisk(this.totalBlocks, this.blockSize);
        this.root = new FSNode('/', true, null, 'root', 'admin', '755');
        this.currentDir = this.root;

        // Componentes de E/S (Etapa 2)
        this.diskScheduler = new DiskScheduler(53, 200, 'SSTF');
        this.raid = new RAIDArray('RAID 5', 3, this.blockSize);
        this.ssd = new SSDManager(8, 4, this.blockSize);

        // Componentes de Segurança e Proteção (Etapa 3)
        this.userManager = new UserManager();
        this.currentUser = this.userManager.getUser('root');
        this.securityLogs = [];

        this._allocateRootInode();
    }

    _allocateRootInode() {
        const rootBlock = this.disk.blocks[0];
        rootBlock.type = 'INODE';
        rootBlock.tag = '[INODE_RAIZ]';
        rootBlock.filePath = '/';
        rootBlock.occupiedBytes = 0;
        rootBlock.rawData = 'INODE_ROOT';
        rootBlock.details = "Diretório '/'";
        this.root.inodeBlock = 0;
        this.root.blockHashes[0] = rootBlock.computeHash();
    }

    resolveNode(pathStr) {
        if (!pathStr || !pathStr.trim()) return this.currentDir;
        const clean = pathStr.trim();
        let current = clean.startsWith('/') ? this.root : this.currentDir;
        const parts = clean.split('/').filter(p => p.length > 0);

        for (const part of parts) {
            if (part === '.') continue;
            if (part === '..') {
                if (current.parent) current = current.parent;
                continue;
            }
            if (!current.isDirectory) return null;
            if (!current.children.has(part)) return null;
            current = current.children.get(part);
        }
        return current;
    }

    resolveParentAndName(pathStr) {
        const clean = pathStr.trim();
        if (clean === '/' || clean === '') return null;
        const normalized = clean.endsWith('/') && clean.length > 1 ? clean.slice(0, -1) : clean;
        const lastSlash = normalized.lastIndexOf('/');

        let parentNode;
        let baseName;

        if (lastSlash === -1) {
            parentNode = this.currentDir;
            baseName = normalized;
        } else if (lastSlash === 0) {
            parentNode = this.root;
            baseName = normalized.slice(1);
        } else {
            const parentPath = normalized.slice(0, lastSlash);
            baseName = normalized.slice(lastSlash + 1);
            parentNode = this.resolveNode(parentPath);
        }

        if (!parentNode || !parentNode.isDirectory) return null;
        if (!baseName || baseName === '.' || baseName === '..') return null;

        return { parentNode, baseName };
    }

    mkdir(pathStr) {
        const resolved = this.resolveParentAndName(pathStr);
        if (!resolved) return this._mkdirRecursive(pathStr);

        const { parentNode, baseName } = resolved;
        if (parentNode) {
            const { allowed, report } = this.checkPermission(parentNode, 'ESCRITA');
            if (!allowed) {
                const err = new Error(report);
                err.name = 'PermissionError';
                throw err;
            }
        }

        if (parentNode.children.has(baseName)) {
            throw new Error(`Diretório ou arquivo '${baseName}' já existe.`);
        }

        const newDir = new FSNode(
            baseName,
            true,
            parentNode,
            this.currentUser ? this.currentUser.username : 'root',
            this.currentUser ? this.currentUser.group : 'admin'
        );
        parentNode.children.set(baseName, newDir);
        return newDir;
    }

    _mkdirRecursive(pathStr) {
        const clean = pathStr.trim();
        let curr = clean.startsWith('/') ? this.root : this.currentDir;
        const parts = clean.split('/').filter(p => p.length > 0);

        for (const part of parts) {
            if (part === '.') continue;
            if (part === '..') {
                if (curr.parent) curr = curr.parent;
                continue;
            }
            if (!curr.isDirectory) throw new Error(`Caminho inválido: '${curr.name}' não é um diretório.`);
            if (!curr.children.has(part)) {
                const { allowed, report } = this.checkPermission(curr, 'ESCRITA');
                if (!allowed) {
                    const err = new Error(report);
                    err.name = 'PermissionError';
                    throw err;
                }
                const newDir = new FSNode(
                    part,
                    true,
                    curr,
                    this.currentUser ? this.currentUser.username : 'root',
                    this.currentUser ? this.currentUser.group : 'admin'
                );
                curr.children.set(part, newDir);
                curr = newDir;
            } else {
                curr = curr.children.get(part);
            }
        }
        return curr;
    }

    _formatInodeTag(filename) {
        const namePart = filename.includes('.') ? filename.split('.')[0] : filename;
        const clean = namePart.replace(/[^a-zA-Z0-9]/g, '_').toUpperCase();
        return clean.slice(0, 8);
    }

    _allocateBlocks(fullPath, baseName, sizeBytes, neededDataBlocks) {
        if (this.strategy === 'INDEXED') {
            const totalNeeded = 1 + neededDataBlocks;
            const freeBlocks = this.disk.findFreeBlocks(totalNeeded);
            if (!freeBlocks) {
                throw new Error(`Disco Cheio! Necessários ${totalNeeded} blocos, disponíveis: ${this.disk.freeBlocksCount}.`);
            }

            const inodeId = freeBlocks[0];
            const dataIds = freeBlocks.slice(1);

            const inodeBlock = this.disk.blocks[inodeId];
            inodeBlock.type = 'INODE';
            inodeBlock.tag = `[INODE_${this._formatInodeTag(baseName)}]`;
            inodeBlock.filePath = fullPath;
            inodeBlock.occupiedBytes = 0;
            inodeBlock.rawData = `INODE:${fullPath}`;
            inodeBlock.details = `Arquivo '${fullPath}'`;

            let remaining = sizeBytes;
            dataIds.forEach((bId, idx) => {
                const b = this.disk.blocks[bId];
                const bytesInBlock = Math.min(this.blockSize, remaining);
                remaining -= bytesInBlock;

                b.type = 'DADO';
                b.tag = '[DADO]';
                b.filePath = fullPath;
                b.blockIndex = idx + 1;
                b.occupiedBytes = bytesInBlock;
                b.rawData = `DATA:${fullPath}:${idx + 1}:${bytesInBlock}`;
                b.details = `'${fullPath}' (Bloco ${idx + 1} - ${bytesInBlock} bytes ocupados)`;
            });

            return { inodeBlock: inodeId, dataBlocks: dataIds };
        } else if (this.strategy === 'CONTIGUOUS') {
            const freeContiguous = this.disk.findContiguousFreeBlocks(neededDataBlocks);
            if (!freeContiguous) {
                const totalFree = this.disk.freeBlocksCount;
                if (totalFree >= neededDataBlocks) {
                    throw new Error(`Fragmentação Externa! Existem ${totalFree} blocos livres, mas nenhum contíguo de tamanho ${neededDataBlocks}.`);
                }
                throw new Error(`Espaço insuficiente. Necessários ${neededDataBlocks} blocos contíguos, disponíveis: ${totalFree}.`);
            }

            let remaining = sizeBytes;
            freeContiguous.forEach((bId, idx) => {
                const b = this.disk.blocks[bId];
                const bytesInBlock = Math.min(this.blockSize, remaining);
                remaining -= bytesInBlock;

                b.type = 'DADO';
                b.tag = '[CONTÍGUO]';
                b.filePath = fullPath;
                b.blockIndex = idx + 1;
                b.occupiedBytes = bytesInBlock;
                b.rawData = `CONTIGUOUS:${fullPath}:${idx + 1}:${bytesInBlock}`;
                b.details = `'${fullPath}' (Bloco ${idx + 1} - ${bytesInBlock} bytes ocupados)`;
            });

            return { inodeBlock: null, dataBlocks: freeContiguous };
        } else if (this.strategy === 'LINKED') {
            const freeBlocks = this.disk.findFreeBlocks(neededDataBlocks);
            if (!freeBlocks) throw new Error(`Disco Cheio! Necessários ${neededDataBlocks} blocos.`);

            let remaining = sizeBytes;
            freeBlocks.forEach((bId, idx) => {
                const nextId = idx + 1 < freeBlocks.length ? freeBlocks[idx + 1] : null;
                const b = this.disk.blocks[bId];
                const bytesInBlock = Math.min(this.blockSize, remaining);
                remaining -= bytesInBlock;

                b.type = 'DADO';
                b.tag = '[ENCADEADO]';
                b.filePath = fullPath;
                b.blockIndex = idx + 1;
                b.occupiedBytes = bytesInBlock;
                b.nextBlock = nextId;
                b.rawData = `LINKED:${fullPath}:${idx + 1}:${bytesInBlock}`;
                const nextStr = nextId !== null ? `Bloco ${String(nextId).padStart(2, '0')}` : "FIM";
                b.details = `'${fullPath}' (Bloco ${idx + 1} - ${bytesInBlock} bytes ocupados, Próximo: ${nextStr})`;
            });

            return { inodeBlock: null, dataBlocks: freeBlocks };
        }
    }

    createFile(pathStr, sizeBytes = 0, content = '') {
        let resolved = this.resolveParentAndName(pathStr);
        if (!resolved) {
            const dirParts = pathStr.trim().split('/').filter(p => p.length > 0);
            dirParts.pop();
            this._mkdirRecursive('/' + dirParts.join('/'));
            resolved = this.resolveParentAndName(pathStr);
            if (!resolved) throw new Error(`Caminho pai inexistente para '${pathStr}'.`);
        }

        const { parentNode, baseName } = resolved;
        if (parentNode) {
            const { allowed, report } = this.checkPermission(parentNode, 'ESCRITA');
            if (!allowed) {
                const err = new Error(report);
                err.name = 'PermissionError';
                throw err;
            }
        }

        if (parentNode.children.has(baseName)) {
            return this.updateFile(pathStr, sizeBytes, content);
        }

        const prefix = parentNode === this.root ? '' : parentNode.getFullPath();
        const fullPath = `${prefix}/${baseName}`;
        const neededDataBlocks = Math.ceil(sizeBytes / this.blockSize);

        const alloc = this._allocateBlocks(fullPath, baseName, sizeBytes, neededDataBlocks);

        const newFile = new FSNode(
            baseName,
            false,
            parentNode,
            this.currentUser ? this.currentUser.username : 'root',
            this.currentUser ? this.currentUser.group : 'admin'
        );
        newFile.size = sizeBytes;
        newFile.content = content || `[Dados de ${baseName} (${formatSize(sizeBytes)})]`;
        newFile.inodeBlock = alloc.inodeBlock;
        newFile.dataBlocks = alloc.dataBlocks;

        newFile.dataBlocks.forEach(bId => {
            newFile.blockHashes[bId] = this.disk.blocks[bId].computeHash();
        });
        if (newFile.inodeBlock !== null) {
            newFile.blockHashes[newFile.inodeBlock] = this.disk.blocks[newFile.inodeBlock].computeHash();
        }

        parentNode.children.set(baseName, newFile);
        return newFile;
    }

    writeFile(pathStr, content = '', sizeBytes = null, pendingTracks = null, testFailure = true) {
        if (sizeBytes === null || sizeBytes <= 0) {
            sizeBytes = content ? Buffer.byteLength(content, 'utf8') : 8 * 1024;
        }

        const fsFile = this.createFile(pathStr, sizeBytes, content);
        const fullPath = fsFile.getFullPath();
        const outputBlocks = [];

        if (pendingTracks && pendingTracks.length > 0) {
            outputBlocks.push(`Posição atual da cabeça de leitura: Trilha ${this.diskScheduler.head}`);
            const schedRes = this.diskScheduler.schedule(pendingTracks, this.diskScheduler.head);
            outputBlocks.push(DiskScheduler.formatOutput(schedRes));
            outputBlocks.push('');
        }

        const raidRes = this.raid.writeFile(fullPath, sizeBytes, content);
        outputBlocks.push(`Arranjo Ativo: ${this.raid.level} (${this.raid.numDisks} Discos Físicos, Blocos de ${formatSize(this.raid.blockSize)})\n`);
        outputBlocks.push("[E/S - DISTRIBUIÇÃO EM DISCO]");
        raidRes.distributionLines.forEach(l => outputBlocks.push(l));

        if (testFailure && ['RAID 5', 'RAID 1', 'RAID 4'].includes(this.raid.level)) {
            outputBlocks.push('');
            const failLines = this.raid.simulateFailureAndRecovery(fullPath, 2);
            failLines.forEach(l => outputBlocks.push(l));
        }

        const neededPages = Math.max(1, Math.ceil(sizeBytes / this.ssd.pageSize));
        this.ssd.writePages(fullPath, neededPages);

        return outputBlocks.join('\n');
    }

    readFile(pathStr) {
        const node = this.resolveNode(pathStr);
        if (!node) throw new Error(`Arquivo não encontrado: '${pathStr}'`);
        if (node.isDirectory) throw new Error(`'${pathStr}' é um diretório. Use 'ls' para listar seu conteúdo.`);

        const { allowed, report } = this.checkPermission(node, 'LEITURA');
        if (!allowed) {
            const err = new Error(report);
            err.name = 'PermissionError';
            throw err;
        }

        return {
            name: node.name,
            path: node.getFullPath(),
            size: node.size,
            formattedSize: formatSize(node.size),
            inodeBlock: node.inodeBlock,
            dataBlocks: node.dataBlocks,
            content: node.content,
            createdAt: node.createdAt,
            updatedAt: node.updatedAt,
            owner: node.owner,
            group: node.group,
            permissions: node.permissionsSymbolic,
            permissionsOctal: node.permissionsOctal,
            encrypted: node.encrypted,
            aclReport: report
        };
    }

    updateFile(pathStr, newSizeBytes, newContent = null) {
        const node = this.resolveNode(pathStr);
        if (!node) throw new Error(`Arquivo não encontrado: '${pathStr}'`);
        if (node.isDirectory) throw new Error(`'${pathStr}' é um diretório.`);

        const { allowed, report } = this.checkPermission(node, 'ESCRITA');
        if (!allowed) {
            const err = new Error(report);
            err.name = 'PermissionError';
            throw err;
        }

        const fullPath = node.getFullPath();
        const baseName = node.name;

        this.disk.freePath(fullPath);
        const neededDataBlocks = Math.ceil(newSizeBytes / this.blockSize);
        const alloc = this._allocateBlocks(fullPath, baseName, newSizeBytes, neededDataBlocks);

        node.size = newSizeBytes;
        node.inodeBlock = alloc.inodeBlock;
        node.dataBlocks = alloc.dataBlocks;
        node.updatedAt = new Date();
        if (newContent !== null) node.content = newContent;

        node.dataBlocks.forEach(bId => {
            node.blockHashes[bId] = this.disk.blocks[bId].computeHash();
        });
        if (node.inodeBlock !== null) {
            node.blockHashes[node.inodeBlock] = this.disk.blocks[node.inodeBlock].computeHash();
        }

        return node;
    }

    delete(pathStr) {
        const clean = pathStr.trim();
        if (clean === '/' || clean === '') throw new Error("Não é permitido deletar o diretório raiz '/'.");

        const node = this.resolveNode(clean);
        if (!node) throw new Error(`Arquivo ou diretório não encontrado: '${clean}'`);
        if (node === this.currentDir) throw new Error("Não é possível deletar o diretório atual de trabalho. Mude com 'cd ..' primeiro.");

        if (node.parent) {
            const { allowed, report } = this.checkPermission(node.parent, 'ESCRITA');
            if (!allowed) {
                const err = new Error(report);
                err.name = 'PermissionError';
                throw err;
            }
        }

        const fullPath = node.getFullPath();
        if (node.isDirectory) {
            this._freeDirRecursive(node);
        } else {
            this.disk.freePath(fullPath);
        }

        node.parent.children.delete(node.name);
        return true;
    }

    _freeDirRecursive(dirNode) {
        for (const child of dirNode.children.values()) {
            if (child.isDirectory) {
                this._freeDirRecursive(child);
            } else {
                this.disk.freePath(child.getFullPath());
            }
        }
    }

    cd(pathStr) {
        const target = this.resolveNode(pathStr);
        if (!target) throw new Error(`Diretório não encontrado: '${pathStr}'`);
        if (!target.isDirectory) throw new Error(`'${pathStr}' não é um diretório.`);

        const { allowed, report } = this.checkPermission(target, 'EXECUÇÃO');
        if (!allowed) {
            const err = new Error(report);
            err.name = 'PermissionError';
            throw err;
        }

        this.currentDir = target;
        return this.currentDir.getFullPath();
    }

    pwd() {
        return this.currentDir.getFullPath();
    }

    list(pathStr = '') {
        const target = pathStr ? this.resolveNode(pathStr) : this.currentDir;
        if (!target) throw new Error(`Caminho não encontrado: '${pathStr}'`);
        if (!target.isDirectory) {
            return [{ name: target.name, isDir: false, size: target.size, formattedSize: formatSize(target.size) }];
        }
        const items = [];
        for (const child of target.children.values()) {
            items.push({
                name: child.name,
                isDir: child.isDirectory,
                size: child.size,
                formattedSize: child.isDirectory ? '-' : formatSize(child.size)
            });
        }
        return items;
    }

    getTreeString(startNode = null) {
        const node = startNode || this.root;
        const lines = ["[ÁRVORE DO SISTEMA DE ARQUIVOS]", node.getFullPath()];

        function buildTree(n, prefix = '') {
            if (!n.isDirectory) return;
            const entries = Array.from(n.children.values());
            entries.forEach((child, idx) => {
                const isLast = (n === node && entries.length === 1) ? false : (idx === entries.length - 1);
                const connector = isLast ? "└── " : "├── ";
                const childPrefix = isLast ? "    " : "│   ";

                if (child.isDirectory) {
                    lines.push(`${prefix}${connector}${child.name}/ [DIR]`);
                    buildTree(child, prefix + childPrefix);
                } else {
                    lines.push(`${prefix}${connector}${child.name} (${formatSize(child.size)}) [ARQ]`);
                }
            });
        }

        buildTree(node);
        return lines.join('\n');
    }

    getAllFiles(currentNode = null, acc = []) {
        const node = currentNode || this.root;
        for (const child of node.children.values()) {
            if (child.isDirectory) {
                this.getAllFiles(child, acc);
            } else {
                acc.push(child);
            }
        }
        return acc;
    }

    getDiskStatusString(details = true) {
        const lines = [];
        const strategyLabel = {
            'INDEXED': 'Indexado',
            'CONTIGUOUS': 'Contíguo',
            'LINKED': 'Encadeado (FAT)'
        }[this.strategy] || this.strategy;

        lines.push(`Tamanho do Bloco de Disco: ${formatSize(this.blockSize)} | Total de Blocos: ${this.totalBlocks} (${formatSize(this.disk.totalCapacityBytes)})`);
        lines.push('');
        lines.push(`[MAPA DE ALOCAÇÃO DO DISCO (${strategyLabel})]`);

        let i = 0;
        while (i < this.disk.totalBlocks) {
            const block = this.disk.blocks[i];
            if (block.type === 'FREE') {
                const startFree = i;
                while (i < this.disk.totalBlocks && this.disk.blocks[i].type === 'FREE') i++;
                const endFree = i - 1;
                const sStr = String(startFree).padStart(2, '0');
                if (startFree === endFree) {
                    lines.push(`Bloco ${sStr}              : [LIVRE]`);
                } else {
                    const eStr = String(endFree).padStart(2, '0');
                    lines.push(`Bloco ${sStr}..${eStr}           : [LIVRE]`);
                }
            } else {
                const blockNum = String(block.id).padStart(2, '0');
                const tagCol = block.tag.padEnd(14);
                lines.push(`Bloco ${blockNum} ${tagCol}: ${block.details}`);
                i++;
            }
        }

        lines.push('');
        lines.push("--- RELATÓRIO DE FRAGMENTAÇÃO ---");

        const allFiles = this.getAllFiles();
        if (allFiles.length === 0) {
            lines.push("Nenhum arquivo gravado no sistema.");
            lines.push("Fragmentação Interna             : 0 bytes");
            lines.push("Fragmentação Externa             : 0 bytes");
            lines.push("Necessidade de Compactação       : NÃO (Disco vazio)");
            return lines.join('\n');
        }

        allFiles.forEach(fileNode => {
            const dataBlocksCount = fileNode.dataBlocks.length;
            const allocatedBytes = dataBlocksCount * this.blockSize;
            const internalFrag = allocatedBytes > fileNode.size ? allocatedBytes - fileNode.size : 0;
            const lastBlockId = dataBlocksCount > 0 ? fileNode.dataBlocks[dataBlocksCount - 1] : null;

            const pctWaste = internalFrag > 0 ? Math.round((internalFrag / this.blockSize) * 100) : 0;
            const lastBlockStr = lastBlockId !== null ? ` no Bloco ${String(lastBlockId).padStart(2, '0')}` : "";

            lines.push(`Tamanho Real do Arquivo '${fileNode.name}': ${fileNode.size} bytes (${formatSize(fileNode.size)})`);
            lines.push(`Espaço Alocado no Disco          : ${allocatedBytes} bytes (${dataBlocksCount} blocos de ${formatSize(this.blockSize)})`);
            lines.push(`Fragmentação Interna             : ${internalFrag} bytes (${pctWaste}% de desperdício${lastBlockStr})`);
        });

        const extStats = this.disk.getExternalFragmentationStats();
        const extFragBytes = this.strategy === 'CONTIGUOUS' ? extStats.fragmentedBytes : 0;
        lines.push(`Fragmentação Externa             : ${extFragBytes} bytes`);

        let needCompaction = "NÃO";
        let reason = "";
        if (this.strategy === 'INDEXED') {
            needCompaction = "NÃO";
            reason = " (Blocos alocados via i-node indexado)";
        } else if (this.strategy === 'LINKED') {
            needCompaction = "NÃO";
            reason = " (Alocação encadeada não requer blocos contíguos)";
        } else if (this.strategy === 'CONTIGUOUS') {
            if (extStats.fragmentedFreeBlocks > 0 && extStats.freeSegments > 1) {
                needCompaction = "SIM";
                reason = ` (${extStats.fragmentedFreeBlocks} blocos livres dispersos. Use o comando 'compact')`;
            } else {
                needCompaction = "NÃO";
                reason = " (Blocos livres estão contíguos)";
            }
        }

        lines.push(`Necessidade de Compactação       : ${needCompaction}${reason}`);
        return lines.join('\n');
    }

    compactDisk() {
        this.requireKernelMode('compact_disk');
        if (this.strategy !== 'CONTIGUOUS') {
            return "Compactação é aplicável principalmente na alocação CONTÍGUA para eliminar fragmentação externa.";
        }

        const allFiles = this.getAllFiles();
        for (let i = 0; i < this.disk.totalBlocks; i++) {
            if (this.disk.blocks[i].type !== 'INODE') {
                this.disk.blocks[i].setFree();
            }
        }

        let nextBlock = 0;
        while (nextBlock < this.disk.totalBlocks && this.disk.blocks[nextBlock].type === 'INODE') {
            nextBlock++;
        }

        for (const f of allFiles) {
            const needed = Math.ceil(f.size / this.blockSize);
            f.dataBlocks = [];
            let remaining = f.size;

            for (let b = 0; b < needed; b++) {
                const bId = nextBlock++;
                f.dataBlocks.push(bId);
                const blk = this.disk.blocks[bId];
                const bytesInBlock = Math.min(this.blockSize, remaining);
                remaining -= bytesInBlock;

                blk.type = 'DADO';
                blk.tag = '[CONTÍGUO]';
                blk.filePath = f.getFullPath();
                blk.blockIndex = b + 1;
                blk.occupiedBytes = bytesInBlock;
                blk.rawData = `CONTIGUOUS:${f.getFullPath()}:${b + 1}:${bytesInBlock}`;
                blk.details = `'${f.getFullPath()}' (Bloco ${b + 1} - ${bytesInBlock} bytes ocupados)`;
                f.blockHashes[bId] = blk.computeHash();
            }
        }

        return "Disco compactado com sucesso! Fragmentação externa eliminada.";
    }

    setStrategy(strategyName) {
        this.requireKernelMode('set_strategy');
        const strat = strategyName.toUpperCase();
        if (!['INDEXED', 'CONTIGUOUS', 'LINKED'].includes(strat)) {
            throw new Error("Estratégia inválida. Escolha: INDEXED, CONTIGUOUS, LINKED.");
        }
        this.strategy = strat;
        return `Estratégia física de alocação alterada para: ${strat}`;
    }

    // ==========================================
    // MÉTODOS DE SEGURANÇA E PROTEÇÃO (ETAPA 3)
    // ==========================================
    logSecurityEvent(message) {
        const entry = {
            timestamp: new Date(),
            user: this.currentUser ? this.currentUser.username : 'sistema',
            group: this.currentUser ? this.currentUser.group : 'admin',
            mode: this.currentUser ? this.currentUser.mode : 'MODO_KERNEL',
            message: message
        };
        this.securityLogs.push(entry);
    }

    requireKernelMode(operationName) {
        if (this.currentUser.mode !== 'MODO_KERNEL') {
            const msg = `[NEGADO]: Operação crítica '${operationName}' requer privilégios elevados (Modo Kernel / Superusuário/Root).\n` +
                        `Tentativa não autorizada registrada nos logs do sistema.`;
            this.logSecurityEvent(`[VIOLAÇÃO DE PRIVILÉGIO] Operação crítica '${operationName}' rejeitada para '${this.currentUser.username}' em ${this.currentUser.mode}.`);
            const err = new Error(msg);
            err.name = 'PermissionError';
            throw err;
        }
    }

    checkPermission(node, action) {
        const act = action.toUpperCase();
        const actCharMap = { 'LEITURA': 'r', 'ESCRITA': 'w', 'EXECUÇÃO': 'x', 'EXECUCAO': 'x' };
        const actChar = actCharMap[act] || 'r';
        const actNameMap = { 'LEITURA': 'leitura', 'ESCRITA': 'escrita', 'EXECUÇÃO': 'execução', 'EXECUCAO': 'execução' };
        const actName = actNameMap[act] || act.toLowerCase();

        const user = this.currentUser;
        const objPath = node.getFullPath();
        const permsSym = node.permissionsSymbolic;
        const permsOct = node.permissionsOctal;

        const reportHeader = `[SISTEMA DE SEGURANÇA - VERIFICAÇÃO DE ACL]\n` +
            `Objeto      : ${objPath}\n` +
            `Proprietário: ${node.owner} (Grupo: ${node.group})\n` +
            `Permissões  : ${permsSym} (${permsOct})\n` +
            `Ação Pedida : ${act} por '${user.username}' (Grupo: ${user.group})\n`;

        if (user.mode === 'MODO_KERNEL' || user.username === 'root') {
            return {
                allowed: true,
                report: reportHeader + `\n[PERMITIDO]: Acesso concedido via privilégios de Superusuário (Modo Kernel).`
            };
        }

        let allowed = false;
        if (user.username === node.owner) {
            const ownerBits = permsSym.slice(0, 3);
            allowed = ownerBits.includes(actChar);
        } else if (user.group === node.group) {
            const groupBits = permsSym.slice(3, 6);
            allowed = groupBits.includes(actChar);
        } else {
            const otherBits = permsSym.slice(6, 9);
            allowed = otherBits.includes(actChar);
        }

        if (allowed) {
            return {
                allowed: true,
                report: reportHeader + `\n[PERMITIDO]: O usuário '${user.username}' possui permissão de ${actName} no objeto '${objPath}'.`
            };
        } else {
            const denialMsg = `\n[NEGADO]: O usuário '${user.username}' não possui permissão de ${actName} no objeto '${objPath}'.\n` +
                `Tentativa não autorizada registrada nos logs do sistema.`;
            this.logSecurityEvent(`[FALHA ACL] Ação '${act}' NEGADA para '${user.username}' (Grupo: ${user.group}) no objeto '${objPath}'`);
            return {
                allowed: false,
                report: reportHeader + denialMsg
            };
        }
    }

    login(username, password) {
        const user = this.userManager.authenticate(username, password);
        if (!user) {
            this.logSecurityEvent(`[FALHA DE AUTENTICAÇÃO] Tentativa de login falha para usuário '${username}'`);
            const err = new Error(`[FALHA DE AUTENTICAÇÃO]: Senha incorreta ou usuário '${username}' inexistente.`);
            err.name = 'PermissionError';
            throw err;
        }
        this.currentUser = user;
        this.logSecurityEvent(`[LOGIN SUCESSO] Usuário '${user.username}' logado com sucesso (Modo: ${user.mode}).`);
        return `Autenticado com sucesso. Usuário: '${user.username}' | Grupo: '${user.group}' | Modo: ${user.mode}`;
    }

    logout() {
        const prevUser = this.currentUser.username;
        this.currentUser = this.userManager.getUser('root');
        this.logSecurityEvent(`[LOGOUT] Usuário '${prevUser}' desconectado. Modo retornado para Kernel/Root.`);
        return `Usuário '${prevUser}' desconectado. Sessão retornada para root (MODO_KERNEL).`;
    }

    whoami() {
        return `Usuário: '${this.currentUser.username}' | Grupo: '${this.currentUser.group}' | Modo: ${this.currentUser.mode}`;
    }

    useradd(username, password, group = 'users', mode = 'MODO_USUARIO') {
        this.requireKernelMode('useradd');
        const newU = this.userManager.addUser(username, password, group, mode);
        if (!this.resolveNode('/home')) {
            this.mkdir('/home');
        }
        const homePath = `/home/${newU.username}`;
        if (!this.resolveNode(homePath)) {
            const hNode = this.mkdir(homePath);
            hNode.owner = newU.username;
            hNode.group = newU.group;
            hNode.setPermissions('750');
        }
        this.logSecurityEvent(`[USERADD] Novo usuário '${newU.username}' cadastrado com hash SHA-256 no grupo '${newU.group}'.`);
        return `Usuário '${newU.username}' (UID: ${newU.uid}) criado com sucesso no grupo '${newU.group}'.`;
    }

    groupadd(groupName) {
        this.requireKernelMode('groupadd');
        const gid = this.userManager.addGroup(groupName);
        this.logSecurityEvent(`[GROUPADD] Novo grupo '${groupName}' cadastrado (GID: ${gid}).`);
        return `Grupo '${groupName}' (GID: ${gid}) criado com sucesso.`;
    }

    getUsersStatusString() {
        const lines = ["[GERENCIAMENTO DE IDENTIDADE - TABELA DE USUÁRIOS E HASHES]"];
        lines.push(`${'UID'.padEnd(6)} ${'USUÁRIO'.padEnd(12)} ${'GRUPO'.padEnd(10)} ${'MODO'.padEnd(14)} ${'SALT'.padEnd(18)} HASH SHA-256 (PREFIXO)`);
        lines.push("-".repeat(75));
        for (const u of this.userManager.users.values()) {
            const hashAbbr = `${u.passwordHash.slice(0, 16)}...`;
            lines.push(`${String(u.uid).padEnd(6)} ${u.username.padEnd(12)} ${u.group.padEnd(10)} ${u.mode.padEnd(14)} ${u.salt.padEnd(18)} ${hashAbbr}`);
        }
        return lines.join('\n');
    }

    getAuditLogString() {
        const lines = ["[LOGS DE AUDITORIA DE SEGURANÇA DO SISTEMA]"];
        if (this.securityLogs.length === 0) {
            lines.push("Nenhum evento registrado no log de segurança.");
        } else {
            const recent = this.securityLogs.slice(-20);
            for (const entry of recent) {
                const tStr = entry.timestamp.toISOString().replace('T', ' ').slice(0, 19);
                lines.push(`[${tStr}] [${entry.user}@${entry.mode}] ${entry.message}`);
            }
        }
        return lines.join('\n');
    }

    chmod(pathStr, mode) {
        const node = this.resolveNode(pathStr);
        if (!node) throw new Error(`Caminho não encontrado: '${pathStr}'`);

        if (this.currentUser.mode !== 'MODO_KERNEL' && this.currentUser.username !== node.owner) {
            const msg = `[NEGADO]: Apenas o proprietário ('${node.owner}') ou o superusuário (root) pode alterar permissões.`;
            this.logSecurityEvent(`[FALHA CHMOD] Tentativa não autorizada de alterar permissões em '${pathStr}' por '${this.currentUser.username}'.`);
            const err = new Error(msg);
            err.name = 'PermissionError';
            throw err;
        }

        node.setPermissions(mode);
        this.logSecurityEvent(`[CHMOD] Permissões de '${pathStr}' alteradas para ${node.permissionsSymbolic} (${node.permissionsOctal}) por '${this.currentUser.username}'.`);
        return `Permissões de '${pathStr}' alteradas para ${node.permissionsSymbolic} (${node.permissionsOctal}).`;
    }

    chown(pathStr, newOwner, newGroup = null) {
        this.requireKernelMode('chown');
        const node = this.resolveNode(pathStr);
        if (!node) throw new Error(`Caminho não encontrado: '${pathStr}'`);

        const cleanOwner = newOwner.trim().toLowerCase();
        if (!this.userManager.users.has(cleanOwner)) {
            throw new Error(`Usuário '${newOwner}' não cadastrado no sistema.`);
        }
        node.owner = cleanOwner;

        if (newGroup) {
            const cleanG = newGroup.trim().toLowerCase();
            if (!this.userManager.groups.has(cleanG)) {
                throw new Error(`Grupo '${newGroup}' não cadastrado no sistema.`);
            }
            node.group = cleanG;
        }

        this.logSecurityEvent(`[CHOWN] Proprietário de '${pathStr}' alterado para '${node.owner}:${node.group}' por root.`);
        return `Proprietário de '${pathStr}' alterado para '${node.owner}' (Grupo: '${node.group}').`;
    }

    encryptFile(pathStr, key) {
        const node = this.resolveNode(pathStr);
        if (!node) throw new Error(`Arquivo não encontrado: '${pathStr}'`);
        if (node.isDirectory) throw new Error(`'${pathStr}' é um diretório, não um arquivo.`);

        const permR = this.checkPermission(node, 'LEITURA');
        if (!permR.allowed) {
            const err = new Error(permR.report);
            err.name = 'PermissionError';
            throw err;
        }
        const permW = this.checkPermission(node, 'ESCRITA');
        if (!permW.allowed) {
            const err = new Error(permW.report);
            err.name = 'PermissionError';
            throw err;
        }

        if (node.encrypted) throw new Error(`Arquivo '${pathStr}' já está criptografado.`);
        if (!key) throw new Error("A chave de criptografia não pode ser vazia.");

        const plaintext = node.content || `[Dados de ${node.name}]`;
        const plainBytes = Buffer.from(plaintext, 'utf8');
        const cipherBytes = cipherEncryptDecrypt(plainBytes, key);
        const hexCipher = cipherBytes.toString('hex').toUpperCase();

        node.encrypted = true;
        node.rawPlaintext = plaintext;
        node.encryptionKeyHash = crypto.createHash('sha256').update(key).digest('hex');
        node.content = `0x${hexCipher}`;

        const shortHex = hexCipher.slice(0, 7);
        const displayCipher = `0x${shortHex}... (Encrypted Ciphertext)`;

        node.dataBlocks.forEach((bId, idx) => {
            const blk = this.disk.blocks[bId];
            blk.rawData = hexCipher;
            blk.tag = '[DADO_CRIP]';
            blk.details = `'${node.getFullPath()}' [CRIPTOGRAFADO] (Bloco ${idx + 1})`;
            node.blockHashes[bId] = blk.computeHash();
        });

        this.raid.writeFile(node.getFullPath(), node.size, hexCipher);
        const neededPages = Math.max(1, Math.ceil(node.size / this.ssd.pageSize));
        this.ssd.writePages(node.getFullPath(), neededPages);

        this.logSecurityEvent(`[CRIPTOGRAFIA] Arquivo '${node.getFullPath()}' criptografado com sucesso pelo usuário '${this.currentUser.username}'.`);

        return (
            `Arquivo '${node.getFullPath()}' criptografado com sucesso.\n` +
            `Conteúdo gravado nos blocos físicos: "${displayCipher}"`
        );
    }

    decryptFile(pathStr, key) {
        const node = this.resolveNode(pathStr);
        if (!node) throw new Error(`Arquivo não encontrado: '${pathStr}'`);
        if (node.isDirectory) throw new Error(`'${pathStr}' é um diretório, não um arquivo.`);

        const permR = this.checkPermission(node, 'LEITURA');
        if (!permR.allowed) {
            const err = new Error(permR.report);
            err.name = 'PermissionError';
            throw err;
        }
        const permW = this.checkPermission(node, 'ESCRITA');
        if (!permW.allowed) {
            const err = new Error(permW.report);
            err.name = 'PermissionError';
            throw err;
        }

        if (!node.encrypted) throw new Error(`Arquivo '${pathStr}' não está criptografado.`);

        const keyHash = crypto.createHash('sha256').update(key).digest('hex');
        if (keyHash !== node.encryptionKeyHash) {
            this.logSecurityEvent(`[FALHA DECRIPT] Tentativa com chave incorreta em '${pathStr}' por '${this.currentUser.username}'.`);
            const err = new Error("Chave de descriptografia inválida!");
            err.name = 'PermissionError';
            throw err;
        }

        const restoredPlain = node.rawPlaintext || '';
        node.content = restoredPlain;
        node.encrypted = false;
        node.encryptionKeyHash = null;
        node.rawPlaintext = null;

        node.dataBlocks.forEach((bId, idx) => {
            const blk = this.disk.blocks[bId];
            blk.rawData = restoredPlain;
            blk.tag = '[DADO]';
            blk.details = `'${node.getFullPath()}' (Bloco ${idx + 1} - ${blk.occupiedBytes} bytes ocupados)`;
            node.blockHashes[bId] = blk.computeHash();
        });

        this.logSecurityEvent(`[DESCRIPTOGRAFIA] Arquivo '${node.getFullPath()}' descriptografado com sucesso.`);

        return (
            `Arquivo '${node.getFullPath()}' descriptografado com sucesso.\n` +
            `Conteúdo restaurado: "${restoredPlain}"`
        );
    }

    antivirusScan(pathStr = '/') {
        const startNode = this.resolveNode(pathStr);
        if (!startNode) throw new Error(`Caminho não encontrado para varredura: '${pathStr}'`);

        const files = startNode.isDirectory ? this.getAllFiles(startNode) : [startNode];

        const outputLines = [
            "[MÓDULO DE SEGURANÇA - VARREDURA DE INTEGRIDADE]",
            `Analisando ${files.length} arquivos em busca de assinaturas maliciosas e hashes corrompidos...`
        ];

        const maliciousSignatures = [
            ['TROJAN_PAYLOAD', 'Trojan.Generic.SO'],
            ['RANSOMWARE_PAYLOAD', 'Ransomware.Cryptor.SO'],
            ['MALWARE_ROOTKIT', 'Rootkit.KernelHook.SO'],
            ['BACKDOOR_SHELL', 'Backdoor.ShellAccess.SO'],
            ['VIRUS_INFECTOR', 'Virus.FileInfector.SO']
        ];

        for (const f of files) {
            const fullP = f.getFullPath().padEnd(24);
            const contentStr = String(f.content || '');

            let foundSig = null;
            for (const [sigName, sigLabel] of maliciousSignatures) {
                if (contentStr.includes(sigName)) {
                    foundSig = [sigName, sigLabel];
                    break;
                }
            }

            if (foundSig) {
                outputLines.push(`- ${fullP} : [AMEAÇA DETECTADA] Assinatura maliciosa '${foundSig[0]}' (${foundSig[1]})!`);
                this.logSecurityEvent(`[ANTIVIRUS] Ameaça detectada em '${f.getFullPath()}': ${foundSig[0]}`);
                continue;
            }

            let hashCorrupted = false;
            for (const bId of f.dataBlocks) {
                const officialHash = f.blockHashes[bId];
                const currentHash = this.disk.blocks[bId].computeHash();
                if (officialHash !== undefined && currentHash !== officialHash) {
                    hashCorrupted = true;
                    break;
                }
            }

            if (hashCorrupted) {
                outputLines.push(`- ${fullP} : [ALERTA] Hash do bloco difere do registro oficial!`);
                outputLines.push("Resultado: Possível modificação direta não autorizada no bloco do disco.");
                this.logSecurityEvent(`[INTEGRIDADE] Alerta de adulteração no bloco físico de '${f.getFullPath()}'.`);
            } else {
                if (f.encrypted) {
                    outputLines.push(`- ${fullP} : [OK - Criptografado e Íntegro]`);
                } else {
                    outputLines.push(`- ${fullP} : [OK - Íntegro]`);
                }
            }
        }

        return outputLines.join('\n');
    }

    tamperBlock(blockId, newRawData = "DADO_ADULTERADO_DIRETAMENTE") {
        this.requireKernelMode('tamper_block');
        if (blockId < 0 || blockId >= this.disk.totalBlocks) {
            throw new Error(`ID de bloco inválido: ${blockId}`);
        }
        this.disk.blocks[blockId].rawData = newRawData;
        this.disk.blocks[blockId].details += " [ADULTERADO]";
        this.logSecurityEvent(`[ADULTERAÇÃO FÍSICA] Bloco ${blockId} modificado diretamente em baixo nível.`);
        const bPad = String(blockId).padStart(2, '0');
        return `Bloco ${bPad} adulterado diretamente no disco físico (bypass do sistema de arquivos).`;
    }

    infectFile(pathStr, signature = 'TROJAN_PAYLOAD') {
        this.requireKernelMode('infect_file');
        const node = this.resolveNode(pathStr);
        if (!node || node.isDirectory) throw new Error(`Arquivo inválido para infecção: '${pathStr}'`);
        node.content += ` [${signature}]`;
        this.logSecurityEvent(`[INFECÇÃO SIMULADA] Assinatura '${signature}' injetada no arquivo '${pathStr}'.`);
        return `Assinatura maliciosa '${signature}' injetada em '${pathStr}'.`;
    }

    initStage3SampleFiles() {
        const prevUser = this.currentUser;
        this.currentUser = this.userManager.getUser('root');

        try {
            if (!this.resolveNode('/sistema')) {
                this.mkdir('/sistema');
            }
            if (!this.resolveNode('/sistema/config.sys')) {
                const cfg = this.createFile('/sistema/config.sys', 4096, "[CONFIGURAÇÃO DO SISTEMA OPERACIONAL - ACESSO RESTRITO]");
                cfg.owner = 'root';
                cfg.group = 'admin';
                cfg.setPermissions('750');
            }

            if (!this.resolveNode('/sistema/logs')) {
                this.mkdir('/sistema/logs');
            }
            if (!this.resolveNode('/sistema/logs/app.log')) {
                const logF = this.createFile('/sistema/logs/app.log', 4096, "[LOGS DO SISTEMA OPERACIONAL]");
                logF.owner = 'root';
                logF.group = 'admin';
                logF.setPermissions('644');
            }

            if (!this.resolveNode('/home')) {
                this.mkdir('/home');
            }
            if (!this.resolveNode('/home/carlos')) {
                const cDir = this.mkdir('/home/carlos');
                cDir.owner = 'carlos';
                cDir.group = 'devs';
                cDir.setPermissions('750');
            }
            if (!this.resolveNode('/home/carlos/segredo.txt')) {
                const sec = this.createFile('/home/carlos/segredo.txt', 4096, "Segredo confidencial do Carlos - Dados do projeto.");
                sec.owner = 'carlos';
                sec.group = 'devs';
                sec.setPermissions('644');
            }
        } finally {
            this.currentUser = prevUser;
        }
    }
}

// ==========================================
// DEMONSTRAÇÃO
// ==========================================
function runStage2Demo(fs) {
    console.log("\n" + "=".repeat(70));
    console.log(">>> DEMONSTRAÇÃO DE ETAPA 2: ENTRADA/SAÍDA & ARMAZENAMENTO <<<");
    console.log("Disciplina: Sistemas Operacionais - Prof. Douglas Veras e Silva");
    console.log("=".repeat(70) + "\n");

    console.log("[EXEMPLO 2.1 — Escalonamento do Braço do Disco (SSTF)]");
    console.log('> write_file /sistema/logs/app.log "Novo Registro" [E/S] Requisições de leitura/escrita pendentes nas trilhas: [98, 183, 37, 122, 14]');
    const tracks = [98, 183, 37, 122, 14];
    fs.diskScheduler.head = 53;
    const res = fs.diskScheduler.schedule(tracks, 53, 'SSTF');
    console.log(DiskScheduler.formatOutput(res));

    console.log("\n" + "-".repeat(70) + "\n");

    console.log("[EXEMPLO 2.2 — Gravação Física sob Arranjo RAID 5]");
    console.log("> write_file /dados/planilha.csv --size 8KB");
    fs.mkdir("/dados");
    fs.raid.setLevel('RAID 5', 3);
    const out = fs.writeFile("/dados/planilha.csv", '', 8 * 1024, null, true);
    console.log(out);

    console.log("\n" + "-".repeat(70) + "\n");

    console.log("[DEMONSTRAÇÃO ADICIONAL: GERENCIAMENTO DE SSD & WEAR LEVELING]");
    console.log("> ssd_write 16KB (Simulando 4 escritas/atualizações de páginas em SSD)");
    fs.ssd.writePages("/dados/planilha.csv", 4);
    console.log(fs.ssd.getStatusString());
}

function runStage3Demo(fs) {
    console.log("\n" + "=".repeat(70));
    console.log(">>> DEMONSTRAÇÃO DE ETAPA 3: SEGURANÇA E PROTEÇÃO <<<");
    console.log("Disciplina: Sistemas Operacionais - Prof. Douglas Veras e Silva");
    console.log("=".repeat(70) + "\n");

    fs.initStage3SampleFiles();

    console.log("[EXEMPLO 3.1 — Autenticação e Verificação de Matriz/ACL]");
    console.log("> login --user carlos");
    console.log("Senha: **********");
    const authMsg = fs.login('carlos', 'senha123');
    console.log(authMsg);
    console.log();

    console.log("> read_file /sistema/config.sys");
    try {
        fs.readFile("/sistema/config.sys");
    } catch (e) {
        console.log(e.message);
    }
    console.log();

    console.log("-".repeat(70) + "\n");

    console.log("[EXEMPLO 3.2 — Criptografia de Conteúdo e Anti-Vírus Simulado]");
    console.log('> encrypt_file /home/carlos/segredo.txt --key "MinhaChave123"');
    const encOut = fs.encryptFile("/home/carlos/segredo.txt", "MinhaChave123");
    console.log(encOut);
    console.log();

    const appLog = fs.resolveNode("/sistema/logs/app.log");
    if (appLog && appLog.dataBlocks && appLog.dataBlocks.length > 0) {
        const targetB = appLog.dataBlocks[0];
        fs.disk.blocks[targetB].rawData = "MODIFICACAO_DIRETA_NO_BLOCO_SEM_PASSAR_PELO_FS";
    }

    console.log("> antivirus_scan /");
    const scanOut = fs.antivirusScan("/");
    console.log(scanOut);
}

function runFullDemo(fs) {
    console.log("\n" + "=".repeat(70));
    console.log(">>> DEMONSTRAÇÃO COMPLETA: ETAPAS 1, 2 E 3 <<<");
    console.log("=".repeat(70) + "\n");

    console.log("--- [ETAPA 1: Sistema de Arquivos, Hierarquia e Alocação Física] ---");
    console.log("> mkdir /sistema");
    fs.mkdir("/sistema");
    console.log("> mkdir /sistema/logs");
    fs.mkdir("/sistema/logs");
    console.log("> create /sistema/logs/app.log --size 10KB");
    fs.createFile("/sistema/logs/app.log", 10 * 1024);

    console.log("\n[Exemplo 1.1 — Exibição da Árvore Hierárquica]:");
    console.log(fs.getTreeString());

    console.log("\n[Exemplo 1.2 — Alocação Indexada e Análise de Fragmentação]:");
    console.log(fs.getDiskStatusString(true));

    runStage2Demo(fs);
    runStage3Demo(fs);
}

// ==========================================
// CLI INTERATIVO
// ==========================================
function parseWriteCmd(line) {
    let clean = line.trim();
    let tracks = null;

    const matchTracks = clean.match(/\[([0-9\s,]+)\]\s*$/);
    if (matchTracks) {
        tracks = matchTracks[1].split(',').map(x => parseInt(x.trim(), 10)).filter(x => !isNaN(x));
        const idx = clean.indexOf('[E/S]');
        if (idx !== -1) clean = clean.slice(0, idx).trim();
        else clean = clean.slice(0, matchTracks.index).trim();
    }

    const regex = /[^\s"']+|"([^"]*)"|'([^']*)'/g;
    const parts = [];
    let match;
    while ((match = regex.exec(clean)) !== null) {
        parts.push(match[1] || match[2] || match[0]);
    }

    const path = parts[1] || '';
    let size = null;
    let content = '';

    for (let i = 2; i < parts.length; i++) {
        if (parts[i] === '--size' && i + 1 < parts.length) {
            size = parseSize(parts[i + 1]);
            i++;
        } else if (parts[i].startsWith('--size=')) {
            size = parseSize(parts[i].split('=')[1]);
        } else if (!parts[i].startsWith('-') && !content) {
            content = parts[i];
        }
    }

    return { path, content, size, tracks };
}

function startCLI() {
    const fs = new FileSystem();
    const rl = readline.createInterface({
        input: process.stdin,
        output: process.stdout,
        prompt: `simulador:${fs.pwd()}> `
    });

    console.log(`
======================================================================
  SIMULADOR DE SISTEMA DE ARQUIVOS, E/S & SEGURANÇA (ETAPAS 1, 2 E 3)
  Sistemas Operacionais - Prof. Douglas Veras e Silva (Node.js)
======================================================================
Comandos da ETAPA 1:
  mkdir, create, read, update, rm, cd, pwd, ls, tree, fs_status, strategy, compact

Comandos da ETAPA 2:
  write_file <caminho> ["texto"] [--size <tam>] [trilhas]
  disk_schedule [trilhas] [--head N] [--algo sstf|scan|c-scan|fcfs]
  raid_status, raid_config <raid0|raid1|raid4|raid5> [num_discos]
  raid_fail <id>, raid_recover <id>
  ssd_status, ssd_write <caminho> [paginas]
  demo (Etapas 1+2+3), demo2 (Etapa 2), demo3 (Etapa 3)

Comandos da ETAPA 3 (Segurança e Proteção):
  login --user <usuario> [--password <senha>]
  logout, whoami, users, audit_log
  useradd <usuario> [--group <grp>] [--password <senha>]
  groupadd <grupo>
  chmod <permissao> <caminho> (ex: chmod 750 /sistema/config.sys)
  chown <usuario>[:<grupo>] <caminho>
  encrypt_file <caminho> --key <chave>
  decrypt_file <caminho> --key <chave>
  antivirus_scan [caminho]
  tamper_block <bloco_id> [novo_conteudo]
  infect_file <caminho> [assinatura]
======================================================================
`);

    rl.prompt();

    rl.on('line', (line) => {
        const raw = line.trim();
        if (!raw) {
            rl.prompt();
            return;
        }

        try {
            if (raw.startsWith('write_file')) {
                const parsed = parseWriteCmd(raw);
                if (!parsed.path) {
                    console.log("Uso: write_file <caminho> [\"conteudo\"] [--size <tam>] [trilhas]");
                } else {
                    console.log(fs.writeFile(parsed.path, parsed.content, parsed.size, parsed.tracks, true));
                }
            } else {
                const parts = raw.split(/\s+/);
                const cmd = parts[0].toLowerCase();
                const args = parts.slice(1);

                switch (cmd) {
                    case 'demo':
                        runFullDemo(fs);
                        break;
                    case 'demo2':
                        runStage2Demo(fs);
                        break;
                    case 'demo3':
                        runStage3Demo(fs);
                        break;
                    case 'login': {
                        let userArg = null;
                        let passArg = null;
                        for (let i = 0; i < args.length; i++) {
                            if (args[i] === '--user' && i + 1 < args.length) userArg = args[++i];
                            else if (args[i].startsWith('--user=')) userArg = args[i].split('=')[1];
                            else if (args[i] === '--password' && i + 1 < args.length) passArg = args[++i];
                            else if (args[i].startsWith('--password=')) passArg = args[i].split('=')[1];
                            else if (!args[i].startsWith('-')) {
                                if (!userArg) userArg = args[i];
                                else if (!passArg) passArg = args[i];
                            }
                        }
                        if (!userArg) {
                            console.log("Uso: login --user <usuario> [--password <senha>]");
                            break;
                        }
                        if (!passArg) {
                            passArg = 'senha123';
                        }
                        const authRes = fs.login(userArg, passArg);
                        console.log(authRes);
                        break;
                    }
                    case 'logout':
                        console.log(fs.logout());
                        break;
                    case 'whoami':
                        console.log(fs.whoami());
                        break;
                    case 'users':
                        console.log(fs.getUsersStatusString());
                        break;
                    case 'audit_log':
                    case 'audit':
                        console.log(fs.getAuditLogString());
                        break;
                    case 'chmod':
                        if (args.length < 2) {
                            console.log("Uso: chmod <permissao> <caminho> (ex: chmod 750 /sistema/config.sys)");
                        } else {
                            console.log(fs.chmod(args[1], args[0]));
                        }
                        break;
                    case 'chown':
                        if (args.length < 2) {
                            console.log("Uso: chown <usuario>[:<grupo>] <caminho>");
                        } else {
                            let owner = args[0];
                            let grp = null;
                            if (owner.includes(':')) {
                                const sp = owner.split(':');
                                owner = sp[0];
                                grp = sp[1];
                            }
                            console.log(fs.chown(args[1], owner, grp));
                        }
                        break;
                    case 'useradd': {
                        if (args.length === 0) {
                            console.log("Uso: useradd <usuario> [--group <grupo>] [--password <senha>]");
                            break;
                        }
                        const usr = args[0];
                        let grp = 'users';
                        let pwd = '123';
                        for (let i = 1; i < args.length; i++) {
                            if (args[i] === '--group' && i + 1 < args.length) grp = args[++i];
                            else if (args[i] === '--password' && i + 1 < args.length) pwd = args[++i];
                        }
                        console.log(fs.useradd(usr, pwd, grp));
                        break;
                    }
                    case 'groupadd':
                        if (args.length === 0) console.log("Uso: groupadd <grupo>");
                        else console.log(fs.groupadd(args[0]));
                        break;
                    case 'encrypt_file': {
                        let path = null;
                        let key = null;
                        for (let i = 0; i < args.length; i++) {
                            if (args[i] === '--key' && i + 1 < args.length) key = args[++i];
                            else if (args[i].startsWith('--key=')) key = args[i].split('=')[1];
                            else if (!args[i].startsWith('-')) {
                                if (!path) path = args[i];
                                else if (!key) key = args[i];
                            }
                        }
                        if (!path || !key) {
                            console.log("Uso: encrypt_file <caminho> --key <chave>");
                        } else {
                            console.log(fs.encryptFile(path, key));
                        }
                        break;
                    }
                    case 'decrypt_file': {
                        let path = null;
                        let key = null;
                        for (let i = 0; i < args.length; i++) {
                            if (args[i] === '--key' && i + 1 < args.length) key = args[++i];
                            else if (args[i].startsWith('--key=')) key = args[i].split('=')[1];
                            else if (!args[i].startsWith('-')) {
                                if (!path) path = args[i];
                                else if (!key) key = args[i];
                            }
                        }
                        if (!path || !key) {
                            console.log("Uso: decrypt_file <caminho> --key <chave>");
                        } else {
                            console.log(fs.decryptFile(path, key));
                        }
                        break;
                    }
                    case 'antivirus_scan':
                    case 'scan':
                        console.log(fs.antivirusScan(args[0] || '/'));
                        break;
                    case 'tamper_block':
                        if (args.length === 0) console.log("Uso: tamper_block <bloco_id> [novo_conteudo]");
                        else console.log(fs.tamperBlock(parseInt(args[0], 10), args[1] || "DADO_ADULTERADO_DIRETAMENTE"));
                        break;
                    case 'infect_file':
                        if (args.length === 0) console.log("Uso: infect_file <caminho> [assinatura]");
                        else console.log(fs.infectFile(args[0], args[1] || 'TROJAN_PAYLOAD'));
                        break;
                    case 'disk_schedule': {
                        let tracks = [98, 183, 37, 122, 14];
                        let head = fs.diskScheduler.head;
                        let algo = fs.diskScheduler.defaultAlgo;
                        for (let i = 0; i < args.length; i++) {
                            if (args[i] === '--head' && i + 1 < args.length) head = parseInt(args[++i], 10);
                            else if (args[i] === '--algo' && i + 1 < args.length) algo = args[++i].toUpperCase();
                            else if (!args[i].startsWith('-')) {
                                tracks = args[i].replace(/[\[\]]/g, '').split(',').map(x => parseInt(x.trim(), 10)).filter(x => !isNaN(x));
                            }
                        }
                        const res = fs.diskScheduler.schedule(tracks, head, algo);
                        console.log(DiskScheduler.formatOutput(res));
                        break;
                    }
                    case 'raid_status':
                        console.log(fs.raid.getStatusString());
                        break;
                    case 'raid_config':
                        if (args.length === 0) console.log(`Uso: raid_config <raid0|raid1|raid4|raid5> [num_discos] (Atual: ${fs.raid.level})`);
                        else {
                            fs.requireKernelMode('raid_config');
                            fs.raid.setLevel(args[0], args[1] ? parseInt(args[1], 10) : null);
                            console.log(`Arranjo RAID configurado para: ${fs.raid.level} com ${fs.raid.numDisks} discos.`);
                        }
                        break;
                    case 'raid_fail':
                        fs.requireKernelMode('raid_fail');
                        console.log(fs.raid.failDisk(parseInt(args[0], 10)));
                        break;
                    case 'raid_recover':
                        fs.requireKernelMode('raid_recover');
                        console.log(fs.raid.recoverDisk(parseInt(args[0], 10)));
                        break;
                    case 'ssd_status':
                        console.log(fs.ssd.getStatusString());
                        break;
                    case 'ssd_write': {
                        const p = args[0] || '/dados/teste.bin';
                        const nPages = args[1] ? parseInt(args[1], 10) : 4;
                        fs.ssd.writePages(p, nPages);
                        console.log(`${nPages} páginas gravadas em SSD para '${p}'.`);
                        break;
                    }
                    case 'mkdir':
                        fs.mkdir(args[0]);
                        console.log(`Diretório criado: ${args[0]}`);
                        break;
                    case 'create': {
                        let sz = 0;
                        for (let i = 1; i < args.length; i++) {
                            if (args[i] === '--size') sz = parseSize(args[++i]);
                        }
                        const c = fs.createFile(args[0], sz);
                        console.log(`Arquivo '${c.getFullPath()}' criado (${formatSize(c.size)}).`);
                        break;
                    }
                    case 'read_file':
                    case 'read':
                    case 'cat': {
                        const r = fs.readFile(args[0]);
                        console.log(`--- [ARQUIVO: ${r.path}] ---\nProprietário: ${r.owner}:${r.group} (${r.permissions} / ${r.permissionsOctal})\nTamanho: ${formatSize(r.size)}\nBlocos: ${r.dataBlocks.join(', ')}\nConteúdo: ${r.content}`);
                        break;
                    }
                    case 'update': {
                        let uSz = 0;
                        for (let i = 1; i < args.length; i++) {
                            if (args[i] === '--size') uSz = parseSize(args[++i]);
                        }
                        fs.updateFile(args[0], uSz);
                        console.log(`Arquivo '${args[0]}' atualizado para ${formatSize(uSz)}.`);
                        break;
                    }
                    case 'rm':
                        fs.delete(args[0]);
                        console.log(`Item '${args[0]}' removido.`);
                        break;
                    case 'cd':
                        console.log(`Diretório atual: ${fs.cd(args[0] || '/')}`);
                        break;
                    case 'pwd':
                        console.log(fs.pwd());
                        break;
                    case 'ls':
                        fs.list(args[0] || '').forEach(it => {
                            console.log(`  ${it.isDir ? '<DIR>' : '<ARQ>'} ${it.name.padEnd(20)} ${it.formattedSize}`);
                        });
                        break;
                    case 'tree':
                        console.log(fs.getTreeString());
                        break;
                    case 'fs_status':
                        console.log(fs.getDiskStatusString(true));
                        break;
                    case 'strategy':
                        console.log(args[0] ? fs.setStrategy(args[0]) : `Estratégia atual: ${fs.strategy}`);
                        break;
                    case 'compact':
                        console.log(fs.compactDisk());
                        break;
                    case 'exit':
                        process.exit(0);
                        break;
                    default:
                        console.log(`Comando desconhecido: '${cmd}'.`);
                        break;
                }
            }
        } catch (e) {
            console.log(e.message);
        }

        rl.setPrompt(`simulador:${fs.pwd()}> `);
        rl.prompt();
    });
}

if (require.main === module) {
    if (process.argv.includes('demo3') || process.argv.includes('--demo3')) {
        const fs = new FileSystem();
        runStage3Demo(fs);
    } else if (process.argv.includes('demo2') || process.argv.includes('--demo2')) {
        const fs = new FileSystem();
        runStage2Demo(fs);
    } else if (process.argv.includes('demo') || process.argv.includes('--demo')) {
        const fs = new FileSystem();
        runFullDemo(fs);
    } else {
        startCLI();
    }
}

module.exports = {
    FileSystem,
    SimulatedDisk,
    FSNode,
    DiskScheduler,
    RAIDArray,
    SSDManager,
    User,
    UserManager,
    octalToSymbolic,
    symbolicToOctal,
    cipherEncryptDecrypt,
    parseSize,
    formatSize
};
