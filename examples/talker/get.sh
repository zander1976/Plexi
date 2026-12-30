#!/bin/sh
# Gets the language model for examples/talker: Llama 3.2 of Meta with 1.2 billion numbers, made smaller (4 bits each) by the people of mlx-community. 0.7 GB.
# It is theirs and not part of Plexi: their license is at https://www.llama.com/llama3_2/license
# If it is on this computer already, because another program got it from Hugging Face, then this only points at it.
set -e
here=$(cd "$(dirname "$0")" && pwd)
name=Llama-3.2-1B-Instruct-4bit
if [ -e "$here/model/model.safetensors" ]; then
    echo "it is there already"
    exit 0
fi
[ -L "$here/model" ] && rm "$here/model"         # a link to nowhere
for old in "${HF_HOME:-$HOME/.cache/huggingface}"/hub/models--mlx-community--$name/snapshots/*; do
    if [ ! -e "$here/model" ] && [ -e "$old/model.safetensors" ] && [ -e "$old/tokenizer.json" ] && [ -e "$old/config.json" ]; then
        ln -s "$old" "$here/model"
        echo "found it on this computer: $old"
        exit 0
    fi
done
mkdir -p "$here/model"
for file in config.json tokenizer.json model.safetensors; do
    if [ ! -e "$here/model/$file" ]; then
        curl -fL -C - -o "$here/model/$file.part" "https://huggingface.co/mlx-community/$name/resolve/main/$file"
        mv "$here/model/$file.part" "$here/model/$file"
    fi
done
echo "there it is. Now: ./plexi run examples/talker"
