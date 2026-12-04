// Extension locale Advent of Code : un panneau dans la barre d'activité qui pilote
// <année>/fetch.py et <année>/day_N/code.py (voir aoc.py) ; code.py est lancé sous debugpy. Pas de build : JS brut.
const vscode = require("vscode");
const fs = require("fs");
const path = require("path");
const cp = require("child_process");

let pinnedDay = null; // jour choisi à la main ; sinon jour de l'éditeur actif ou dernier jour
let output;

// --- Repérage des dossiers -------------------------------------------------
function yearDir() {
  const ws = vscode.workspace.workspaceFolders?.[0]?.uri.fsPath;
  if (!ws) return null;
  const conf = vscode.workspace.getConfiguration("aoc").get("yearFolder");
  if (conf) return path.resolve(ws, conf);
  const years = fs.readdirSync(ws)
    .filter((d) => /^\d{4}$/.test(d) && fs.existsSync(path.join(ws, d, "aoc.py")))
    .sort();
  return years.length ? path.join(ws, years[years.length - 1]) : null;
}

function days() {
  const dir = yearDir();
  if (!dir) return [];
  return fs.readdirSync(dir)
    .map((d) => /^day_(\d+)$/.exec(d))
    .filter(Boolean)
    .map((m) => parseInt(m[1], 10))
    .sort((a, b) => a - b);
}

function editorDay() {
  const file = vscode.window.activeTextEditor?.document.uri.fsPath;
  const dir = yearDir();
  if (!file || !dir || !file.startsWith(dir + path.sep)) return null;
  const m = /^day_(\d+)$/.exec(path.relative(dir, file).split(path.sep)[0]);
  return m ? parseInt(m[1], 10) : null;
}

function currentDay() {
  const all = days();
  return pinnedDay ?? editorDay() ?? (all.length ? all[all.length - 1] : null);
}

const dayDir = (day) => path.join(yearDir(), `day_${day}`);
const python = () => vscode.workspace.getConfiguration("aoc").get("python") || "python3"; // pour fetch.py

// --- Exécution ---------------------------------------------------------------
function runInDebugger(day, args) {
  const code = path.join(dayDir(day), "code.py");
  if (!fs.existsSync(code)) {
    vscode.window.showErrorMessage(`${code} introuvable`);
    return;
  }
  const config = {
    name: `AoC jour ${day} ${args.join(" ")}`,
    type: "debugpy",
    request: "launch",
    program: code,
    cwd: dayDir(day),
    args,
    console: "integratedTerminal",
    justMyCode: true,
  };
  // vide = interpréteur sélectionné dans VS Code (extension Python)
  const conf = vscode.workspace.getConfiguration("aoc").get("python");
  if (conf) config.python = conf;
  vscode.workspace.saveAll(false).then(() =>
    vscode.debug.startDebugging(vscode.workspace.workspaceFolders?.[0], config)
  );
}

function runFetch(args, title) {
  return vscode.window.withProgress(
    { location: vscode.ProgressLocation.Notification, title },
    () => new Promise((resolve) => {
      cp.execFile(python(), ["fetch.py", ...args], { cwd: yearDir() }, (err, stdout, stderr) => {
        output.appendLine(`$ python fetch.py ${args.join(" ")}`);
        output.append(stdout + stderr);
        if (err) {
          output.show(true);
          vscode.window.showErrorMessage(`${title} : échec (voir la sortie « AoC »)`);
        }
        resolve(!err);
      });
    })
  );
}

async function open(file, preview = false) {
  if (!fs.existsSync(file)) return;
  const uri = vscode.Uri.file(file);
  if (preview) await vscode.commands.executeCommand("markdown.showPreviewToSide", uri);
  else await vscode.window.showTextDocument(uri);
}

// --- Commandes ---------------------------------------------------------------
async function newDay(refresh) {
  const all = days();
  const day = (all.length ? all[all.length - 1] : 0) + 1;
  if (day > 25 && (await vscode.window.showWarningMessage(`Créer le jour ${day} ?`, "Oui")) !== "Oui") return;
  if (await runFetch([String(day), "--init"], `Création du jour ${day}`)) {
    pinnedDay = null;
    await open(path.join(dayDir(day), "code.py"));
    refresh();
  }
}

async function fetchDay(refresh) {
  const day = currentDay();
  if (!day) return vscode.window.showWarningMessage("Aucun jour : utilise « Ajouter le jour suivant ».");
  if (await runFetch([String(day)], `Collecte du jour ${day}`)) {
    await open(path.join(dayDir(day), "puzzle.md"), true);
    vscode.window.showInformationMessage(`Jour ${day} : énoncé et input récupérés`);
    refresh();
  }
}

