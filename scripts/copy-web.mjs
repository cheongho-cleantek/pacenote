/**
 * 웹 앱 파일을 Capacitor 의 webDir(www) 로 복사합니다.
 * index.html / manifest.json / sw.js / privacy.html + icons/*.png 만 대상입니다.
 *
 * 사용법: node scripts/copy-web.mjs
 */
import { mkdir, copyFile, rm, readdir } from 'node:fs/promises';
import path from 'node:path';

const root = process.cwd();
const out = path.join(root, 'www');

const FILES = ['index.html', 'manifest.json', 'sw.js', 'privacy.html'];
const DIRS = ['icons'];

async function main() {
  await rm(out, { recursive: true, force: true });
  await mkdir(out, { recursive: true });

  for (const file of FILES) {
    await copyFile(path.join(root, file), path.join(out, file));
  }

  for (const dir of DIRS) {
    const srcDir = path.join(root, dir);
    const dstDir = path.join(out, dir);
    await mkdir(dstDir, { recursive: true });
    const entries = await readdir(srcDir);
    for (const entry of entries) {
      if (!/\.(png|svg|webp|jpg)$/i.test(entry)) continue;
      await copyFile(path.join(srcDir, entry), path.join(dstDir, entry));
    }
  }

  console.log(`[copy-web] ${FILES.join(', ')} + ${DIRS.join(', ')}/ → www/`);
}

main().catch((err) => {
  console.error('[copy-web] 실패:', err);
  process.exit(1);
});
