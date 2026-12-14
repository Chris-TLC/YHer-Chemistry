"""Local, deterministic pilot launcher. Uses only the standard library until setup finishes."""
from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys
import webbrowser

ROOT = Path(__file__).resolve().parents[1]
VENV = ROOT / '.venv-demo'
PYTHON = VENV / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')
REQUIREMENTS = ROOT / 'requirements-demo.txt'
CHECK = '''
from importlib.metadata import version
from pathlib import Path
for line in Path('requirements-demo.txt').read_text(encoding='utf8').splitlines():
    line = line.partition('#')[0].strip()
    if line:
        package, expected = line.split('==')
        if version(package) != expected:
            raise SystemExit(1)
import fastapi, numpy, openai, uvicorn, yaml, dotenv
'''


def bootstrap():
    if not PYTHON.is_file():
        print('首次启动，正在创建本地环境…', flush=True)
        subprocess.run([sys.executable, '-m', 'venv', str(VENV)], check=True)
    if subprocess.run([str(PYTHON), '-c', CHECK], capture_output=True).returncode:
        print('正在安装依赖，请保持联网。完成后可以在本地答题。', flush=True)
        subprocess.run([str(PYTHON), '-m', 'pip', 'install', '--disable-pip-version-check',
                        '-r', str(REQUIREMENTS)], check=True)
        subprocess.run([str(PYTHON), '-c', CHECK], check=True)
    return subprocess.call([str(PYTHON), '-X', 'utf8', str(Path(__file__).resolve()), '--serve'])


def serve():
    import uvicorn
    sys.path.insert(0, str(ROOT))
    from apps.demo_api import app
    if not app.state.catalog.open_nodes():
        raise RuntimeError('没有可用题目，请完整解压试用包后再启动。')
    port = int(os.environ.get('YHER_DEMO_PORT', '8700'))
    url = f'http://127.0.0.1:{port}'

    class TrialServer(uvicorn.Server):
        async def startup(self, sockets=None):
            await super().startup(sockets=sockets)
            if self.started:
                print(f'在浏览器打开 {url} 。结束时回到此窗口按 Ctrl+C。', flush=True)
                if os.environ.get('YHER_OPEN_BROWSER', '1') != '0':
                    try:
                        webbrowser.open(url)
                    except (OSError, webbrowser.Error):
                        pass  # The URL printed above works without a default browser.

    server = TrialServer(uvicorn.Config(app, host='127.0.0.1', port=port, workers=1,
                                       access_log=False, log_level='warning'))
    server.run()
    return 0 if server.started else 1


if __name__ == '__main__':
    os.chdir(ROOT)
    os.environ['YHER_ENABLE_PAID_LLM'] = '0'
    os.environ['PYTHONUTF8'] = '1'
    try:
        sys.exit(serve() if sys.argv[1:] == ['--serve'] else bootstrap())
    except KeyboardInterrupt:
        pass
    except (OSError, subprocess.CalledProcessError, RuntimeError) as error:
        print(f'启动失败：{error}\n请确认已解压到可写目录，首次安装需要联网。', file=sys.stderr)
        sys.exit(1)
