"""以现有 Codex CLI 为模型宿主，模型自主选择 MCP 工具。"""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tomllib
from reader_tools import ROOT


def codex_command():
    override = os.environ.get('STUDYREADER_CODEX')
    if override:
        return [override]
    # Windows 下直接找原生 CLI，避免 .ps1/.cmd 的字符串转义问题。
    if os.name == 'nt':
        npm = Path(os.environ.get('APPDATA', ''))/'npm/node_modules/@openai/codex/node_modules'
        found = list(npm.glob('@openai/codex-win32-*/vendor/*/codex/codex.exe'))
        if found:
            return [str(found[0])]
    command = shutil.which('codex')
    if not command:
        raise RuntimeError('未找到 Codex CLI，请先安装并登录，或设置 STUDYREADER_CODEX')
    return [command]


def local_overrides():
    """保留现有登录及 provider，仅对本次进程覆盖不兼容的功能开关。"""
    config = Path(os.environ.get('CODEX_HOME', str(Path.home()/'.codex')))/'config.toml'
    args = []
    if config.exists():
        data = tomllib.loads(config.read_text(encoding='utf-8'))
        for key, value in data.get('features', {}).items():
            if isinstance(value, dict):
                args += ['-c', f'features.{key}=false']
        for name in data.get('mcp_servers', {}):
            args += ['-c', f'mcp_servers.{name}.enabled=false']
    return args


def run(question, run_id='latest'):
    import re
    if not re.fullmatch(r'[A-Za-z0-9_-]{1,64}', run_id):
        raise ValueError('run_id 格式无效')
    evidence = ROOT/'evidence'/run_id
    evidence.mkdir(parents=True, exist_ok=False)
    audit = evidence/'mcp.jsonl'
    cmd = codex_command()+['exec', '--json', '--ephemeral', '--skip-git-repo-check',
                           '--sandbox', 'read-only', '-C', str(ROOT)]
    cmd += local_overrides()
    # 使用 CLI 的 TOML 参数，不写入用户的全局配置。
    values = {'mcp_servers.course_reader.command': sys.executable,
              'mcp_servers.course_reader.args': [str(ROOT/'mcp_server.py'), '--audit', str(audit)],
              'mcp_servers.course_reader.enabled': True,
              'mcp_servers.course_reader.required': True,
              'mcp_servers.course_reader.tools.save_study_note.approval_mode': 'approve',
              'mcp_servers.course_reader.startup_timeout_sec': 30,
              'mcp_servers.course_reader.tool_timeout_sec': 60,
              'model_reasoning_effort': 'low'}
    for key, value in values.items():
        cmd += ['-c', key+'='+json.dumps(value, ensure_ascii=False)]
    cmd += ['-o', str(evidence/'answer.md'), '-']
    prompt = (ROOT/'prompts/system.txt').read_text(encoding='utf-8')+'\n\n用户问题：\n'+question
    (evidence/'question.txt').write_text(question, encoding='utf-8')
    metadata = {'started_at': datetime.now(timezone.utc).isoformat(), 'run_id': run_id,
                'mode': '真实模型 + MCP stdio', 'status': 'running', 'exit_code': None}
    state = evidence/'status.json'
    state.write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding='utf-8')
    env = dict(os.environ, PYTHONIOENCODING='utf-8', PYTHONUTF8='1')
    with (evidence/'events.jsonl').open('w', encoding='utf-8') as events, (evidence/'stderr.log').open('w', encoding='utf-8') as errors:
        try:
            completed = subprocess.run(cmd, input=prompt, text=True, encoding='utf-8',
                                       stdout=events, stderr=errors, env=env, timeout=480)
            code = completed.returncode
        except subprocess.TimeoutExpired:
            code = 124
        except (OSError, ValueError) as exc:
            errors.write(str(exc)+'\n')
            code = 1
    calls = []
    if audit.exists():
        calls = [json.loads(line) for line in audit.read_text(encoding='utf-8').splitlines()
                 if json.loads(line)['request']['method'] == 'tools/call']
    call_errors = sum(bool(c['response']['result'].get('isError')) for c in calls)
    note_saved = any(c['request']['params']['name'] == 'save_study_note'
                     and not c['response']['result'].get('isError') for c in calls)
    metadata.update(status='completed' if code == 0 and calls else 'failed', exit_code=code,
                    completed_at=datetime.now(timezone.utc).isoformat(), tool_calls=len(calls),
                    tool_errors=call_errors, note_saved=note_saved)
    if not calls:
        metadata['error'] = '未记录到 MCP 工具调用，不能作为 Agent 成功运行的证据'
    state.write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding='utf-8')
    return metadata


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    parser = argparse.ArgumentParser()
    parser.add_argument('question', nargs='?')
    parser.add_argument('--run-id', default=datetime.now().strftime('run-%Y%m%d-%H%M%S'))
    args = parser.parse_args()
    q = args.question or (ROOT/'prompts/demo.txt').read_text(encoding='utf-8')
    result = run(q, args.run_id)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    sys.exit(0 if result['status'] == 'completed' else 1)
