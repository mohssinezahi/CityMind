"""python -m scripts.evaluate : expérience reproductible sur la démo d'origine."""
import json
from pathlib import Path

from src.data.demo import generate_demo, write_demo
from src.evaluation.comparison import run_experiment


def main():
    write_demo()
    result = run_experiment(*generate_demo(),progress=print)
    out = Path('reports')
    out.mkdir(exist_ok=True)
    for key in ['comparison','knn','alpha','groups']:
        result[key].to_csv(out/f'{key}.csv',index=False,encoding='utf-8')
    (out/'settings.json').write_text(json.dumps(result['settings'],ensure_ascii=False,indent=2),encoding='utf-8')
    print(result['comparison'].to_string(index=False))
    print(result['settings'])


if __name__ == '__main__':
    main()