async function addTest(refresh) {
  const day = currentDay();
  if (!day) return;
  const part = await vscode.window.showQuickPick(["1", "2"], { title: `Jour ${day} — test pour quelle partie ?` });
  if (!part) return;

  // Entrée : sélection de l'éditeur (ex. bloc d'exemple dans puzzle.md), sinon presse-papiers, sinon saisie
  const editor = vscode.window.activeTextEditor;
  const selection = editor && !editor.selection.isEmpty ? editor.document.getText(editor.selection) : "";
  const clipboard = await vscode.env.clipboard.readText();
  const preview = (s) => s.replace(/\n/g, "⏎").slice(0, 60);
  const sources = [];
  if (selection) sources.push({ label: "Sélection", detail: preview(selection), text: selection });
  if (clipboard) sources.push({ label: "Presse-papiers", detail: preview(clipboard), text: clipboard });
  sources.push({ label: "Saisir (une ligne)", text: null });
  const source = await vscode.window.showQuickPick(sources, { title: "Entrée du test" });
  if (!source) return;
  let text = source.text;
  if (text === null) {
    text = await vscode.window.showInputBox({ title: "Entrée du test" });
    if (!text) return;
  }
  if (!text.endsWith("\n")) text += "\n";

  const expected = await vscode.window.showInputBox({ title: "Réponse attendue", prompt: preview(text) });
  if (expected === undefined || expected === "") return;

  const dir = dayDir(day);
  const jsonPath = path.join(dir, "tests.json");
  const tests = fs.existsSync(jsonPath) ? JSON.parse(fs.readFileSync(jsonPath, "utf8")) : [];
  let n = 1;
  while (fs.existsSync(path.join(dir, `input_test_p${part}_${n}.txt`))) n++;
  const file = `input_test_p${part}_${n}.txt`;
  fs.writeFileSync(path.join(dir, file), text);
  tests.push({ part: Number(part), file, expected });
  fs.writeFileSync(jsonPath, JSON.stringify(tests, null, 2) + "\n");
  vscode.window.showInformationMessage(`Test ajouté : partie ${part}, ${file} → ${expected}`);
  refresh();
}

async function pickDay(refresh) {
  const items = [{ label: "Automatique", description: "jour du fichier ouvert, sinon le dernier", day: null }]
    .concat(days().reverse().map((d) => ({ label: `Jour ${d}`, day: d })));
  const pick = await vscode.window.showQuickPick(items, { title: "Jour actif" });
  if (!pick) return;
  pinnedDay = pick.day;
  if (pick.day) await open(path.join(dayDir(pick.day), "code.py"));
  refresh();
}

// --- Arbre de la barre latérale ---------------------------------------------
function action(label, icon, command, args = [], tooltip) {
  const item = new vscode.TreeItem(label);
  item.iconPath = new vscode.ThemeIcon(icon);
  item.command = { command, title: label, arguments: args };
  item.tooltip = tooltip;
  return item;
}

function group(label, icon, children) {
  const item = new vscode.TreeItem(label, vscode.TreeItemCollapsibleState.Expanded);
  item.iconPath = new vscode.ThemeIcon(icon);
  item.children = children;
  return item;
}

class Provider {
  constructor() {
    this._emitter = new vscode.EventEmitter();
    this.onDidChangeTreeData = this._emitter.event;
  }
  refresh() { this._emitter.fire(); }
  getTreeItem(item) { return item; }
  getChildren(item) {
    if (item) return item.children ?? [];
    const day = currentDay();
    const roots = [
      action("Ajouter le jour suivant", "add", "aoc.newDay", [], "Crée day_N+1/code.py (sans réseau)"),
    ];
    if (!day) return roots;

    const dir = dayDir(day);
    const nTests = fs.existsSync(path.join(dir, "tests.json"))
      ? JSON.parse(fs.readFileSync(path.join(dir, "tests.json"), "utf8")).length : 0;
    roots.push(
      action(`Collecter le jour ${day}`, "cloud-download", "aoc.fetch", [], "fetch.py : énoncé (puzzle.md) + input_a.txt"),
      action("Ajouter un jeu de test", "beaker", "aoc.addTest", [],
        `Depuis la sélection ou le presse-papiers → tests.json (${nTests} test(s) saisis)`),
      group("Partie 1", "symbol-number", [
        action("Tests partie 1", "beaker", "aoc.run", [["-p", "1", "--test"]]),
        action("Partie 1 (tests + input)", "play", "aoc.run", [["-p", "1"]]),
        action("Soumettre partie 1", "rocket", "aoc.run", [["-p", "1", "--submit"]]),
      ]),
      group("Partie 2", "symbol-number", [
        action("Tests partie 2", "beaker", "aoc.run", [["-p", "2", "--test"]]),
        action("Partie 2 (tests + input)", "play", "aoc.run", [["-p", "2"]]),
        action("Soumettre partie 2", "rocket", "aoc.run", [["-p", "2", "--submit"]]),
      ]),
      group("Fichiers", "files", ["code.py", "puzzle.md", "input_a.txt", "tests.json"]
        .filter((f) => fs.existsSync(path.join(dir, f)))
        .map((f) => {
          const item = new vscode.TreeItem(f);
          item.resourceUri = vscode.Uri.file(path.join(dir, f));
          item.command = { command: "vscode.open", title: f, arguments: [item.resourceUri] };
          return item;
        })),
    );
    return roots;
  }
}

function activate(context) {
  output = vscode.window.createOutputChannel("AoC");
  const provider = new Provider();
  const view = vscode.window.createTreeView("aoc.actions", { treeDataProvider: provider });
  const refresh = () => {
    const day = currentDay();
    view.description = day ? `jour ${day}${pinnedDay ? " 📌" : ""}` : "";
    provider.refresh();
  };
  const reg = (id, fn) => context.subscriptions.push(vscode.commands.registerCommand(id, fn));
  reg("aoc.newDay", () => newDay(refresh));
  reg("aoc.fetch", () => fetchDay(refresh));
  reg("aoc.addTest", () => addTest(refresh));
  reg("aoc.pickDay", () => pickDay(refresh));
  reg("aoc.refresh", refresh);
  reg("aoc.run", (args) => { const d = currentDay(); if (d) runInDebugger(d, args); });

  const watcher = vscode.workspace.createFileSystemWatcher("**/day_*/**");
  watcher.onDidCreate(refresh); watcher.onDidDelete(refresh);
  context.subscriptions.push(output, view, watcher,
    vscode.window.onDidChangeActiveTextEditor(refresh));
  refresh();
}

module.exports = { activate, deactivate() {} };
