# Folder Agent 2022

a python script that monitor the folder paths and call batch script when those folder path is not empty.

## Flowchart

```mermaid
    flowchart TD;
        e[entry] --> afif;
        w[wait] --> afif{any file in folder?};
        afif -- no --> w;
        afif -- yes --> ibr{is subprocess running?};
        rtbis --> buifif[back up input folder if fail];
        buifif --> w;
        ibr -- yes --> w;
        subgraph batch;
        ibr -- no --> rtbis[run the batch in a subprocess];
        end;
```

## Update

* 20250613: robust backup the inputs
* 20250217: temp fix for no space between owner and file_name
* 20241209: bugfix maxsplit=4
* 20241205: if cannot write log to odrive, break the while loop
* 20241203: add get_files_modification_time
* 20240130: copydir if the target is a folder
* 20240125: copyfile syntax, bugfix local var referenced before assignment
* 20240124: backup input, decouple the processes and the inputs, issue found when process start after backup, try fixing
* 20230825: backup folders for those remain after batch calls
* 20230727: update config for RunProgram kwargs
* 20230724: make RunProgram kwargs
* 20220331: bugfix: sobprocess.poll() == Null means it is running
* 20220330: show a found file for each batch
* 20220330: add a flowchart
* 20220330: create the repo

## Installation

```
git submodule init
git submodule update
conda env create -f environment.yml
```

## Run

```
conda activate Folder-Agent-2022
cd Folder-Agent-2022\
python main.py
```

## Remarks

1. Configuration is read offline in the beginning, please restart the app after config update
2. When system start, system will test once before actual running.
