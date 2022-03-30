# Folder Agent 2022

a python script that monitor the folder paths and call batch script when those folder path is not empty.

## Update

20220330: create the repo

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

## Flowchart
```mermaid
    flowchart TD;
        subgraph abc;
        end;
```

## Remarks

1. Configuration is read offline in the beginning, please restart the app after config update
2. When system start, system will test once before actual running.
