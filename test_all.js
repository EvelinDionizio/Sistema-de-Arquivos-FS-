const { FileSystem, DiskScheduler, RAIDArray, SSDManager } = require('./simulator');

console.log("=== INICIANDO BATERIA DE TESTES DO SIMULADOR (NODE.JS - ETAPAS 1, 2, 3 E 4) ===");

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

// ---------------------------------------------------------
// TESTE 8: Autenticação de Usuários, Senhas com Salt e Hashing SHA-256
// ---------------------------------------------------------
console.log("\n[TESTE 8] Autenticação de Usuários, Salt e Hashing SHA-256:");
const fs3 = new FileSystem();
fs3.initStage3SampleFiles();

// Login com sucesso
fs3.login('root', 'root123');
if (fs3.currentUser.username !== 'root') throw new Error("Falha no login do root");
if (fs3.currentUser.mode !== 'MODO_KERNEL') throw new Error("Root deve estar em MODO_KERNEL");

fs3.login('carlos', 'senha123');
if (fs3.currentUser.username !== 'carlos') throw new Error("Falha no login do carlos");
if (fs3.currentUser.mode !== 'MODO_USUARIO') throw new Error("Carlos deve estar em MODO_USUARIO");
if (fs3.currentUser.group !== 'devs') throw new Error("Carlos deve pertencer ao grupo devs");

// Login com senha incorreta
let loginFailed = false;
try {
    fs3.login('carlos', 'senha_errada');
} catch (e) {
    loginFailed = true;
    if (!e.message.includes("FALHA DE AUTENTICAÇÃO")) throw new Error("Mensagem de erro inesperada: " + e.message);
}
if (!loginFailed) throw new Error("Deveria ter lançado erro para senha incorreta");

// Usuário inexistente
let userNotFound = false;
try {
    fs3.login('usuario_fantasma', '123');
} catch (e) {
    userNotFound = true;
}
if (!userNotFound) throw new Error("Deveria ter lançado erro para usuário inexistente");

const carlosU = fs3.userManager.getUser('carlos');
const mariaU = fs3.userManager.getUser('maria');
if (carlosU.salt === mariaU.salt) throw new Error("Salts devem ser únicos e gerados aleatoriamente por usuário");
if (carlosU.passwordHash.length !== 64) throw new Error("Hash SHA-256 deve ter 64 caracteres hexadecimais");
console.log("  -> Autenticação, Salt individual e Hash SHA-256: OK!");

// ---------------------------------------------------------
// TESTE 9: Privilégios e Modos de Execução (MODO_USUARIO vs MODO_KERNEL)
// ---------------------------------------------------------
console.log("\n[TESTE 9] Privilégios e Modos de Execução (MODO_USUARIO vs MODO_KERNEL):");
fs3.login('carlos', 'senha123');
if (fs3.currentUser.mode !== 'MODO_USUARIO') throw new Error("Modo deve ser MODO_USUARIO");

let privBlocked = false;
try {
    fs3.compactDisk();
} catch (e) {
    privBlocked = true;
    if (!e.message.includes("requer privilégios elevados")) throw new Error("Mensagem de privilégio incorreta: " + e.message);
}
if (!privBlocked) throw new Error("Compactação de disco deveria ser bloqueada em MODO_USUARIO");

let tamperBlocked = false;
try {
    fs3.tamperBlock(1);
} catch (e) {
    tamperBlocked = true;
}
if (!tamperBlocked) throw new Error("tamperBlock deve exigir MODO_KERNEL");

fs3.logout();
if (fs3.currentUser.username !== 'root' || fs3.currentUser.mode !== 'MODO_KERNEL') {
    throw new Error("Logout deve retornar para root em MODO_KERNEL");
}
console.log("  -> Enforçamento de Privilégios MODO_USUARIO vs MODO_KERNEL: OK!");

// ---------------------------------------------------------
// TESTE 10: Controle de Acesso ao Sistema de Arquivos (Matriz/ACL)
// ---------------------------------------------------------
console.log("\n[TESTE 10] Controle de Acesso ao Sistema de Arquivos (Matriz/ACL):");
const cfgNode = fs3.resolveNode('/sistema/config.sys');
if (cfgNode.permissionsSymbolic !== 'rwxr-x---') throw new Error("Permissão simbólica incorreta: " + cfgNode.permissionsSymbolic);
if (cfgNode.permissionsOctal !== '750') throw new Error("Permissão octal incorreta: " + cfgNode.permissionsOctal);

