#!/bin/sh
# Makes model.plexi of a detector of the family DETR in a file of ONNX, like RF-DETR of Roboflow, that it exported itself:
#     sh examples/detector/get.sh ~/models/rf-detr-nano.onnx
# The model stays where it is: model.onnx only points at it. It is not part of Plexi, and neither is model.plexi.
set -e
here=$(cd "$(dirname "$0")" && pwd)
if [ -z "$1" ]; then echo "which model? sh examples/detector/get.sh MODEL.onnx"; exit 1; fi
model=$(cd "$(dirname "$1")" && pwd)/$(basename "$1")
ln -sf "$model" "$here/model.onnx"
"$here/../../plexi" from onnx "$here/model.onnx" "$here" --as model
