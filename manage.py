#/*
# ** Written by Givi **
#
# COPYRIGHT NOTICE & PERMISSION NOTICE
# Copyright (c) 2026 [ Givi / https://github.com/Givi-21 ]
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY.
# 
#*/


#!/usr/bin/python3
import subprocess
import shutil
import time
import argparse
import inspect
import platform
import sys
import json
from functools import wraps

try:
    import psutil
except ModuleNotFoundError:
    print("One external library is needed to be intaslled.\nRun -> pip install psutil")
    sys.exit(1)

def get_version():
    print("version 1.5")
    return


COMMON_ERRORS = {
    FileNotFoundError:      "Container executable was not found.",
    PermissionError:        "Permission denied when running the command.",
    IndexError:             "Missing expected command output or list item.",
    KeyError:               "Container name was not found in configuration.",
    TypeError:              "Excpected an existing target container argument.",
    json.JSONDecodeError:   "Failed to decode JSON output from the daemon.",
}

def handle_errors(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        inner_code_errors = [IndexError, TypeError, json.JSONDecodeError, Exception]
        try:
            return func(*args, **kwargs)

        except tuple(COMMON_ERRORS.keys()) as e:
            friendly_msg = COMMON_ERRORS[type(e)]
            print(f"[ERROR] {friendly_msg} ({e})")
            return False

        except Exception as e:
            print(f"[CRITICAL] Unexpected error: {e}")
            return False

        except AttributeError as e:
            print(f"[CRITICAL] Unexpected error: {e}")
            return False

    return wrapper


def is_process_running(process):
    for proc in psutil.process_iter(["name"]):
        try:
            if process.lower() in proc.info["name"].lower():
                return True

        except(psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess) as err:
            print(f"[SYSTEM ERROR] {err}")
            return False

    return False


@handle_errors
def get_container_metadata(exec_path, cont_name):
    cont_info = subprocess.run([exec_path, "inspect", cont_name], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

    if cont_info.returncode == 0:
        data = json.loads(cont_info.stdout)
        return data[0] if data else None

    else:
        print(f"[ERROR] {cont_info.stderr.strip()}")
        return False


@handle_errors
def run_all_containers(containers, exec_path):
    for cont_name, path in containers.items():
        running_container = subprocess.run([exec_path, "compose", "-f", path, "up", "-d"],
            capture_output=True
        )

        if running_container.returncode == 0:
            print(f"[INFO] Container '{cont_name}' started successufully.")
            return True

        else:
            print(f"[ERROR] Failed to start '{cont_name}: {running_container.stderr.strip()}'")
            return False


@handle_errors
def run_container(args, exec_path, containers):
    path = containers[args.container]
    metadata = get_container_metadata(exec_path, args.container)

    running_container = subprocess.run([exec_path, "compose", "-f", path, "up", "-d"],
        capture_output=True, text=True
    )

    if running_container.returncode == 0:
        print(f"[INFO] Container '{args.container}' started successufully.")
        return True

    else:
        print(f"[ERROR] Failed to start '{args.container}: {running_container.stderr.strip()}'")
        return False


# Function for displaying essential information about a container
@handle_errors
def essentials(exec_path, args):
    info = {}
    metadata = get_container_metadata(exec_path, args.container)

    if metadata is not None:
        for data, key in metadata.items():
            info[data] = key
    else:
        print("No container to get information from.")
        return

    print(f"-----{args.container.upper()} INFO-----\n")
    print("State: ")
    for state, state_val in info.get("State").items():
        print(f"   |__{state}: {state_val}")

    print() 

    print("Platform: ")
    for k, v in info.get("ImageManifestDescriptor").get("platform").items():
        print(f"   |__{k}: {v}")

    print() 

    print("Network: ")
    for net_var, net_val in info.get("NetworkSettings").get("Networks").items():
        for k, v in dict(net_val).items():
            print(f"   |__{k}: {v}")

    print()

    print("Mounts: ")
    for mount in info.get("HostConfig").get("Binds"):
        print(f"   |__{mount}")

    print()

    return


def check_status(args, exec_path, containers):
    if args.container not in containers or args.container is None:
        print(f"[ERROR] Specify an existing composed container.")
        return False
    
    metadata = get_container_metadata(exec_path, args.container)

    if metadata is None:
        print(f"[ERROR] Container '{args.container}' could not be inspected by engine.")
        return False

    is_running = metadata.get("State", {}).get("Running", False)

    if is_running and args.container in containers:
        print(f"[INFO] Container '{args.container}' is running.")
        return True
    else:
        print(f"[INFO] Container '{args.container}' is inactive.")
        return


@handle_errors
def stop_container(args, exec_path, containers):
    if args.container in containers:
        stopped_container = subprocess.run([exec_path, "stop", args.container],
            capture_output=True
        )

        if stopped_container.returncode == 0:
            print(f"[INFO] Container '{args.container}' has stopped.")
            return True

        else:
            print(f"[ERROR] {stopped_container.stderr}")
            return False
    else:
        print(f"No existing container {args.container}.")
        return False


@handle_errors
def stop_all_containers(args, exec_path, containers):
    for cont_name, _ in containers.items():
        stopped_container = subprocess.run([exec_path, "stop", cont_name],
            capture_output=True
        )

        if stopped_container.returncode == 0:
            print(f"[INFO] Container '{cont_name}' has stopped.")
            return True

        else:
            print(f"[ERROR] {stopped_container.stderr}")
            return False
    else:
        print(f"No existing container {args.container}")
        return False


@handle_errors
def remove_container(args, exec_path, containers):
    metadata = get_container_metadata(exec_path, args.container)
    if metadata is None:
        print(f"[ERROR] Container {args.container} doesn't exist.'")

    #status_result = "".join(container_status.stdout.splitlines()).replace("'", '')
    is_running = metadata.get("State").get("Running", False)
    if is_running:
        subprocess.run([exec_path, "stop", args.container], capture_output=True)
        #stop_container(args, exec_path, containers)

    print("[INFO] Removing the container...")
    removed_container = subprocess.run([exec_path, "rm", args.container], capture_output=True)

    if removed_container.returncode == 0:
        print(f"[INFO] Container {args.container} has been removed.")
        return True

    else:
        error_msg = removed_container.stderr().decode().strip()
        print(f"[ERROR] Error has occured: {error_msg}")
        return False


@handle_errors
def remove_all_containers(exec_path, containers):
    for cont_name, path in containers.items():
        metadata = get_container_metadata(exec_path, cont_name)

        is_running = metadata.get("State").get("Running", False)
        if is_running:
            subprocess.run([exec_path, "stop", cont_name], capture_output=True)

            removed_container = subprocess.run([exec_path, "rm", cont_name],
                capture_output=True
            )

            if removed_container.returncode == 0:
                print(f"[INFO] Container '{cont_name}' has been removed.")
                return True

            else:
                print(f"[ERROR] Failed to remove '{cont_name}: {removed_container.stderr.strip()}'")
                return False
        return

@handle_errors
def list_containers(args, exec_path, containers):
    for cont_name, path in containers.items():
        metadata = get_container_metadata(exec_path, cont_name)

        is_running = metadata.get("State", {}).get("Running", False)

        if args.command == "list" and args.list_active == "all":
            print(f"\n{cont_name}\n    |__Running: {is_running}\n    |__{path}\n")
        else:
            if is_running:
                print(f"\n{cont_name}\n    |__Running: {is_running}\n    |__{path}\n")

    return


# If you compose a docker file using WSL, docker saves path to the compose file
# in WSL path format(e.g. C:\ -> /mnt/c). This function manually converts WSL path format
# to standard Windows path.
def wsl_to_windows(path):
    if path.startswith("/mnt/"):
        drive = path[5].upper()

        remaining_path = path[7:].replace('/', "\\")
        return f"{drive}:\\{remaining_path}"

    return path


# "Containers" must be a dictionary.
@handle_errors
def get_container_info():
    get_ids = subprocess.run(["docker", "ps", "-q", "-a"], text=True, capture_output=True)
    if get_ids.stdout is None:
        print("[ERROR] There are no containers to get IDs from.")
        return False

    container_ids = get_ids.stdout.split()

    # Getting container names by ids.
    cont_names = []
    for cid in container_ids:
        if cid is not None:
            info = subprocess.run(["docker", "inspect", "--format", "'{{.Name}}'", cid],
                text=True, capture_output=True
            )
            if info.returncode == 0:
                cont_names.append(info.stdout.strip().replace("'", "").lstrip("/"))
            else:
                print(f"[SYSTEM ERROR] {info.stderr}")
                return False

    # Getting compose file paths by container names.
    containers = {}
    for name in cont_names:
        if name is not None:
            info = subprocess.run(
                ["docker", "inspect", "--format", "'{{index .Config.Labels \"com.docker.compose.project.config_files\"}}'", name],
                text=True,
                capture_output=True
            )
            formated_compose_paths = info.stdout.strip().replace("'", "").split()

            if info.returncode == 0 and formated_compose_paths is not None:
                for path in formated_compose_paths:
                    formated_path = wsl_to_windows(path)
                    containers[name] = formated_path
            else:
                print(f"[SYSTEM ERROR] {info.stdout}")
                return False

    return containers


@handle_errors
def run_base_process(containers, cli_exec_path, desktop_exec_path):
    start_time = time.time()
    max_time = 30

    while time.time() - start_time < 30:
        process = subprocess.Popen([desktop_exec_path], stderr=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
        process_status = process.poll()

        if process_status is not None:
            print("[ERROR] Failed to start docker...")
            break

        result = subprocess.run([cli_exec_path, "info"], stderr=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
        if result.returncode == 0:
            print("[INFO] Docker is ready to work!")
            break

        # Wait a bit just in case before checking again
        time.sleep(0.5)


def main(args):
    cli_exec_path = shutil.which("docker")

    # Default docker-desktop paths.
    system_desktop_exec_paths = {
        "Linux": "/opt/docker-desktop/bin/com.docker.backend",
        "Darwin": "/Applications/Docker.app",
        "Windows": "C:\\Users\\user\\AppData\\Local\\Programs\\DockerDesktop\\Docker Desktop.exe"
    }

    system = platform.system()
    desktop_exec_path = system_desktop_exec_paths[system]

    #meta = get_container_metadata(cli_exec_path, "web_server")
    #print(meta.get("State").get("Running"))

    containers = get_container_info()

    # All arguments needed for functions.
    available_args = {
        "args": args,
        "exec_path": cli_exec_path,
        "containers": containers,
        "desktop_exec_path": desktop_exec_path,
    }

    # Each subcommand releated to it's corresponding funciton
    functions = {
        "status":    check_status,
        "start_all": run_all_containers,
        "start":     run_container,
        "list":      list_containers,
        "stop":      stop_container,
        "stop_all":  stop_all_containers,
        "rm":        remove_container,
        "rm_all":    remove_all_containers,
        "info":      essentials,
        "version":   get_version
    }

    # Docker-desktop process: com.docker.backend
    running = is_process_running(system_desktop_exec_paths[system])

    # If no arguments were provided, run docker-desktop by default.
    if args.command is None and not running:
        run_base_process(containers, cli_exec_path, desktop_exec_path)

    else:
        # Dynamically identify which function runs and which arguemnts will be used for that function.
        func_pointer = functions[args.command] # Getting pointer to the function.
        func_signature = inspect.signature(func_pointer) # Getting parameters of the function.
    
        kwargs = {}
        for params in func_signature.parameters:
            if params in available_args:
                kwargs[params] = available_args[params]

        # Unpacking parameters for the chosen function
        result = func_pointer(**kwargs)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Custom script for managing all docker containers.",
        epilog="The script runs docker by default if no subcommand was given.",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )

    # Main parser
    #parser.add_argument("container", nargs="?", default=None, type=str, help="Name of a container.")
    subparsers = parser.add_subparsers(dest="command", required=False) # 'command' is a placeholder of a user's subcommand.

    base_argument = argparse.ArgumentParser(add_help=False)
    base_argument.add_argument(
        "container",
        nargs="?",
        default=None,
        help="Target container."
    )

    # All subcommands.
    show_version = subparsers.add_parser("version", help="Get current version of the program.")
    show_version.set_defaults(func=get_version)

    # --START ALL--
    start_all_objects = subparsers.add_parser("start_all", help="Run all containers sequentially.")
    start_all_objects.set_defaults(func=run_all_containers)

    # --LIST--
    list_objects = subparsers.add_parser("list", help="List all available containers.")
    list_objects_subparser = list_objects.add_subparsers(dest="list_active", required=False)

    list_parser = list_objects_subparser.add_parser("all", help="List only active containers.")
    list_parser.set_defaults(func=list_containers)

    # --STOP--
    stop_object = subparsers.add_parser("stop", parents=[base_argument], help="Stop a container.")
    stop_object.set_defaults(func=stop_container)

    # --REMOVE--
    remove_object = subparsers.add_parser("rm", parents=[base_argument], help="Remove a container.")
    remove_object.set_defaults(func=remove_container)

    remove_all_objects = subparsers.add_parser("rm_all", help="Remove all containers.")
    remove_all_objects.set_defaults(func=remove_all_containers)

    # --STOP ALL--
    stop_all_objects = subparsers.add_parser("stop_all", help="Stop all containers.")
    stop_all_objects.set_defaults(func=stop_all_containers)

    # --START--
    start_single_object = subparsers.add_parser("start", parents=[base_argument], help="Start a container.")
    status = subparsers.add_parser("status", parents=[base_argument], help="Check the status of a container.")

    # --INFO--
    info = subparsers.add_parser("info", parents=[base_argument], help="Display essential information about a container, including [State, Network, Platform, Mounts]")
    info.set_defaults(func=essentials)

    args = parser.parse_args()
    main(args)