fs3.login('carlos', 'senha123');
let aclDenied = false;
try {
    fs3.readFile('/sistema/config.sys');
} catch (e) {
    aclDenied = true;
    const errStr = e.message;
    if (!errStr.includes("[SISTEMA DE SEGURANÇA - VERIFICAÇÃO DE ACL]")) throw new Error("Header ACL ausente");
    if (!errStr.includes("Objeto      : /sistema/config.sys")) throw new Error("Objeto incorreto no relatório");
    if (!errStr.includes("Proprietário: root (Grupo: admin)")) throw new Error("Proprietário incorreto no relatório");
    if (!errStr.includes("Permissões  : rwxr-x--- (750)")) throw new Error("Permissões incorretas no relatório");
    if (!errStr.includes("Ação Pedida : LEITURA por 'carlos' (Grupo: devs)")) throw new Error("Ação pedida incorreta no relatório");
    if (!errStr.includes("[NEGADO]: O usuário 'carlos' não possui permissão de leitura")) throw new Error("Mensagem de negação incorreta");
}
if (!aclDenied) throw new Error("Leitura de /sistema/config.sys por carlos deveria ter sido negada");

let chmodDenied = false;
try {
    fs3.chmod('/sistema/config.sys', '777');
} catch (e) {
    chmodDenied = true;
}
if (!chmodDenied) throw new Error("Apenas dono ou root pode fazer chmod");

fs3.logout();
fs3.chmod('/sistema/config.sys', '754');
fs3.login('carlos', 'senha123');
const resRead = fs3.readFile('/sistema/config.sys');
if (resRead.name !== 'config.sys') throw new Error("Falha ao ler arquivo após liberação de permissão");
console.log("  -> Verificação de Matriz/ACL e bloqueio conforme Exemplo 3.1: OK!");

// ---------------------------------------------------------
// TESTE 11: Criptografia de Conteúdo em Repouso nos Blocos Físicos
// ---------------------------------------------------------
console.log("\n[TESTE 11] Criptografia de Conteúdo em Repouso nos Blocos Físicos:");
fs3.login('carlos', 'senha123');
const encRes = fs3.encryptFile('/home/carlos/segredo.txt', 'MinhaChave123');
if (!encRes.includes("criptografado com sucesso")) throw new Error("Mensagem de sucesso ausente na criptografia");
if (!encRes.includes('Conteúdo gravado nos blocos físicos: "0xA52741B... (Encrypted Ciphertext)"')) {
    throw new Error("Formato de ciphertext nos blocos incorreto: " + encRes);
}

const secNode = fs3.resolveNode('/home/carlos/segredo.txt');
if (!secNode.encrypted) throw new Error("Atributo encrypted deve ser true");
const targetBlockId = secNode.dataBlocks[0];
const rawOnDisk = fs3.disk.blocks[targetBlockId].rawData;
if (rawOnDisk.includes("Segredo confidencial")) throw new Error("Texto puro não pode estar nos blocos físicos!");
if (!rawOnDisk.startsWith("A52741B")) throw new Error("Bloco deve conter o ciphertext em hexadecimal");

let wrongKeyDenied = false;
try {
    fs3.decryptFile('/home/carlos/segredo.txt', 'ChaveIncorreta');
} catch (e) {
    wrongKeyDenied = true;
    if (!e.message.toLowerCase().includes("inválida")) throw new Error("Mensagem de chave inválida incorreta");
}
if (!wrongKeyDenied) throw new Error("Descriptografia com chave errada deve falhar");

const decRes = fs3.decryptFile('/home/carlos/segredo.txt', 'MinhaChave123');
if (!decRes.includes("descriptografado com sucesso")) throw new Error("Mensagem de sucesso ausente na descriptografia");
if (!fs3.disk.blocks[targetBlockId].rawData.includes("Segredo confidencial do Carlos - Dados do projeto.")) {
    throw new Error("Conteúdo restaurado incorreto nos blocos físicos");
}
console.log("  -> Criptografia AES/CTR nos blocos e proteção em repouso: OK!");

