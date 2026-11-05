"""
Non-GUI equivalent of Desktop's Advanced Project Setup > "existing config" >
git repository, for the episodic template. Called by tools/new_project.ps1;
not meant to be run on its own (the .ps1 does the folder safety checks).

Uses tk-core's own setup_project command through its API form
(sgtk.get_command("setup_project").execute(...), i.e. run_noninteractive) -
the same code path the interactive `tank setup_project` and the Desktop
wizard drive. The tank.bat CLI only has the interactive form
(`setup_project [--no-storage-check] [--force]`, answers typed at prompts).

    python new_project_setup.py --core <lpg>/install/core/python
        --project <id or exact name> [--folder-name x] [--config-uri url]
        [--pipeline-root S:\\Pipeline] [--force] [--dry-run]

--dry-run: read-only. Looks up the project, PipelineConfiguration records and
storage in ShotGrid, resolves the template (clones it into the per-user
bundle cache, like the wizard does), and runs every validation the real
setup runs, without writing anything to ShotGrid or S:.
"""

import argparse
import logging
import os
import re
import sys


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--core", required=True, help="path to a tk-core python folder")
    ap.add_argument("--project", required=True, help="ShotGrid Project id or exact name")
    ap.add_argument("--folder-name", default=None)
    ap.add_argument(
        "--config-uri",
        default="https://github.com/SleepDeprivedVFX/lpg-episodic-template.git",
    )
    ap.add_argument("--pipeline-root", default="S:\\Pipeline")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--debug", action="store_true")
    args = ap.parse_args()

    sys.path.insert(0, args.core)
    import sgtk
    from tank.commands.setup_project_params import ProjectSetupParameters
    from tank import pipelineconfig_utils

    log = logging.getLogger("new_project")
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(logging.Formatter("%(levelname)-7s %(message)s"))
    log.addHandler(handler)
    log.setLevel(logging.DEBUG if args.debug else logging.INFO)

    # Authenticate with the user's saved Desktop/tank session (prompts in the
    # console only if that session has expired).
    user = sgtk.authentication.ShotgunAuthenticator().get_user()
    sgtk.set_authenticated_user(user)
    sg = user.create_sg_connection()
    log.info("Site: %s  User: %s" % (user.host, user.login))

    # Resolve the project (read-only).
    if re.match(r"^\d+$", args.project):
        projects = sg.find("Project", [["id", "is", int(args.project)]], ["name", "tank_name"])
    else:
        projects = sg.find("Project", [["name", "is", args.project]], ["name", "tank_name"])
    if len(projects) != 1:
        log.error("Expected exactly one Project matching '%s', found %d." % (args.project, len(projects)))
        return 2
    project = projects[0]
    pcs = sg.find(
        "PipelineConfiguration",
        [["project", "is", project]],
        ["code", "windows_path", "mac_path", "linux_path"],
    )
    log.info("Project: %s (id %d), tank_name=%s" % (project["name"], project["id"], project["tank_name"]))
    for pc in pcs:
        log.info("  existing PipelineConfiguration %d '%s' -> %s" % (pc["id"], pc["code"], pc["windows_path"]))

    already_set_up = bool(project["tank_name"]) or bool(pcs)
    if already_set_up and not args.force:
        log.error(
            "This project is already set up for Toolkit (tank_name and/or a "
            "PipelineConfiguration exist). Refusing. Re-run with -Force only if "
            "you mean to replace it - the real run then DELETES those "
            "PipelineConfiguration records in ShotGrid."
        )
        return 3

    # Build the same parameters object run_noninteractive builds, so the dry
    # run exercises the real validation code.
    params = ProjectSetupParameters(log, sg)
    curr_core_path = pipelineconfig_utils.get_path_to_current_core()
    core_roots = pipelineconfig_utils.resolve_all_os_paths_to_core(curr_core_path)
    params.set_associated_core_path(core_roots["linux"], core_roots["win32"], core_roots["darwin"])
    log.info("Core used for the new project: %s" % curr_core_path)

    log.info("Resolving template %s (branch master, latest commit)..." % args.config_uri)
    params.set_config_uri(args.config_uri, True)
    params.set_distribution_mode(ProjectSetupParameters.CENTRALIZED_CONFIG)
    params.set_project_id(project["id"], args.force)

    folder = args.folder_name or params.get_default_project_disk_name()
    params.set_project_disk_name(folder)
    config_path = os.path.join(args.pipeline_root, folder)

    storages = params.get_required_storages()
    for s in storages:
        log.info(
            "Storage '%s': %s -> project data at %s (exists: %s)"
            % (
                s,
                params.get_storage_path(s, "win32"),
                params.get_project_path(s, "win32"),
                os.path.exists(params.get_project_path(s, "win32")),
            )
        )
    log.info("Template: %s" % params.get_configuration_display_name())
    log.info("Config location: %s (exists: %s)" % (config_path, os.path.exists(config_path)))
    # machine-readable line for new_project.ps1
    print("NEW_PROJECT_FOLDER=%s" % folder)
    sys.stdout.flush()

    if args.dry_run:
        # validate_configuration_location is read-only (existence/permission
        # checks). Skip it when the folder exists: the .ps1 refuses that case,
        # or moves the folder aside first under -Force.
        if os.path.exists(config_path):
            log.warning("Config location already exists: %s" % config_path)
        else:
            params.validate_configuration_location("", config_path, "")
        missing = [params.get_project_path(s, "win32") for s in storages
                   if not os.path.exists(params.get_project_path(s, "win32"))]
        for m in missing:
            log.info("Would create project data folder: %s" % m)
        log.info("DRY RUN OK - nothing written to ShotGrid or disk.")
        return 0

    # Real run. Never write into an existing config folder (the core would
    # refuse anyway if it holds config/ or install/).
    if os.path.exists(config_path):
        log.error("Refusing: %s already exists." % config_path)
        return 4
    params.validate_configuration_location("", config_path, "")

    # The core requires the project data folder to exist already.
    for s in storages:
        p = params.get_project_path(s, "win32")
        if not os.path.exists(p):
            log.info("Creating project data folder %s" % p)
            os.makedirs(p)

    cmd = sgtk.get_command("setup_project")
    cmd.set_logger(log)
    cmd.execute(
        {
            "project_id": project["id"],
            "project_folder_name": folder,
            "config_uri": args.config_uri,
            "install_mode": "centralized",
            "config_path_win": config_path,
            "config_path_mac": "",
            "config_path_linux": "",
            "force": args.force,
            "check_storage_path_exists": True,
        }
    )
    log.info("SETUP DONE: %s" % config_path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
