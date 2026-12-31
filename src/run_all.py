"""분석과 보고서를 차례로 실행한다: python src/run_all.py"""
import subprocess
import sys
from pathlib import Path
for s in ('filing_audit', 'analyze', 'report'):
    subprocess.run([sys.executable, str(Path(__file__).with_name(f'{s}.py'))], check=True, stdout=subprocess.DEVNULL)
print('완료: outputs/, docs/index.html')
