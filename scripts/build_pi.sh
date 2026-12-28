#!/bin/bash
D=/mnt/c/dev/quota-law/scripts
bash $D/build.sh aarch64 omp & bash $D/build.sh aarch64 pool & wait