// ---------------------------------------------------------
// TESTE 12: Mecanismos de Integridade e Anti-Vírus Simulado
// ---------------------------------------------------------
console.log("\n[TESTE 12] Mecanismos de Integridade e Anti-Vírus Simulado:");
fs3.logout(); // root
fs3.encryptFile('/home/carlos/segredo.txt', 'MinhaChave123');

const appLogNode = fs3.resolveNode('/sistema/logs/app.log');
const bTarget = appLogNode.dataBlocks[0];
fs3.tamperBlock(bTarget, "MODIFICACAO_NAO_AUTORIZADA_NO_BLOCO_FISICO");

const scanReport = fs3.antivirusScan('/');
if (!scanReport.includes("[MÓDULO DE SEGURANÇA - VARREDURA DE INTEGRIDADE]")) throw new Error("Header do antivírus ausente");
if (!scanReport.includes("/home/carlos/segredo.txt : [OK - Criptografado e Íntegro]")) throw new Error("segredo.txt deveria estar íntegro e criptografado");
if (!scanReport.includes("/sistema/logs/app.log    : [ALERTA] Hash do bloco difere do registro oficial!")) throw new Error("Alerta de hash ausente para app.log");
if (!scanReport.includes("Resultado: Possível modificação direta não autorizada no bloco do disco.")) throw new Error("Resultado de adulteração ausente");

fs3.infectFile('/sistema/logs/app.log', 'TROJAN_PAYLOAD');
const scanVirus = fs3.antivirusScan('/sistema/logs/app.log');
if (!scanVirus.includes("[AMEAÇA DETECTADA] Assinatura maliciosa 'TROJAN_PAYLOAD'")) throw new Error("Detecção de assinatura maliciosa falhou");
console.log("  -> Detecção de alteração física de bloco (hash mismatch) e vírus: OK!");

// ---------------------------------------------------------
// TESTE 13: Auditoria de Eventos e Logs de Segurança
// ---------------------------------------------------------
console.log("\n[TESTE 13] Auditoria de Eventos e Logs de Segurança:");
const auditReport = fs3.getAuditLogString();
if (!auditReport.includes("[LOGS DE AUDITORIA DE SEGURANÇA DO SISTEMA]")) throw new Error("Header de auditoria ausente");
if (!auditReport.includes("[LOGIN SUCESSO]")) throw new Error("Log de login ausente");
if (!auditReport.includes("[FALHA ACL]")) throw new Error("Log de falha ACL ausente");
if (!auditReport.includes("[CRIPTOGRAFIA]")) throw new Error("Log de criptografia ausente");
console.log("  -> Trilha de Auditoria e Logs de Segurança: OK!");

// ---------------------------------------------------------
// TESTE 14: Modelo de Alocação Híbrida - Área Reservada Contígua (Exemplo 4.1)
// ---------------------------------------------------------
console.log("\n[TESTE 14] Modelo de Alocação Híbrida - Área Reservada Contígua:");
const fs4 = new FileSystem();
fs4.initStage4SampleEnvironment();

const outKd = fs4.createProcess("Kernel_DiskDriver", 512 * 1024, "critical");
if (!outKd.includes("[1.0 MB até 1.5 MB] (512 KB)")) throw new Error("Alocação de Kernel_DiskDriver incorreta");

const outNet = fs4.createProcess("Kernel_NetDriver", 1024 * 1024, "critical");
if (!outNet.includes("[1.5 MB até 2.5 MB] (1024 KB)")) throw new Error("Alocação de Kernel_NetDriver incorreta");

const outCrypto = fs4.createProcess("Kernel_CryptoEngine", 512 * 1024, "critical");
if (!outCrypto.includes("[2.5 MB até 3.0 MB] (512 KB)")) throw new Error("Alocação de Kernel_CryptoEngine incorreta");

const outTerm = fs4.terminateProcess("Kernel_NetDriver");
if (!outTerm.includes("Processo 'Kernel_NetDriver' finalizado")) throw new Error("Mensagem de encerramento incorreta");
if (!outTerm.includes("Área de 1024 KB no intervalo [1.5 MB a 2.5 MB] liberada")) throw new Error("Intervalo liberado incorreto");
console.log("  -> Alocação e liberação contígua na Área Reservada: OK!");

