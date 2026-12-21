#!/usr/bin/env python3
"""Separater Einstiegspunkt zur konservativen Codex-Datenbankwiederherstellung."""

import argparse
import os
from pathlib import Path
import sys

from codex_recovery_guard import discover_tools
from codex_recovery_io import RecoveryError, maintenance_lock, read_json
from codex_recovery_operations import apply, prepare, rollback


class GermanParser(argparse.ArgumentParser):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, add_help=False, **kwargs)
        self._optionals.title = 'Optionen'
        self._positionals.title = 'Argumente'
        self.add_argument('-h', '--help', action='help', help='Diese Hilfe anzeigen und beenden')

    def format_help(self):
        return super().format_help().replace('usage: ', 'Aufruf: ', 1)

    def format_usage(self):
        return super().format_usage().replace('usage: ', 'Aufruf: ', 1)

    def error(self, message):
        self.print_usage(sys.stderr)
        self.exit(1, 'Fehler: Ungültiger Aufruf; Optionen mit --help prüfen.\n')


def arguments(argv):
    parser = GermanParser(description='Codex-Datenbanken separat sichern und wiederherstellen.')
    default = os.environ.get('CODEX_HOME') or str(Path.home() / '.codex')
    parser.add_argument('--codex-home', type=Path, default=Path(default),
                        help='Codex-Datenverzeichnis; Standard: CODEX_HOME oder ~/.codex')
    commands = parser.add_subparsers(dest='command', required=True, title='Befehle')
    commands.add_parser('prepare', help='Zugriffe prüfen, sichern und Reparaturen an Kopien versuchen')
    for name, description in (('apply', 'Freigegebene Kandidaten ausdrücklich übernehmen'),
                              ('rollback', 'Begonnenen Austausch aus der Sicherung zurücknehmen')):
        command = commands.add_parser(name, help=description)
        command.add_argument('--run-dir', type=Path, required=True, help='Ablage aus prepare')
    return parser.parse_args(argv)


def main(argv=None):
    args = arguments(argv)
    if os.getuid() == 0:
        print('Ohne sudo als Operator ausführen.', file=sys.stderr)
        return 1
    os.umask(0o077)
    home = args.codex_home.expanduser()
    if home.is_symlink():
        print('Codex-Verzeichnis darf keine Verknüpfung sein.', file=sys.stderr)
        return 1
    home = home.resolve()
    backup_root = Path.home() / '.local/share/docker-agents-backups'
    try:
        tools = discover_tools()
        with maintenance_lock(backup_root, home):
            if args.command == 'prepare':
                run = prepare(home, backup_root, tools)
                report = read_json(run / 'report.json')
                print('Vorbereitung abgeschlossen. Originale unverändert.')
                print('Ablage: ' + str(run))
                print('Bericht: ' + str(run / 'report.json'))
                labels = {'unchanged': 'gesund, bleibt unverändert',
                          'repaired': 'Reparatur zur Übernahme freigegeben',
                          'blocked': 'Übernahme gesperrt; Vollständigkeit nicht nachgewiesen'}
                for name, result in report['databases'].items():
                    print(name + ': ' + labels[result['status']])
                return 0 if report['status'] == 'ready' else 2
            run = args.run_dir.expanduser()
            if args.command == 'apply':
                apply(home, run, tools)
                print('Übernahme abgeschlossen. Sicherung bleibt erhalten.')
            else:
                rollback(home, run, tools)
                print('Rücknahme abgeschlossen. Gesicherter Ausgangszustand wiederhergestellt.')
        return 0
    except RecoveryError as error:
        print('Abgebrochen: ' + str(error), file=sys.stderr)
    except KeyboardInterrupt:
        print('Unterbrochen. Nach begonnenem Austausch vor dem Codex-Start rollback ausführen.',
              file=sys.stderr)
        return 130
    except Exception:
        # Werkzeugfehler, SQL oder beschädigtes JSON können Gesprächsinhalte enthalten.
        print('Abgebrochen: Dateien, Werkzeuge oder Ablaufdaten konnten nicht sicher verarbeitet werden.',
              file=sys.stderr)
    if args.command in ('apply', 'rollback'):
        print('Nach begonnenem Austausch vor dem Codex-Start rollback ausführen.', file=sys.stderr)
    return 1


if __name__ == '__main__':
    sys.exit(main())
