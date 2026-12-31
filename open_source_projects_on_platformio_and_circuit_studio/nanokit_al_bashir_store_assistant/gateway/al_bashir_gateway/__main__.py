# © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
# SPDX-License-Identifier: AGPL-3.0-only
"""Command line of the gateway.

  python -m al_bashir_gateway demo                 try it with the demonstration list, in a folder that is deleted at the end
  python -m al_bashir_gateway owner set-password   set the owner's password at this keyboard
  python -m al_bashir_gateway import FILE          put a stock file in place (asks before writing)
  python -m al_bashir_gateway serve [--lan]        run the gateway for the shop
"""
from __future__ import annotations

import argparse
import getpass
import secrets
import shutil
import signal
import sys
import tempfile
import threading
from pathlib import Path

from .auth import OwnerAuth
from .catalog import Catalog
from .config import Config, load_config
from .dialogue import Dialogue, Resources
from .importer import Importer, StockFileError, read_stock_file
from .robot_link import RobotLink
from .server import Gateway, make_server
from .watch import RobotWatch


def build(config: Config, iterations: int | None = None) -> Gateway:
    config.data_dir.mkdir(parents=True, exist_ok=True)
    resources = Resources(config.resources)
    catalog = Catalog(config.database, notices=resources.owner_notices)
    auth = OwnerAuth(config.owner_record) if iterations is None else OwnerAuth(config.owner_record, iterations=iterations)
    voice = None
    if config.voice_ready:
        from .providers.openai_voice import OpenAIVoice
        voice = OpenAIVoice(config.openai_api_key, config.openai_stt_model, config.openai_tts_model, config.openai_tts_voice)
    gateway = Gateway(config, catalog, auth, Dialogue(catalog, resources, config.stale_after_days), Importer(catalog), RobotLink(config.robot_url, config.device_token), voice)
    gateway.watch = RobotWatch(catalog, resources, gateway.dialogue, gateway.robot)
    return gateway


def _stop(*_):
    raise KeyboardInterrupt


def _serve(gateway: Gateway, host: str) -> None:
    server = make_server(gateway, host=host)
    signal.signal(signal.SIGTERM, _stop)      # a stop request from the system ends the gateway as Ctrl+C does
    address = f"http://{'127.0.0.1' if host in ('127.0.0.1', '0.0.0.0') else host}:{gateway.config.port}/"
    print(f"Al-Bashir gateway is running. Open {address} on this computer. Stop it with Ctrl+C.")
    print(f"Shop data folder: {gateway.config.data_dir}")
    print("Voice: " + ("on (each recording is paid by the owner of the key)" if gateway.voice else "off (answers in writing, no key needed)"))
    print("Robot: " + ("cues are sent to " + gateway.config.robot_url if gateway.robot.configured else "no robot address set, nothing is sent to a robot"))
    if host != "127.0.0.1":
        print("WARNING: --lan lets every device on this network ask questions. The network is not encrypted. The owner's pages still work on this computer only.")
    stop = threading.Event()
    if gateway.robot.configured:      # stay in touch with the robot; without an address there is nothing to watch
        threading.Thread(target=gateway.watch.run, args=(stop,), daemon=True).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        stop.set()
        server.server_close()
        gateway.catalog.close()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="al_bashir_gateway", description="Local gateway of the Al-Bashir store assistant robot.")
    commands = parser.add_subparsers(dest="command", required=True)
    serve = commands.add_parser("serve", help="run the gateway")
    serve.add_argument("--lan", action="store_true", help="also answer other devices on the local network (public questions only)")
    commands.add_parser("demo", help="run with the demonstration list in a temporary folder")
    owner = commands.add_parser("owner", help="owner settings")
    owner.add_argument("action", choices=["set-password"])
    load = commands.add_parser("import", help="put a stock file (CSV or XLSX) in place")
    load.add_argument("file")
    load.add_argument("--yes", action="store_true", help="do not ask before writing")
    args = parser.parse_args(argv)

    if args.command == "demo":
        folder = Path(tempfile.mkdtemp(prefix="al_bashir_demo_"))
        try:
            config = load_config({"AL_BASHIR_DATA_DIR": str(folder)})    # nothing from the real settings: no key, no robot
            gateway = build(config)
            demo = config.resources / "reviewed" / "demo_catalog.csv"
            gateway.catalog.replace_all(read_stock_file(demo.name, demo.read_bytes()), reason="demonstration")
            password = secrets.token_urlsafe(9)
            gateway.auth.set_password(password)
            print("Demonstration: invented products, no key, no robot. Everything is deleted when you stop it.")
            print(f"Owner password for this demonstration only: {password}")
            _serve(gateway, "127.0.0.1")
        finally:
            shutil.rmtree(folder, ignore_errors=True)
        return 0

    config = load_config()
    if args.command == "owner":
        first, second = getpass.getpass("New owner password: "), getpass.getpass("Again: ")
        if first != second:
            print("The two entries differ. Nothing was changed.", file=sys.stderr)
            return 1
        config.data_dir.mkdir(parents=True, exist_ok=True)
        try:
            OwnerAuth(config.owner_record).set_password(first)
        except ValueError as error:
            print(f"Not changed: {error}.", file=sys.stderr)
            return 1
        print("The owner's password was set. Only its salted hash is stored, in " + str(config.owner_record))
        return 0
    gateway = build(config)
    if args.command == "import":
        path = Path(args.file)
        try:
            preview = gateway.importer.preview(path.name, path.read_bytes())
        except (OSError, StockFileError) as error:
            print(f"The file was not accepted: {error}. Nothing was changed.", file=sys.stderr)
            return 1
        print(f"{preview['products']} product(s): {len(preview['added'])} new, {len(preview['changed'])} changed, {len(preview['removed'])} removed, {preview['unchanged']} unchanged.")
        if preview["identical"]:
            print("This is the list that is already in place. Nothing to do.")
            return 0
        if not args.yes and input("Replace the shop's list with this file? Type yes: ").strip().lower() != "yes":
            print("Nothing was changed.")
            return 0
        gateway.importer.commit(preview["import_id"])
        print("The list was replaced. The list before it is kept for one step back.")
        return 0
    if not gateway.auth.has_password():
        print("No owner password yet: the owner's pages stay closed. Set one with: python -m al_bashir_gateway owner set-password")
    _serve(gateway, "0.0.0.0" if args.lan else config.host)
    return 0


if __name__ == "__main__":
    sys.exit(main())
