"""Folder Agent 2022"""

__version__ = "0.1"
__author__ = "Felix David, Tim Davies, Huang Hing Pang"

import argparse
from subprocess import Popen


from py_misc.config import config, ErrorRecordPath, initConfig
from py_misc.logging_utils import initialise_log, logging

from glob import glob
from datetime import timedelta, datetime
from copy import deepcopy
import time, re, os
from pathlib import Path
import shutil
import pandas as pd
import subprocess

logging.getLogger().setLevel(logging.DEBUG)


def parseArg() -> bool:
    parser = argparse.ArgumentParser(
        prog="Folder Agent 2022",
        description="A python script that monitor the folder paths and call batch script when those folder path is not empty.",
    )
    parser.add_argument(
        "-p",
        "--overwriteConfig",
        default="config\\work.yaml",
        type=str,
        help="path to yaml configuration file overwriting the default setting.\n default setting [in config\\work.yaml] would be used in case this config file not found.",
    )
    args = parser.parse_args()

    # update config
    # logging.info(f"CONFIG||{args.overwriteConfig}")
    print(f"CONFIG||{args.overwriteConfig}")
    # initConfig(overwriteConfig=args.overwriteConfig)
    if not initConfig(**(args.__dict__)):
        # logging.error(f"INIT CONFIG FAIL")
        print(f"INIT CONFIG FAIL")
        return False

    # Initialise the logging.
    log_folder = None
    if "Logs" in config.keys() and "log_path" in config["Logs"].keys():
        log_folder = config["Logs"]["log_path"]
    initialise_log(log_folder, "Folder Agent 2022")

    logging.info(f"VERSION||{__version__}")
    return True


def get_files_modification_time(folder: Path) -> pd.DataFrame:
    # pros: can retrieve owner name reliably
    # cons: modified time only to minutes
    # cons: no progress bar, zero-sum result
    # cons: time do not agree with python os.get may because of UK summer-winter time issue
    # cons: variation in cmd dir.exe return, some with "am/pm"
    _p = subprocess.run(
        [
            "dir",  #
            "/A:-D",  # No subfolder
            "/-C",  # disable display of separator
            "/T:W",  # Last Written as timefield
            "/Q",  # Display the owner of the file,
            folder,
        ],
        shell=True,
        capture_output=True,
    )
    _col_list: list[str] = [
        "os_mod_date",
        "os_mod_time",
        "size_in_bytes",
        "owner",
        "file_name_with_ext",
    ]
    file_list = [
        _l.split(maxsplit=4)
        for _l in _p.stdout.decode("cp1252").splitlines()
        if (
            len(_l) >= 2  # pre condition
            and _l[2] == "/"  # match date format
            and _l[-1] != "."  # no "." or ".."
        )
    ]
    # temp fix for no space between owner and file_name
    if folder.is_file() and len(file_list) == 1 and len(file_list[0]) == 4:
        file_list[0].append(folder.name)
        file_list[0][3] = file_list[0][3].replace(folder.name, "")

    _df_files = pd.DataFrame(file_list, columns=_col_list)
    return _df_files


