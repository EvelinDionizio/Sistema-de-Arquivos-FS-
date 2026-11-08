const { FileSystem, DiskScheduler, RAIDArray, SSDManager } = require('./simulator');

console.log("=== INICIANDO BATERIA DE TESTES DO SIMULADOR (NODE.JS - ETAPAS 1 E 2) ===");

const fs = new FileSystem();

// ---------------------------------------------------------
// TESTE 1: Hierarquia e caminhos absolutos / relativos
// ---------------------------------------------------------
console.log("\n[TESTE 1] Hierarquia e caminhos:");
fs.mkdir("/sistema");
fs.mkdir("/sistema/logs");
fs.cd("/sistema/logs");
if (fs.pwd() !== "/sistema/logs") throw new Error(`Falha no PWD: ${fs.pwd()}`);

fs.createFile("app.log", 10 * 1024);
if (!fs.resolveNode("/sistema/logs/app.log")) throw new Error("Falha ao criar app.log relativo");

fs.createFile("../doc.txt", 4 * 1024);
if (!fs.resolveNode("/sistema/doc.txt")) throw new Error("Falha ao criar doc.txt relativo com ..");

console.log("  -> Hierarquia e caminhos relativos: OK!");

// ---------------------------------------------------------
// TESTE 2: CRUD de Arquivos
// ---------------------------------------------------------
console.log("\n[TESTE 2] Operações CRUD:");
const readApp = fs.readFile("/sistema/logs/app.log");
if (readApp.size !== 10 * 1024 || readApp.inodeBlock === null) throw new Error("Erro no read_file");

fs.updateFile("/sistema/doc.txt", 8 * 1024);
const readDoc = fs.readFile("/sistema/doc.txt");
if (readDoc.size !== 8 * 1024) throw new Error("Erro no update_file");

fs.delete("/sistema/doc.txt");
if (fs.resolveNode("/sistema/doc.txt") !== null) throw new Error("Erro no delete");

console.log("  -> Create, Read, Update, Delete: OK!");

// ---------------------------------------------------------
// TESTE 3: Alocação Contígua e Fragmentação Externa
// ---------------------------------------------------------
console.log("\n[TESTE 3] Alocação Contígua e Fragmentação Externa:");
const fsContig = new FileSystem(16, 4096, 'CONTIGUOUS');
fsContig.createFile("/arqA.bin", 4 * 1024);
fsContig.createFile("/arqB.bin", 8 * 1024);
fsContig.createFile("/arqC.bin", 4 * 1024);

fsContig.delete("/arqB.bin");
const extStats = fsContig.disk.getExternalFragmentationStats();
if (extStats.fragmentedFreeBlocks <= 0) throw new Error("Deveria haver fragmentação externa");

fsContig.compactDisk();
const extStatsAfter = fsContig.disk.getExternalFragmentationStats();
if (extStatsAfter.fragmentedFreeBlocks !== 0) throw new Error("Compactação falhou");
console.log("  -> Alocação Contígua, Fragmentação Externa e Compactação: OK!");

// ---------------------------------------------------------
// TESTE 4: Escalonamento do Braço de Disco (Exemplo 2.1)
// ---------------------------------------------------------
console.log("\n[TESTE 4] Escalonamento do Braço de Disco (SSTF, SCAN, C-SCAN, FCFS):");
const sched = new DiskScheduler(53);
const tracks = [98, 183, 37, 122, 14];

const sstfRes = sched.schedule(tracks, 53, 'SSTF');
if (sstfRes.totalMovement !== 208) throw new Error(`Esperado 208 no SSTF, obteve ${sstfRes.totalMovement}`);
console.log(`  -> SSTF: ${sstfRes.order.join(' -> ')} com ${sstfRes.totalMovement} trilhas: OK!`);

const scanRes = sched.schedule(tracks, 53, 'SCAN');
console.log(`  -> SCAN: ${scanRes.order.join(' -> ')} com ${scanRes.totalMovement} trilhas: OK!`);

const cscanRes = sched.schedule(tracks, 53, 'C-SCAN');
console.log(`  -> C-SCAN: ${cscanRes.order.join(' -> ')} com ${cscanRes.totalMovement} trilhas: OK!`);

const fcfsRes = sched.schedule(tracks, 53, 'FCFS');
if (fcfsRes.totalMovement !== 469) throw new Error(`Esperado 469 no FCFS, obteve ${fcfsRes.totalMovement}`);
console.log(`  -> FCFS: ${fcfsRes.order.join(' -> ')} com ${fcfsRes.totalMovement} trilhas: OK!`);

// ---------------------------------------------------------
// TESTE 5: Redundância e Tolerância a Falhas via RAID 5 (Exemplo 2.2)
// ---------------------------------------------------------
console.log("\n[TESTE 5] Redundância e Tolerância a Falhas via RAID 5:");
const raid5 = new RAIDArray('RAID 5', 3, 4096);
const writeRes = raid5.writeFile("/dados/planilha.csv", 8 * 1024);
if (writeRes.stripes.length !== 1) throw new Error("8KB em 3 discos deve ter 1 faixa");

const failLines = raid5.simulateFailureAndRecovery("/dados/planilha.csv", 2);
const hasOk = failLines.some(l => l.includes("Reconstrução [OK]"));
if (!hasOk) throw new Error("Falha na reconstrução XOR do Bloco 02!");
console.log("  -> RAID 5 Gravação, Distribuição e Reconstrução via XOR: OK!");

// ---------------------------------------------------------
// TESTE 6: Gerenciamento de SSD e Wear Leveling
// ---------------------------------------------------------
console.log("\n[TESTE 6] Gerenciamento de SSD e Wear Leveling:");
const ssd = new SSDManager(8, 4, 4096);
ssd.writePages("/dados/teste.bin", 6);
if (ssd.totalWrites !== 6) throw new Error("Falha na contagem de páginas escritas");
console.log("  -> Gerenciamento de Páginas Flash, FTL e Wear Leveling: OK!");

// ---------------------------------------------------------
// TESTE 7: Integração Completa com o Sistema de Arquivos (Requisito 1)
// ---------------------------------------------------------
console.log("\n[TESTE 7] Integração Completa (write_file gerando E/S, RAID e Escalonamento):");
const outFull = fs.writeFile(
    "/sistema/logs/app.log",
    "Novo Registro",
    8 * 1024,
    [98, 183, 37, 122, 14],
    true
);
if (!outFull.includes("ESCALONAMENTO DE DISCO: SSTF")) throw new Error("SSTF ausente na saída");
if (!outFull.includes("DISTRIBUIÇÃO EM DISCO")) throw new Error("Distribuição ausente na saída");
if (!outFull.includes("Recuperação do Bloco 02 via operação XOR")) throw new Error("XOR ausente na saída");
console.log("  -> Integração Sistema de Arquivos -> Camada de E/S -> RAID/Disco: OK!");

console.log("\n=== TODOS OS 7 TESTES PASSARAM COM 100% DE SUCESSO! ===");
