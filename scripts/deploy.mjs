// Публикация сборки в ветку gh-pages (GitHub Pages). Запуск: npm run deploy
import { execSync } from 'node:child_process';
import { resolve } from 'node:path';

const root = resolve(import.meta.dirname, '..');
const run = (cmd, cwd = root) => execSync(cmd, { cwd, stdio: 'inherit' });
const remote = execSync('git remote get-url origin', { cwd: root }).toString().trim();

run('npm run build');
const dist = resolve(root, 'dist');
run('git init -q -b gh-pages', dist);
run('git add -A', dist);
run('git -c user.name="qaqpa-deploy" -c user.email="deploy@users.noreply.github.com" commit -q -m "deploy"', dist);
run(`git push -f ${remote} gh-pages`, dist);
console.log('Опубликовано в ветку gh-pages');