def main():
    # report if any folder not exist
    # skip if any folder not expected
    # report if any script not exist
    seconds_monitor_every_interval = timedelta(
        **config["Interval"]["Monitor every"]
    ).seconds
    glob_folder_pat: dict[str, str] = deepcopy(config["MonitorList"]["glob_kwargs"])
    re_folder_pat: dict[str, str] = deepcopy(config["MonitorList"]["re_kwargs"])
    logging.info("Folder Agent 2022 Testing Start")
    # Testing
    folder_list = glob(**glob_folder_pat)
    folder_exist = [
        re.sub(**(re_folder_pat | {"string": _p_f})) for _p_f in folder_list
    ]
    RunProgram_dict_key_to_del = []
    RunProgram_dict = deepcopy(config["MonitorList"]["RunProgram"])
    for _f in RunProgram_dict.keys():
        if _f not in folder_exist:
            logging.info(f"monitored folder '{_f}' not exists")
            RunProgram_dict_key_to_del.append(_f)
            # continue
        # if not os.path.exists(RunProgram_dict[_f]):
        #     logging.info(f"batch script for '{_f}' not exists, skip!")
    for _f in RunProgram_dict_key_to_del:
        del RunProgram_dict[_f]
    logging.info("Folder Agent 2022 Running Start")
    pathname_to_scan = glob_folder_pat["pathname"]
    if "*" != pathname_to_scan[-1]:
        pathname_to_scan = os.path.join(pathname_to_scan, "*")
        glob_folder_pat.update({"pathname": pathname_to_scan})

    process_folder_dict: dict[str, dict[str, str]] = {}
    while True:
        # check process status and drop finished Processes
        _list_process_to_remove: list = []
        for _batch_name, _process_dict in process_folder_dict.items():
            if _process_dict["process"].poll() != None:
                # subprocess finishes
                _list_process_to_remove.append(_batch_name)
                logging.info(f"Batch for {_batch_name} is done, delete it")
                # handle inputs that trigger the batch
                _p_b = Path(ErrorRecordPath(_batch_name)) / datetime.now().strftime(
                    "%Y%m%d_%H%M%S_backup"
                )
                for _f in _process_dict["files"]:
                    __f = Path(_f)
                    if __f.exists():
                        _p_b.mkdir(parents=True, exist_ok=True)
                        logging.info(
                            f"{_batch_name} [{__f.stem}] still exist, backup to {_p_b}"
                        )
                        logging.info(f"{_batch_name} [{__f.stem}] backup now")
                        shutil.move(_f, _p_b)
                        logging.info(f"{_batch_name} [{__f.stem}] backup done")
        for _batch_proc_to_del in _list_process_to_remove:
            del process_folder_dict[_batch_proc_to_del]

        # scan folders
        file_list = glob(**glob_folder_pat)
        folder_with_new_file: dict[str, list[str]] = {}
        for _p_f in file_list:
            ProgramKey = re.sub(**(re_folder_pat | {"string": _p_f}))
            if ProgramKey not in RunProgram_dict.keys():
                # logging.info(f"{ProgramKey} is not expected, skip")
                continue
            if ProgramKey not in folder_with_new_file:
                folder_with_new_file[ProgramKey] = list()
            if _p_f not in folder_with_new_file[ProgramKey]:
                folder_with_new_file[ProgramKey].append(_p_f)
        # extract folder keys work
        # report if key is not expected
        # if files exist and subprocess of that key folder is not finished, do nothing
        # if files exist and subprocess of that key folder is finished, start a subprocess calling the batch script
        # if files do not exist, do nothing
        try:
            logging.info(f"There are {len(folder_with_new_file)} batches")
        except:
            logging.exception("Writing log failed, break the loop.")
            break
        for _batch, _folder_list in folder_with_new_file.items():
            if _batch not in process_folder_dict.keys():
                logging.info(f"batch {_batch} has {len(_folder_list)} inputs")
                # process_folder_dict[_batch] = Popen(**RunProgram_dict[_batch])
                # handle inputs that trigger the batch
                _p_b = Path(ErrorRecordPath(_batch)) / datetime.now().strftime(
                    "%Y%m%d_%H%M%S_input"
                )
                _p_b.mkdir(parents=True, exist_ok=True)
                for _f in _folder_list:
                    __f = Path(_f)
                    _df__f = get_files_modification_time(__f)
                    if len(_df__f):
                        for _attr, _value in _df__f.T[0].items():
                            logging.info(f"{_batch} [{__f.stem}] {_attr}: {_value}")
                    if __f.exists():
                        _done: bool = False
                        _num_attempts: int = 3
                        while (not _done) and (_num_attempts > 0):
                            try:
                                logging.info(
                                    f"{_batch} [{__f.stem}] backup Input to {_p_b}"
                                )
                                logging.info(f"{_batch} [{__f.stem}] backup now")
                                if __f.is_dir():
                                    shutil.copytree(_f, _p_b / __f.name)
                                else:
                                    shutil.copyfile(_f, _p_b / __f.name)
                                _done = True
                                break
                            except:
                                logging.exception(
                                    f"{_batch} [{__f.stem}] backup failed [{_num_attempts} trial left]"
                                )
                                _num_attempts -= 1
                                time.sleep(5)
                        logging.info(f"{_batch} [{__f.stem}] backup done")
                process_folder_dict[_batch] = {
                    "process": Popen(**RunProgram_dict[_batch]),
                    "files": deepcopy(_folder_list),
                }
                logging.info(f"Batch for {_batch} is start")
        # sleep
        time.sleep(seconds_monitor_every_interval)


if __name__ == "__main__":
    if parseArg():
        main()