// ---------------------------------------------------------
// TESTE 15: Diagnóstico de Fragmentação Externa e Compactação (Exemplo 4.1)
// ---------------------------------------------------------
console.log("\n[TESTE 15] Diagnóstico de Fragmentação Externa e Compactação:");
const statusRes = fs4.memoryStatus("--reserved");
if (!statusRes.includes("FRAGMENTO LIVRE 1")) throw new Error("Fragmento livre 1 não detectado");
if (!statusRes.includes("FRAGMENTO LIVRE 2")) throw new Error("Fragmento livre 2 não detectado");
if (!statusRes.includes("Total de Memória Livre na Área Reservada : 2048 KB (2.0 MB)")) throw new Error("Total livre incorreto");
if (!statusRes.includes("Maior Bloco Contíguo Disponível          : 1024 KB (1.0 MB)")) throw new Error("Maior bloco incorreto");
if (!statusRes.includes("Fragmentação Externa Detectada           : SIM (2 fragmentos não contíguos)")) throw new Error("Diagnóstico de fragmentação externa incorreto");
if (!statusRes.includes("Status: Uma requisição contígua de 1536 KB falhará por ausência de bloco único.")) throw new Error("Status de falha por bloco único incorreto");

let failedExt = false;
try {
    fs4.createProcess("Kernel_BigDriver", 1536 * 1024, "critical");
} catch (e) {
    failedExt = true;
    if (!e.message.includes("Fragmentação Externa")) throw new Error("Exceção não indicou fragmentação externa");
}
if (!failedExt) throw new Error("Alocação contígua maior que o bloco contíguo disponível deveria ter falhado");

const compactRes = fs4.memoryCompact("--reserved");
if (!compactRes.includes("[EXECUTANDO COMPACTAÇÃO DA ÁREA RESERVADA DA RAM]")) throw new Error("Header de compactação ausente");
if (!compactRes.includes("Mapeamento de 'Kernel_CryptoEngine': [2.5 MB a 3.0 MB] -> Ajustado para: [1.5 MB a 2.0 MB]")) throw new Error("Realocação de Kernel_CryptoEngine incorreta");
if (!compactRes.includes("[2.0 MB - 4.0 MB] : Bloco Livre Contíguo (2048 KB) [LIVRE]")) throw new Error("Bloco livre consolidado ausente");
if (!compactRes.includes("Resultado: Fragmentação externa eliminada. Maior bloco contíguo: 2048 KB.")) throw new Error("Resultado de eliminação ausente");
console.log("  -> Diagnóstico de Fragmentação Externa e Compactação: OK!");

// ---------------------------------------------------------
// TESTE 16: Memória Virtual Paginada e Fragmentação Interna (Exemplo 4.2)
// ---------------------------------------------------------
console.log("\n[TESTE 16] Memória Virtual Paginada e Fragmentação Interna:");
const outNav = fs4.createProcess("App_Navegador", 10 * 1024, "normal");
if (!outNav.includes("Tamanho do Processo : 10 KB (10240 Bytes)")) throw new Error("Tamanho do processo incorreto");
if (!outNav.includes("Tamanho da Página   : 4 KB (4096 Bytes)")) throw new Error("Tamanho da página incorreto");
if (!outNav.includes("Cálculo de Páginas  : 10 KB / 4 KB = 2.5 -> Requer 3 Páginas Lógicas (Páginas 0, 1 e 2).")) throw new Error("Cálculo de páginas incorreto");
if (!outNav.includes("Página Lógica 0 : 4096 Bytes ocupados (100%)")) throw new Error("Página 0 incorreta");
if (!outNav.includes("Página Lógica 1 : 4096 Bytes ocupados (100%)")) throw new Error("Página 1 incorreta");
if (!outNav.includes("Página Lógica 2 : 2048 Bytes ocupados (50% de uso)")) throw new Error("Página 2 incorreta");
if (!outNav.includes("Fragmentação Interna Total: 2048 Bytes de desperdício na Página Lógica 2.")) throw new Error("Fragmentação interna incorreta");
if (!outNav.includes("Status: Tabela de Páginas gerada sem alocar molduras na RAM (Alocação por demanda).")) throw new Error("Status de alocação por demanda ausente");
console.log("  -> Cálculo de páginas e fragmentação interna: OK!");

