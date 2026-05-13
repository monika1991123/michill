import argparse
import time
from pathlib import Path

from michill_bot.envutil import load_env_file
from michill_bot.runner import run_once


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--workdir', default='.')
    parser.add_argument('--interval', type=int, default=300)
    parser.add_argument('--once', action='store_true')
    args = parser.parse_args()

    base_dir = Path(args.workdir).resolve()
    load_env_file(base_dir / '.env')
    if args.once:
        result = run_once(base_dir)
        print(result, flush=True)
        return

    while True:
        result = run_once(base_dir)
        print(result, flush=True)
        time.sleep(args.interval)


if __name__ == '__main__':
    main()
