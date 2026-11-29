#!/usr/bin/env node
// Regenerates the plugin's skills/ folder from the OpenSpec CLI installed on this machine.
//
// The skill texts ship inside the @fission-ai/openspec npm package: this script asks the
// installed CLI for them, exactly as `openspec init --scope global` does, and writes them
// under skills/. Running it twice with the same CLI version changes nothing.
//
// Usage: node resources/sync-skills.mjs [--check]
//   --check  exit 1 if skills/ differs from what the installed CLI would write; write nothing.

import { execSync } from 'node:child_process';
import { existsSync, mkdirSync, readdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const SKILL_PREFIX = 'openspec';
const pluginRoot = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const skillsDir = path.join(pluginRoot, 'skills');
const checkOnly = process.argv.includes('--check');

function locateOpenSpecPackage() {
  // A single command string: on Windows npm is a .cmd script that only a shell can run.
  const globalRoot = execSync('npm root -g', { encoding: 'utf8' }).trim();
  const packageDir = path.join(globalRoot, '@fission-ai', 'openspec');
  if (!existsSync(path.join(packageDir, 'package.json'))) {
    throw new Error(`OpenSpec CLI not found in ${globalRoot}. Install it: npm install -g @fission-ai/openspec@latest`);
  }
  return packageDir;
}

async function loadInternalModule(packageDir, relativePath) {
  return import(pathToFileURL(path.join(packageDir, 'dist', relativePath)).href);
}

function normalizeLineEndings(text) {
  return text.replaceAll('\r\n', '\n');
}

function readExistingSkills() {
  if (!existsSync(skillsDir)) return [];
  return readdirSync(skillsDir, { withFileTypes: true })
    .filter((entry) => entry.isDirectory() && entry.name.startsWith(SKILL_PREFIX))
    .map((entry) => entry.name);
}

function listSkillFiles(skillName) {
  return readdirSync(path.join(skillsDir, skillName), { recursive: true, withFileTypes: true })
    .filter((entry) => entry.isFile())
    .map((entry) => path.relative(path.join(skillsDir, skillName), path.join(entry.parentPath, entry.name)))
    .map((relativePath) => relativePath.split(path.sep).join('/'));
}

// Paths under skills/ that the CLI no longer ships: whole skill folders, and files inside a kept skill.
function listObsoletePaths(expectedSkills) {
  const obsoletePaths = [];
  for (const skillName of readExistingSkills()) {
    const expectedFiles = expectedSkills.get(skillName);
    if (!expectedFiles) {
      obsoletePaths.push(skillName);
      continue;
    }
    for (const fileName of listSkillFiles(skillName)) {
      if (!expectedFiles.has(fileName)) obsoletePaths.push(`${skillName}/${fileName}`);
    }
  }
  return obsoletePaths;
}

function listDifferences(expectedSkills) {
  const differences = [];
  for (const [skillName, files] of expectedSkills) {
    for (const [fileName, text] of files) {
      const target = path.join(skillsDir, skillName, fileName);
      const current = existsSync(target) ? normalizeLineEndings(readFileSync(target, 'utf8')) : undefined;
      if (current !== text) differences.push(`${current === undefined ? 'missing' : 'changed'}: ${skillName}/${fileName}`);
    }
  }
  for (const obsoletePath of listObsoletePaths(expectedSkills)) differences.push(`obsolete: ${obsoletePath}`);
  return differences;
}

function writeSkills(expectedSkills) {
  for (const obsoletePath of listObsoletePaths(expectedSkills)) {
    rmSync(path.join(skillsDir, obsoletePath), { recursive: true, force: true });
  }
  for (const [skillName, files] of expectedSkills) {
    for (const [fileName, text] of files) {
      const target = path.join(skillsDir, skillName, fileName);
      mkdirSync(path.dirname(target), { recursive: true });
      writeFileSync(target, text);
    }
  }
}

const packageDir = locateOpenSpecPackage();
const { version } = JSON.parse(readFileSync(path.join(packageDir, 'package.json'), 'utf8'));
const { expectedSkillFiles } = await loadInternalModule(packageDir, 'core/skill-installer.js');
const expectedSkills = expectedSkillFiles(version);
const differences = listDifferences(expectedSkills);

if (checkOnly) {
  if (differences.length) {
    console.error(`skills/ is not in sync with OpenSpec ${version}:\n  ${differences.join('\n  ')}`);
    process.exit(1);
  }
  console.log(`skills/ matches OpenSpec ${version} (${expectedSkills.size} skills).`);
} else {
  writeSkills(expectedSkills);
  console.log(`Wrote ${expectedSkills.size} skills from OpenSpec ${version}` +
    (differences.length ? ` (${differences.length} change(s)).` : ' (already up to date).'));
}