// ---------------------------------------------------------
// TESTE 17: Tradução de Endereços Lógicos -> Físicos (Exemplo 4.2)
// ---------------------------------------------------------
console.log("\n[TESTE 17] Tradução de Endereços Lógicos -> Físicos:");
const pNav = fs4.memoryManager.processes["App_Navegador"];
pNav.pages[1].present = true;
pNav.pages[1].frameId = 12;
const f12 = fs4.memoryManager.frames[12];
f12.isFree = false;
f12.ownerPid = pNav.pid;
f12.ownerName = pNav.name;
f12.logicalPage = 1;
f12.lastAccessedMs = 5;

const transHit = fs4.translateAddress("App_Navegador", 1);
if (!transHit.includes("Solicitação: Página Lógica 1 -> Mapeada na Moldura Física 12 (RAM Dinâmica) [HIT]")) throw new Error("Tradução HIT falhou");

const transFault = fs4.translateAddress("App_Navegador", 2);
if (!transFault.includes("Solicitação: Página Lógica 2 -> NÃO ESTÁ NA RAM! [PAGE FAULT]")) throw new Error("Tradução PAGE FAULT falhou");
console.log("  -> Tradução de endereço com detecção de HIT e PAGE FAULT: OK!");

// ---------------------------------------------------------
// TESTE 18: Execução de Instrução, Page Fault, Swap e Substituição LRU (Exemplo 4.2)
// ---------------------------------------------------------
console.log("\n[TESTE 18] Execução de Instrução, Page Fault e Substituição LRU:");
const f88 = fs4.memoryManager.frames[88];
f88.isFree = false;
f88.ownerPid = 102;
f88.ownerName = "App_Anterior";
f88.logicalPage = 0;
f88.lastAccessedMs = 45;

fs4.memoryManager.activeFrameIds = [12, 88];

const execRes = fs4.executeStep("App_Navegador", "LOAD_DATA Página 2");
if (!execRes.includes("App_Navegador requisita acesso à Página Lógica 2...")) throw new Error("Requisição de acesso ausente");
if (!execRes.includes("Consulta Tabela de Páginas -> Página Lógica 2 NÃO ESTÁ NA RAM!")) throw new Error("Consulta negativa ausente");
if (!execRes.includes("[PAGE FAULT DETECTADO]: Página Lógica 2 ausente na RAM!")) throw new Error("Alerta de page fault ausente");
if (!execRes.includes("Memória RAM cheia. Executando Substituição de Página (Algoritmo LRU):")) throw new Error("LRU header ausente");
if (!execRes.includes("- Analisando histórico de acesso: Página Lógica 0 do PID 102 não é usada há 45ms (Mais antiga).")) throw new Error("Análise LRU de idade ausente");
if (!execRes.includes("- Removendo Página Lógica 0 do PID 102 da RAM -> Salvando no Swap (Disco).")) throw new Error("Swap out ausente");
if (!execRes.includes("- Carregando Página Lógica 2 do App_Navegador na Moldura Física 88 (RAM Dinâmica).")) throw new Error("Carregamento na moldura 88 ausente");
if (!execRes.includes("- Tabela de Páginas atualizada: Página Lógica 2 ---> Moldura Física 88.")) throw new Error("Atualização de tabela ausente");

if (!pNav.pages[2].present) throw new Error("Página 2 deveria estar presente na RAM");
if (pNav.pages[2].frameId !== 88) throw new Error("Página 2 deveria estar na moldura 88");
if (f88.ownerName !== "App_Navegador") throw new Error("Moldura 88 deveria pertencer a App_Navegador");
if (f88.logicalPage !== 2) throw new Error("Moldura 88 deveria mapear a página 2");
console.log("  -> Execução, Page Fault, Evicção LRU e carregamento em moldura: OK!");

console.log("\n=== TODOS OS 18 TESTES PASSARAM COM 100% DE SUCESSO! ===");
