#!/bin/sh
# Brings the digits: 70,000 pictures of 28 by 28 that people wrote, MNIST of Yann LeCun, Corinna Cortes and Christopher Burges. About 11 MB
set -e
cd "$(dirname "$0")"
mkdir -p mnist
for name in train-images-idx3 train-labels-idx1 t10k-images-idx3 t10k-labels-idx1; do
    if [ ! -f "mnist/$name" ]; then
        curl -fsSL "https://storage.googleapis.com/cvdf-datasets/mnist/$name-ubyte.gz" -o "mnist/$name.gz"
        gunzip "mnist/$name.gz"
    fi
done
ls -l mnist
