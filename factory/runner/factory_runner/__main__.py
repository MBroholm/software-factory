"""Factory container CLI. No host execution backend."""
import argparse
import os
from .runtime import main as run


def main():
    os.umask(0o077)
    parser=argparse.ArgumentParser()
    parser.add_argument('command', choices=['health','preflight','serve','pause','drain','inspect','resume'])
    parser.add_argument('--config',required=True)
    parser.add_argument('--deployment-proof')
    parser.add_argument('--owner-record')
    return run(parser.parse_args())


if __name__=='__main__':raise SystemExit(main())
