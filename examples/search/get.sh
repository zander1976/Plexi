#!/bin/sh
# Gets the model for examples/search: all-MiniLM-L6-v2 of sentence-transformers, 22.7 million numbers in F32, 91 MB. Apache 2.0, and not part of Plexi.
# If it is on this computer already, because another program got it from Hugging Face, then this only points at it. The other one stays where it is.
set -e
here=$(cd "$(dirname "$0")" && pwd)
name=sentence-transformers/all-MiniLM-L6-v2
if [ -e "$here/model/model.safetensors" ] && [ -e "$here/model/vocab.txt" ]; then
    echo "it is there already"
    exit 0
fi
[ -L "$here/model" ] && rm "$here/model"         # a link to nowhere
for old in "${HF_HOME:-$HOME/.cache/huggingface}"/hub/models--sentence-transformers--all-MiniLM-L6-v2/snapshots/*; do
    if [ ! -e "$here/model" ] && [ -e "$old/model.safetensors" ] && [ -e "$old/vocab.txt" ]; then
        ln -s "$old" "$here/model"
        echo "found it on this computer: $old"
        exit 0
    fi
done
mkdir -p "$here/model"
for file in vocab.txt model.safetensors; do
    if [ ! -e "$here/model/$file" ]; then
        curl -fL -C - -o "$here/model/$file.part" "https://huggingface.co/$name/resolve/main/$file"
        mv "$here/model/$file.part" "$here/model/$file"
    fi
done
echo "there it is. Now: ./plexi run examples/search how do I fine-tune a model"
