#!/bin/bash
D=/mnt/c/dev/quota-law/scripts
bash $D/build.sh x86 omp & bash $D/build.sh x86 pool & wait
